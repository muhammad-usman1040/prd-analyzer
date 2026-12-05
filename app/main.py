import asyncio
import os
import tempfile
import uuid
from datetime import date
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from app.agents import consolidator, reader, refiner, structure
from app.document_reader import extract_document
from app.exports import to_docx, to_markdown, to_pdf
from app.llm import LLMClient, LLMError
from app.schemas import ConsolidatedOutput

load_dotenv()
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".jpg", ".jpeg", ".png"}

app = FastAPI(title="PRD Analyzer", version="1.0.0")
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
JOBS: dict[str, dict[str, Any]] = {}
JOBS_LOCK = asyncio.Lock()


def validate_upload(filename: str | None, size: int) -> str:
    extension = Path(filename or "").suffix.lower()
    allowed = "PDF, DOCX, JPG/JPEG, PNG"
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, f"Unsupported file format. Allowed formats: {allowed}. Maximum size: 5 MB.")
    if size > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"File exceeds the 5 MB limit. Allowed formats: {allowed}; maximum size: 5 MB.")
    if size == 0:
        raise HTTPException(400, f"Empty file. Allowed formats: {allowed}; maximum size: 5 MB.")
    return extension


@app.get("/")
async def home() -> FileResponse:
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.post("/api/analyze", status_code=202)
async def analyze(background_tasks: BackgroundTasks, file: UploadFile = File(...)) -> dict:
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    validate_upload(file.filename, len(data))
    job_id = str(uuid.uuid4())
    async with JOBS_LOCK:
        JOBS[job_id] = {
            "status": "queued",
            "stage": "Queued",
            "progress": [],
            "outputs": {},
            "result": None,
            "error": None,
        }
    background_tasks.add_task(_run_pipeline, job_id, file.filename or "document", data)
    return {"job_id": job_id}


@app.get("/api/status/{job_id}")
async def status(job_id: str) -> dict:
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "Analysis session not found or expired.")
    return {key: job[key] for key in ("status", "stage", "progress", "error")}


@app.get("/api/result/{job_id}")
async def result(job_id: str) -> dict:
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(404, "Analysis session not found or expired.")
    if job["status"] == "failed":
        raise HTTPException(422, job["error"] or "Analysis failed.")
    if job["status"] != "complete":
        raise HTTPException(409, "Analysis is still running.")
    return job["outputs"]


@app.get("/api/export/{job_id}/{format}")
async def export(job_id: str, format: str) -> Response:
    job = JOBS.get(job_id)
    if not job or job["status"] != "complete" or not job.get("result"):
        raise HTTPException(404, "Completed analysis session not found or expired.")
    report: ConsolidatedOutput = job["result"]
    if format == "md":
        return Response(to_markdown(report), media_type="text/markdown",
                        headers={"Content-Disposition": 'attachment; filename="prd-specification.md"'})
    if format == "docx":
        return Response(to_docx(report), media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        headers={"Content-Disposition": 'attachment; filename="prd-specification.docx"'})
    if format == "pdf":
        return Response(to_pdf(report), media_type="application/pdf",
                        headers={"Content-Disposition": 'attachment; filename="prd-specification.pdf"'})
    raise HTTPException(400, "Unsupported export format. Choose md, docx, or pdf.")


async def _progress(job_id: str, stage: str) -> None:
    job = JOBS[job_id]
    job["stage"] = stage
    job["progress"].append(stage)


async def _run_pipeline(job_id: str, filename: str, data: bytes) -> None:
    temporary_path: str | None = None
    try:
        suffix = Path(filename).suffix.lower()
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temporary:
            temporary.write(data)
            temporary_path = temporary.name

        await _progress(job_id, "Agent 1 running")
        document = extract_document(filename, data)
        llm = LLMClient()
        agent1 = await reader.run(
            llm,
            document.text,
            document.unreadable_parts,
            [(mime, content) for mime, content, _location in document.image_pages],
            [location for _mime, _content, location in document.image_pages],
        )
        await _progress(job_id, "Agent 1 complete")

        await _progress(job_id, "Agent 2 running")
        agent2 = await refiner.run(llm, agent1)
        await _progress(job_id, "Agent 2 complete")

        await _progress(job_id, "Agent 3 running")
        agent3 = await structure.run(llm, document.text, document.headings, agent2)
        await _progress(job_id, "Agent 3 complete")

        await _progress(job_id, "Agent 4 running")
        agent4 = await consolidator.run(llm, agent1, agent2, agent3)
        agent4.date = date.today().isoformat()
        await _progress(job_id, "Agent 4 complete")
        JOBS[job_id]["outputs"] = {
            "agent1": agent1.model_dump(),
            "agent2": agent2.model_dump(),
            "agent3": agent3.model_dump(),
            "agent4": agent4.model_dump(),
        }
        JOBS[job_id]["result"] = agent4
        JOBS[job_id]["status"] = "complete"
        JOBS[job_id]["stage"] = "Complete"
    except (LLMError, ValueError, OSError) as exc:
        JOBS[job_id]["status"] = "failed"
        JOBS[job_id]["error"] = str(exc)
        JOBS[job_id]["stage"] = "Failed"
    except Exception as exc:
        JOBS[job_id]["status"] = "failed"
        JOBS[job_id]["error"] = f"Analysis failed: {exc}"
        JOBS[job_id]["stage"] = "Failed"
    finally:
        if temporary_path:
            Path(temporary_path).unlink(missing_ok=True)

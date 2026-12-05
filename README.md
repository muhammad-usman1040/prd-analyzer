# PRD Analyzer

PRD Analyzer is a localhost web application that analyzes one PDF, DOCX, JPG/JPEG, or PNG through four sequential, schema-validated LLM agents. It extracts requirements and source locations, identifies ambiguity and missing facts, audits PRD structure, and consolidates a traceable specification with Markdown, DOCX, and PDF downloads.

## Features

- One upload per analysis; 5 MB maximum, with frontend and backend validation.
- Text extraction for PDF/DOCX, table extraction from PDF/DOCX, OCR fallback for images/scanned pages, and vision-capable LLM input for image content.
- Sequential Agent 1 → Agent 2 → Agent 3 → Agent 4 processing, validated with Pydantic and a single retry for invalid JSON/schema responses.
- Live stage progress and individually viewable structured output for each agent.
- Final report exports: Markdown, DOCX, and PDF.
- Source file is placed in a temporary file only while analysis runs and deleted afterward. Uploaded content is not logged. Results remain in process memory until the app restarts.
- API key and model configuration are read from `.env`; the LLM client is isolated in `app/llm.py`.

## Requirements

- Python 3.11+
- An API key for an OpenAI-compatible chat-completions service that supports JSON mode and image input for scanned-document vision. The configured model must support vision to read scanned pages directly.
- For OCR fallback, the Tesseract executable must be installed and available on `PATH`. If OCR cannot read a page and vision is unavailable, the unreadable page is reported rather than silently inferred.

Install Tesseract separately when OCR fallback is needed: `brew install tesseract` on macOS, `sudo apt install tesseract-ocr` on Debian/Ubuntu, or install the Windows build and add its executable directory to `PATH`.

## Setup and run

### macOS / Linux

```bash
cd prd-analyzer
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
# Edit .env and set LLM_API_KEY; set LLM_MODEL / LLM_BASE_URL if needed.
uvicorn app.main:app --reload
```

### Windows PowerShell

```powershell
cd prd-analyzer
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and set LLM_API_KEY; set LLM_MODEL / LLM_BASE_URL if needed.
uvicorn app.main:app --reload
```

Open <http://localhost:8000>. Upload a supported file, follow the agent progress, inspect each agent's JSON output, and use the export buttons for the final PRD. The interactive API documentation is at <http://localhost:8000/docs>.

If `LLM_API_KEY` is missing, file upload is accepted but analysis reports a clear configuration error; no LLM output is fabricated.

## Try the sample PRD

Upload [`sample/sample-prd.md`](sample/sample-prd.md) after saving a copy as `.txt` only if you add text support, or paste its contents into a DOCX document. **The current upload contract intentionally accepts only PDF, DOCX, JPG/JPEG, and PNG**, so easiest is to copy the sample content into a Word document and save it as `.docx`.

To try an image input, take a screenshot or export a page containing text to PNG/JPG, then upload it. The OCR path extracts text where possible; image pixels are also supplied to the vision model. The output marks unreadable portions for clarification.

## Run tests

```bash
python -m pip install pytest pytest-asyncio
pytest -q
```

## Project layout

```text
app/
  agents/
    reader.py          # Agent 1 system prompt and execution
    refiner.py         # Agent 2 system prompt and execution
    structure.py       # Agent 3 system prompt and execution
    consolidator.py    # Agent 4 system prompt and execution
  document_reader.py   # PDF/DOCX extraction, OCR, scanned-page images
  exports.py           # Markdown, DOCX, PDF rendering
  llm.py               # Swappable OpenAI-compatible client, JSON validation/retry
  main.py              # FastAPI API, session progress, upload validation
  schemas.py           # Pydantic input/output contracts
  static/              # HTML, CSS, browser-side JavaScript
tests/
sample/
```

## Data handling and limitations

This is a local-development tool, not a production multi-user service. The app does not persist uploaded files or write source text to its own logs. The PRD text and extracted page images are sent to the configured LLM provider to perform analysis; review that provider's data-handling terms before uploading sensitive documents. Completed analysis outputs are held in memory for the life of the server process. Add authentication, rate limiting, durable session expiry, and deployment hardening before exposing it beyond localhost.

The application does not promise that an LLM can perfectly identify every source claim. Review findings, assumptions, priorities, traceability, and generated text with stakeholders before engineering handoff. Unknown facts should remain TBD rather than being inferred.

from app.llm import LLMClient
from app.schemas import ReaderInput, ReaderOutput

SYSTEM_PROMPT = """You are Agent 1, an image/document reader and MoSCoW prioritizer.
Extract requirement statements only; summarize other text separately. Preserve source locations
(page/section/image) and original IDs; otherwise assign REQ-001 onward. Classify FR/NFR, and choose
an NFR subtype where applicable. Never invent facts or silently assume priority: use TBD where no
basis exists, or explicitly mark Must (assumed, TBD: confirm with stakeholder). Fix only obvious
typos and duplicate lines. Report unreadable regions rather than guessing. Return JSON matching schema."""


async def run(
    client: LLMClient,
    document_text: str,
    unreadable: list[str],
    images: list[tuple[str, bytes]],
    image_locations: list[str] | None = None,
) -> ReaderOutput:
    agent_input = ReaderInput(document_text=document_text, unreadable_parts=unreadable)
    prompt = (
        "Extract requirements from this source. For scanned content, inspect attached page/image "
        "images and use the provided OCR text as a hint, not as the sole source if it is unclear.\n"
        f"Attached image locations, in order: {image_locations or []}\n"
        f"Unreadable regions already detected: {agent_input.unreadable_parts}\n\n"
        f"SOURCE:\n{agent_input.document_text}"
    )
    return await client.complete_json(SYSTEM_PROMPT, prompt, ReaderOutput, images)

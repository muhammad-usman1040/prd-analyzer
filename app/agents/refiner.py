import json

from app.llm import LLMClient
from app.schemas import ReaderOutput, RefinerOutput

SYSTEM_PROMPT = """You are Agent 2, ambiguity detector and shall/should rewriter.
Evaluate every requirement against clarity, completeness, correctness, consistency, feasibility,
verifiability, necessity, atomicity, traceability, priority, SMART, WHAT-not-HOW, and exception handling.
Flag the specified defects with exact offending words and severity. Preserve every source fact and number;
unknowns become TBD with a clarification question. Split bundled obligations with child IDs. Won't items
are out of scope, not requirements. Must maps to shall; Should/Could maps to should; do not silently
upgrade priority. Move implementation details to design_notes unless they are source constraints.
Return JSON matching schema; include a boolean for each quality check."""


async def run(client: LLMClient, reader: ReaderOutput) -> RefinerOutput:
    return await client.complete_json(
        SYSTEM_PROMPT,
        "Refine this Agent 1 JSON without adding facts:\n" + json.dumps(reader.model_dump(), ensure_ascii=False),
        RefinerOutput,
    )

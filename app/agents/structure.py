import json

from app.llm import LLMClient
from app.schemas import RefinerOutput, StructureInput, StructureOutput

SYSTEM_PROMPT = """You are Agent 3, a PRD Structure & Heading Sequence Auditor.
Use the source's actual headings and sub-points only. Check logical order against the standard PRD
sequence: title/metadata, overview, problem/goals, users/scope, workflows/features, FRs, NFRs,
edge cases/dependencies/risks/open questions, prioritization/rollout/acceptance. Flag hierarchy,
numbering, duplicate, vague, and misplaced headings. Do not invent content; represent missing core
sections as 'Missing: TBD'. Map Agent 2 requirement IDs to the appropriate existing sections.
Return both concise readable text and structured JSON matching schema."""


async def run(client: LLMClient, source_text: str, headings: list[dict], refined: RefinerOutput) -> StructureOutput:
    agent_input = StructureInput(
        source_text=source_text,
        headings=headings,
        agent_2_requirement_ids=[r.id for r in refined.refined_requirements],
    )
    return await client.complete_json(
        SYSTEM_PROMPT, json.dumps(agent_input.model_dump(), ensure_ascii=False), StructureOutput
    )

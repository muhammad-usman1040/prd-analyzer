import json

from app.llm import LLMClient
from app.schemas import (
    ConsolidatedOutput,
    ConsolidationInput,
    ReaderOutput,
    RefinerOutput,
    StructureOutput,
)

SYSTEM_PROMPT = """You are Agent 4, final PRD consolidation and document formatting agent.
Merge Agents 1-3 into a concise, non-repetitive specification using the corrected heading sequence.
Preserve verified requirements, priorities, and every TBD. Must is shall; Won't must be out of scope,
not a requirement. Include a short header, requirements table data, open items with questions,
change log (original -> final -> reason), traceability, unresolved conflicts, and readiness counts.
Choose a verification method (Test/Inspection/Demonstration/Analysis) appropriate to each requirement.
Never invent requirements or drop TBDs. Return JSON matching schema."""


async def run(
    client: LLMClient,
    reader: ReaderOutput,
    refiner: RefinerOutput,
    structure: StructureOutput,
) -> ConsolidatedOutput:
    agent_input = ConsolidationInput(agent_1=reader, agent_2=refiner, agent_3=structure)
    return await client.complete_json(
        SYSTEM_PROMPT, json.dumps(agent_input.model_dump(), ensure_ascii=False), ConsolidatedOutput
    )

import pytest

from app.agents import consolidator
from app.schemas import ReaderOutput, RefinerOutput, StructureOutput


class FakeClient:
    async def complete_json(self, system_prompt, user_prompt, schema, images=None):
        assert "Agent 4" in system_prompt
        assert "agent_1" in user_prompt and "agent_2" in user_prompt and "agent_3" in user_prompt
        return schema(
            title="PRD", version="1", status="Draft", date="", scope_note="",
            executive_summary="", sections=[], requirements=[], open_items=[],
            change_log=[], traceability=[], unresolved_conflicts=[], readiness_note=""
        )


@pytest.mark.asyncio
async def test_consolidator_takes_three_upstream_outputs():
    reader = ReaderOutput(document_meta={}, requirements=[], unreadable_parts=[], non_requirement_text_summary="")
    refiner = RefinerOutput(
        findings=[], refined_requirements=[], out_of_scope=[], design_notes=[],
        glossary=[], conflicts=[], missing_requirement_areas=[]
    )
    structure = StructureOutput(
        readable_text="", sequence_verdict="Valid Sequence", summary="", structural_issues=[],
        recommended_heading_sequence=[], reordered_outline=[]
    )
    result = await consolidator.run(FakeClient(), reader, refiner, structure)
    assert result.title == "PRD"

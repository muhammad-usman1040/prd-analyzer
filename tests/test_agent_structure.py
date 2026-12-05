import pytest

from app.agents import structure
from app.schemas import RefinerOutput, StructureOutput


class FakeClient:
    async def complete_json(self, system_prompt, user_prompt, schema, images=None):
        assert schema is StructureOutput
        assert "standard PRD" in system_prompt
        assert "Goals" in user_prompt
        return StructureOutput(
            readable_text="Needs reordering",
            sequence_verdict="Needs Reordering",
            summary="Context follows requirements.",
            structural_issues=[],
            recommended_heading_sequence=["Introduction"],
            reordered_outline=[],
        )


@pytest.mark.asyncio
async def test_structure_receives_source_headings_and_refined_ids():
    refined = RefinerOutput(
        findings=[], refined_requirements=[], out_of_scope=[], design_notes=[],
        glossary=[], conflicts=[], missing_requirement_areas=[]
    )
    result = await structure.run(FakeClient(), "# Goals\n", [{"heading": "Goals"}], refined)
    assert result.sequence_verdict == "Needs Reordering"

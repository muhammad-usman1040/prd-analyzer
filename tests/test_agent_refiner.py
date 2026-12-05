import pytest

from app.agents import refiner
from app.schemas import ReaderOutput, RefinerOutput


class FakeClient:
    async def complete_json(self, system_prompt, user_prompt, schema, images=None):
        assert schema is RefinerOutput
        assert "TBD" in system_prompt
        assert "requirements" in user_prompt
        return RefinerOutput(
            findings=[], refined_requirements=[], out_of_scope=[], design_notes=[],
            glossary=[], conflicts=[], missing_requirement_areas=[]
        )


@pytest.mark.asyncio
async def test_refiner_receives_reader_output():
    source = ReaderOutput(document_meta={}, requirements=[], unreadable_parts=[], non_requirement_text_summary="")
    result = await refiner.run(FakeClient(), source)
    assert result.refined_requirements == []

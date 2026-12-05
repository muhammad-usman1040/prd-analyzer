import pytest

from app.agents import reader
from app.schemas import ReaderOutput


class FakeClient:
    async def complete_json(self, system_prompt, user_prompt, schema, images=None):
        assert schema is ReaderOutput
        assert "Agent 1" in system_prompt
        assert "REQ-001" in user_prompt
        assert "page 3" in user_prompt
        return ReaderOutput(document_meta={}, requirements=[], unreadable_parts=[], non_requirement_text_summary="")


@pytest.mark.asyncio
async def test_reader_passes_ocr_hints_for_vision_review():
    result = await reader.run(FakeClient(), "REQ-001: The service shall respond.", ["page 3"], [])
    assert result.unreadable_parts == []

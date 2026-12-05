import base64
import json
import os
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class LLMError(RuntimeError):
    pass


class LLMClient:
    """Single swappable OpenAI-compatible chat-completions client."""

    def __init__(self) -> None:
        self.api_key = os.getenv("LLM_API_KEY", "").strip()
        self.base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        self.model = os.getenv("LLM_MODEL", "gpt-4o-mini")

    async def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: type[T],
        images: list[tuple[str, bytes]] | None = None,
    ) -> T:
        if not self.api_key:
            raise LLMError("LLM_API_KEY is not configured. Copy .env.example to .env and add an API key.")

        content: list[dict] = [{"type": "text", "text": user_prompt}]
        for mime, data in images or []:
            encoded = base64.b64encode(data).decode("ascii")
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:{mime};base64,{encoded}"},
            })

        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "model": self.model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system",
                    "content": (
                        f"{system_prompt}\n\nReturn JSON conforming to this schema:\n"
                        f"{json.dumps(schema.model_json_schema(), ensure_ascii=False)}"
                    ),
                },
                {"role": "user", "content": content},
            ],
        }
        async with httpx.AsyncClient(timeout=120) as client:
            for attempt in range(2):
                try:
                    response = await client.post(
                        f"{self.base_url}/chat/completions",
                        headers=headers,
                        json=payload,
                    )
                    response.raise_for_status()
                    raw = response.json()["choices"][0]["message"]["content"]
                    parsed = schema.model_validate(json.loads(raw))
                    return parsed
                except (httpx.HTTPError, KeyError, IndexError, json.JSONDecodeError, ValidationError) as exc:
                    if attempt:
                        detail = str(exc)
                        raise LLMError(f"LLM response failed JSON/schema validation after one retry: {detail}") from exc
                    payload["messages"].append({
                        "role": "user",
                        "content": "The previous response was invalid. Return only valid JSON matching the requested schema.",
                    })
        raise LLMError("LLM request failed.")

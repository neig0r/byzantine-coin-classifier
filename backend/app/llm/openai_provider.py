from __future__ import annotations

from typing import Any

import httpx

from app.llm.base import (
    NUMISMATIC_SYSTEM_PROMPT,
    VisionProvider,
    build_user_prompt,
    extract_json_payload,
)
from app.schemas.coin import CoinGroupAnalysisInput


class OpenAIVisionProvider(VisionProvider):
    provider_id = "openai"

    def __init__(self, api_key: str, model: str = "gpt-4.1") -> None:
        if not api_key:
            raise ValueError("OpenAI API key is required. Add it in Provider Settings or OPENAI_API_KEY.")
        self._api_key = api_key
        self.model_name = model

    async def analyze_coin(self, group: CoinGroupAnalysisInput) -> dict[str, Any]:
        content: list[dict[str, Any]] = [{"type": "text", "text": build_user_prompt(group)}]
        for reg in group.regions:
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": reg.crop_data_url, "detail": "high"},
                }
            )

        payload = {
            "model": self.model_name,
            "temperature": 0.15,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": NUMISMATIC_SYSTEM_PROMPT},
                {"role": "user", "content": content},
            ],
        }

        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )

        if resp.status_code >= 400:
            detail = resp.text[:300]
            raise RuntimeError(f"OpenAI API error ({resp.status_code}): {detail}")

        data = resp.json()
        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError("OpenAI returned no choices for this coin image.")
        raw_text = choices[0].get("message", {}).get("content", "")
        return extract_json_payload(raw_text)

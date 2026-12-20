from __future__ import annotations

import base64
from typing import Any

import httpx

from app.cv.detector import decode_data_url
from app.llm.base import (
    NUMISMATIC_SYSTEM_PROMPT,
    VisionProvider,
    build_user_prompt,
    extract_json_payload,
)
from app.schemas.coin import CoinGroupAnalysisInput


class AnthropicVisionProvider(VisionProvider):
    provider_id = "anthropic"

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514") -> None:
        if not api_key:
            raise ValueError("Anthropic API key is required. Add it in Provider Settings or ANTHROPIC_API_KEY.")
        self._api_key = api_key
        self.model_name = model

    async def analyze_coin(self, group: CoinGroupAnalysisInput) -> dict[str, Any]:
        content: list[dict[str, Any]] = []
        for reg in group.regions:
            mime, raw = decode_data_url(reg.crop_data_url)
            content.append(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": mime,
                        "data": base64.b64encode(raw).decode("ascii"),
                    },
                }
            )
        content.append({"type": "text", "text": build_user_prompt(group)})

        payload = {
            "model": self.model_name,
            "max_tokens": 2200,
            "temperature": 0.15,
            "system": NUMISMATIC_SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": content}],
        }

        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self._api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json=payload,
            )

        if resp.status_code >= 400:
            detail = resp.text[:300]
            raise RuntimeError(f"Anthropic API error ({resp.status_code}): {detail}")

        data = resp.json()
        blocks = data.get("content") or []
        text = "\n".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        return extract_json_payload(text)

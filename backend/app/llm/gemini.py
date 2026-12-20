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


class GeminiVisionProvider(VisionProvider):
    provider_id = "gemini"

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash") -> None:
        if not api_key:
            raise ValueError("Gemini API key is required. Add it in Provider Settings or GEMINI_API_KEY.")
        self._api_key = api_key
        self.model_name = model

    async def analyze_coin(self, group: CoinGroupAnalysisInput) -> dict[str, Any]:
        parts: list[dict[str, Any]] = [{"text": build_user_prompt(group)}]
        for reg in group.regions:
            mime, raw = decode_data_url(reg.crop_data_url)
            parts.append(
                {
                    "inline_data": {
                        "mime_type": mime,
                        "data": base64.b64encode(raw).decode("ascii"),
                    }
                }
            )

        payload = {
            "system_instruction": {"parts": [{"text": NUMISMATIC_SYSTEM_PROMPT}]},
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {
                "temperature": 0.15,
                "responseMimeType": "application/json",
            },
        }

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_name}:generateContent"
        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(
                url,
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": self._api_key,
                },
                json=payload,
            )

        if resp.status_code >= 400:
            detail = resp.text[:300]
            raise RuntimeError(f"Gemini API error ({resp.status_code}): {detail}")

        data = resp.json()
        candidates = data.get("candidates") or []
        if not candidates:
            raise RuntimeError("Gemini returned no candidates for this coin image.")
        text_parts = [
            p.get("text", "")
            for p in (candidates[0].get("content", {}).get("parts") or [])
            if isinstance(p, dict) and p.get("text")
        ]
        return extract_json_payload("\n".join(text_parts))

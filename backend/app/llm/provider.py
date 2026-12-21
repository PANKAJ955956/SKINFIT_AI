import asyncio, json, logging
import httpx
from app.core.config import settings


class DeterministicLocalLLMProvider:
    async def generate_response(
        self, prompt, system_instruction="", conversation_history=None, rag_context=None
    ):
        return (
            rag_context
            or [
                "No reviewed answer available. Disclaimer — I cannot diagnose or prescribe."
            ]
        )[0]


class EvidenceSelector:
    """External models can select one approved passage, never author advice."""

    async def select(self, query, docs):
        gem = settings.LLM_PROVIDER == "gemini"
        key = settings.GEMINI_API_KEY if gem else settings.OPENAI_API_KEY
        if (
            not key
            or not settings.LLM_MODEL
            or settings.LLM_PROVIDER not in ("gemini", "openai")
        ):
            return 0
        url = (
            "https://generativelanguage.googleapis.com/v1beta/openai"
            if gem
            else "https://api.openai.com/v1"
        )
        payload = dict(
            model=settings.LLM_MODEL,
            response_format={"type": "json_object"},
            messages=[
                dict(
                    role="system",
                    content='Select the best matching excerpt. Return JSON {"index":0} with zero-based index.',
                ),
                dict(role="user", content=json.dumps([query, docs])),
            ],
        )
        async with httpx.AsyncClient(timeout=4) as client:
            for attempt in range(2):
                try:
                    r = await client.post(
                        url + "/chat/completions",
                        json=payload,
                        headers={"Authorization": "Bearer " + key},
                    )
                    if r.status_code == 429 or r.status_code >= 500:
                        await asyncio.sleep(0.4 * 2**attempt)
                        continue
                    r.raise_for_status()
                    data = r.json()
                    logging.info(
                        "provider=%s tokens=%s",
                        settings.LLM_PROVIDER,
                        data.get("usage", {}).get("total_tokens"),
                    )
                    i = json.loads(data["choices"][0]["message"]["content"])["index"]
                    return i if type(i) == int and 0 <= i < len(docs) else 0
                except (ValueError, KeyError, IndexError, TypeError, httpx.HTTPError):
                    await asyncio.sleep(0.3)
        return 0

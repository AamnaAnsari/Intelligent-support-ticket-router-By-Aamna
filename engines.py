"""LLM engines behind one interface: generate(system, user) -> str."""

from __future__ import annotations


class EngineError(Exception):
    """Any provider failure (rate limit, auth, network, empty reply)."""


class ClaudeEngine:
    def __init__(self, api_key: str, model: str = "claude-haiku-5-5") -> None:
        import anthropic  

        self.model = model
        self.label = f"claude:{model}"
        self._client = anthropic.Anthropic(api_key=api_key)

    def generate(self, system: str, user: str) -> str:
        try:
            resp = self._client.messages.create(
                model=self.model,
                max_tokens=1200,
                temperature=0.2,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        except Exception as exc:
            raise EngineError(f"Claude error: {exc}") from exc
        if not text.strip():
            raise EngineError("Claude returned an empty response.")
        return text


class GeminiEngine:
    def __init__(self, api_key: str, model: str = "gemini-3.5-flash-lite") -> None:
        from google import genai

        self.model = model
        self.label = f"gemini:{model}"
        self._client = genai.Client(api_key=api_key)

    def generate(self, system: str, user: str) -> str:
        from google.genai import types

        try:
            resp = self._client.models.generate_content(
                model=self.model,
                contents=user,
                config=types.GenerateContentConfig(
                    system_instruction=system,
                    response_mime_type="application/json",
                    temperature=0.2,
                ),
            )
            text = resp.text or ""
        except Exception as exc:
            raise EngineError(f"Gemini error: {exc}") from exc
        if not text.strip():
            raise EngineError("Gemini returned an empty response.")
        return text


class OpenRouterEngine:
    def __init__(
        self, api_key: str, model: str = "nvidia/nemotron-3-ultra-550b-a55b:free"
    ) -> None:
        from openai import OpenAI

        self.model = model
        self.label = f"openrouter:{model}"
        self._client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)

    def generate(self, system: str, user: str) -> str:
        try:
            resp = self._client.chat.completions.create(
                model=self.model,
                temperature=0.2,
                max_tokens=1200,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
            text = resp.choices[0].message.content or ""
        except Exception as exc:
            raise EngineError(f"OpenRouter error: {exc}") from exc
        if not text.strip():
            raise EngineError("OpenRouter returned an empty response.")
        return text
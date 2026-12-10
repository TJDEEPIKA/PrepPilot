"""Provider-agnostic optional LLM with deterministic offline fallback."""
import json
import logging
from typing import Iterator
from typing import TypeVar, Type
from pydantic import BaseModel
from app.config import LLM_PROVIDER, GROQ_API_KEY, GEMINI_API_KEY

T = TypeVar("T", bound=BaseModel)
logger = logging.getLogger("preppilot.llm")

class LLMClient:
    """Call Groq/Gemini when configured, otherwise return caller fallbacks."""
    def __init__(self, provider: str | None = None) -> None:
        self.provider = (provider or LLM_PROVIDER).lower()
        self.last_result: BaseModel | None = None

    def complete_json(self, prompt: str, schema: Type[T], fallback: T) -> T:
        """Return a validated structured response; failures use fallback."""
        if self.provider == "none":
            return fallback
        for _ in range(3):
            try:
                raw = self._call(prompt)
                # Allow providers to wrap JSON in a markdown fence.
                raw = raw.strip().removeprefix("```json").removesuffix("```").strip()
                return schema.model_validate(json.loads(raw))
            except Exception as exc:
                logger.warning("Structured LLM attempt failed (%s): %s", self.provider, exc)
                continue
        return fallback

    def stream(self, prompt: str, schema: Type[T], fallback: T) -> Iterator[str]:
        """Yield provider deltas while retaining only schema-validated final output.

        Consumers may use deltas for activity feedback. They should display the final
        user-facing response from ``last_result`` after this iterator is exhausted.
        """
        if self.provider == "none":
            self.last_result = fallback
            serialized = fallback.model_dump_json()
            for start in range(0, len(serialized), 12): yield serialized[start:start + 12]
            return
        parts: list[str] = []
        try:
            for token in self._stream_call(prompt):
                parts.append(token)
                yield token
            raw = "".join(parts).strip().removeprefix("```json").removesuffix("```").strip()
            self.last_result = schema.model_validate(json.loads(raw))
        except Exception as exc:
            logger.warning("Streaming structured output failed (%s): %s", self.provider, exc)
            # Retry through the validated non-streaming adapter before using fallback.
            self.last_result = self.complete_json(prompt, schema, fallback)
        if self.last_result is None:
            self.last_result = fallback

    def _stream_call(self, prompt: str) -> Iterator[str]:
        """Yield raw provider deltas from Groq SSE or Gemini's SSE endpoint."""
        import httpx
        if self.provider == "groq":
            if not GROQ_API_KEY: raise RuntimeError("GROQ_API_KEY is not set")
            with httpx.stream("POST", "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                json={"model": "llama-3.3-70b-versatile", "temperature": 0.2, "stream": True,
                      "response_format": {"type": "json_object"},
                      "messages": [{"role": "user", "content": prompt}]}, timeout=45) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    if not line.startswith("data:"): continue
                    payload = line[5:].strip()
                    if payload == "[DONE]": break
                    content = json.loads(payload).get("choices", [{}])[0].get("delta", {}).get("content")
                    if content: yield content
            return
        if self.provider == "gemini":
            if not GEMINI_API_KEY: raise RuntimeError("GEMINI_API_KEY is not set")
            url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:streamGenerateContent"
            with httpx.stream("POST", url, params={"key": GEMINI_API_KEY, "alt": "sse"},
                json={"contents": [{"parts": [{"text": prompt}]}],
                      "generationConfig": {"responseMimeType": "application/json"}}, timeout=45) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    if not line.startswith("data:"): continue
                    data = json.loads(line[5:].strip())
                    for candidate in data.get("candidates", []):
                        for part in candidate.get("content", {}).get("parts", []):
                            if part.get("text"): yield part["text"]
            return
        raise RuntimeError(f"Unsupported LLM_PROVIDER: {self.provider}")

    def self_check(self) -> dict[str, object]:
        """Check provider configuration and structured connectivity without raising."""
        if self.provider == "none":
            return {"provider": "offline", "connected": False, "fallback_ready": True, "message": "Offline fallback is active."}
        try:
            raw = self._call('Return exactly JSON: {"status":"ok"}')
            valid = json.loads(raw).get("status") == "ok"
            return {"provider": self.provider, "connected": valid, "fallback_ready": True,
                    "message": "Provider returned valid JSON." if valid else "Provider is reachable but JSON check failed."}
        except Exception as exc:
            logger.warning("LLM self-check failed: %s", exc)
            return {"provider": self.provider, "connected": False, "fallback_ready": True,
                    "message": f"Provider unavailable; local fallback ready ({exc})."}

    def _call(self, prompt: str) -> str:
        if self.provider == "groq":
            if not GROQ_API_KEY:
                raise RuntimeError("GROQ_API_KEY is not set")
            import httpx
            response = httpx.post("https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                json={"model": "llama-3.3-70b-versatile", "temperature": 0.2,
                      "response_format": {"type": "json_object"},
                      "messages": [{"role": "user", "content": prompt}]}, timeout=20)
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        if self.provider == "gemini":
            if not GEMINI_API_KEY:
                raise RuntimeError("GEMINI_API_KEY is not set")
            import httpx
            response = httpx.post(
                "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent",
                params={"key": GEMINI_API_KEY},
                json={"contents": [{"parts": [{"text": prompt}]}],
                      "generationConfig": {"responseMimeType": "application/json"}}, timeout=20)
            response.raise_for_status()
            return response.json()["candidates"][0]["content"]["parts"][0]["text"]
        raise RuntimeError(f"Unsupported LLM_PROVIDER: {self.provider}")

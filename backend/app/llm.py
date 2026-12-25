"""모델 호출. 여기로 들어온 글은 내보내기 직전에 항상 개인정보를 가린다."""
import httpx

from .config import Settings
from .masking import mask

MAX_TOKENS = 4096   # Claude는 생각에 쓴 토큰도 여기에 포함되므로 넉넉히 둔다


class LLMError(Exception):
    pass


class LLM:
    def __init__(self, settings: Settings, client: httpx.Client):
        self.settings, self.client = settings, client

    def complete(self, system: str, user: str) -> str:
        user = mask(user)
        call = self._anthropic if self.settings.llm_provider == "anthropic" else self._openai
        try:
            text = call(system, user)
        except httpx.HTTPStatusError as error:
            raise LLMError(f"HTTP {error.response.status_code}") from error
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as error:
            raise LLMError(type(error).__name__) from error
        if not text:
            raise LLMError("빈 응답")
        return text

    def _anthropic(self, system: str, user: str) -> str:
        response = self.client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "Authorization": f"Bearer {self.settings.anthropic_api_key}",
                "anthropic-version": self.settings.anthropic_version,
            },
            json={
                "model": self.settings.anthropic_model,
                "max_tokens": MAX_TOKENS,
                "system": system,
                "messages": [{"role": "user", "content": user}],
            },
        )
        response.raise_for_status()
        return "".join(b["text"] for b in response.json()["content"] if b["type"] == "text")

    def _openai(self, system: str, user: str) -> str:
        response = self.client.post(
            f"{self.settings.openai_base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.settings.openai_api_key}"},
            json={
                "model": self.settings.openai_model,
                "max_tokens": MAX_TOKENS,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            },
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"] or ""

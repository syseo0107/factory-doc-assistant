"""환경변수 설정. 값은 모두 여기서만 읽는다."""
import os
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def env(name: str, default: str = "") -> str:
    # compose에서 "변수=" 처럼 빈 값으로 넘어와도 기본값을 쓴다.
    return os.environ.get(name, "").strip() or default


@dataclass(frozen=True)
class Settings:
    database_url: str = field(default_factory=lambda: env("DATABASE_URL", "postgresql://factory:factory@localhost:5432/factory_docs"))
    data_dir: Path = field(default_factory=lambda: Path(env("DATA_DIR", str(PROJECT_ROOT / "data"))))
    admin_token: str = field(default_factory=lambda: env("ADMIN_TOKEN"))

    # offline | anthropic | openai
    llm_provider: str = field(default_factory=lambda: env("LLM_PROVIDER", "offline"))
    llm_timeout: float = field(default_factory=lambda: float(env("LLM_TIMEOUT_SECONDS", "30")))
    anthropic_api_key: str = field(default_factory=lambda: env("ANTHROPIC_API_KEY"))
    anthropic_model: str = field(default_factory=lambda: env("ANTHROPIC_MODEL", "claude-haiku-5-5"))
    anthropic_version: str = field(default_factory=lambda: env("ANTHROPIC_VERSION", "2026-10-21"))
    openai_base_url: str = field(default_factory=lambda: env("OPENAI_BASE_URL", "http://localhost:11434/v1"))
    openai_api_key: str = field(default_factory=lambda: env("OPENAI_API_KEY", "not-needed"))
    openai_model: str = field(default_factory=lambda: env("OPENAI_MODEL"))

    # offline | openai (Anthropic을 쓰더라도 임베딩은 둘 중 하나를 고른다)
    embedding_provider: str = field(default_factory=lambda: env("EMBEDDING_PROVIDER", "offline"))
    embedding_model: str = field(default_factory=lambda: env("EMBEDDING_MODEL"))

    # 이 점수보다 낮으면 "찾지 못했습니다"로 답한다. 정한 근거는 eval/dev_questions.json 참고.
    min_score: float = field(default_factory=lambda: float(env("MIN_SCORE", "0.34")))

    def check(self) -> None:
        """잘못된 설정은 첫 질문 때가 아니라 시작할 때 알린다."""
        if self.llm_provider not in ("offline", "anthropic", "openai"):
            raise ValueError(f"LLM_PROVIDER 값이 잘못되었습니다: {self.llm_provider}")
        if self.embedding_provider not in ("offline", "openai"):
            raise ValueError(f"EMBEDDING_PROVIDER 값이 잘못되었습니다: {self.embedding_provider}")
        if self.llm_provider == "anthropic" and not self.anthropic_api_key:
            raise ValueError("LLM_PROVIDER=anthropic이면 ANTHROPIC_API_KEY가 필요합니다")
        if self.llm_provider == "openai" and not self.openai_model:
            raise ValueError("LLM_PROVIDER=openai이면 OPENAI_MODEL이 필요합니다")
        if self.embedding_provider == "openai" and not self.embedding_model:
            raise ValueError("EMBEDDING_PROVIDER=openai이면 EMBEDDING_MODEL이 필요합니다")

    @property
    def llm_label(self) -> str:
        model = {"anthropic": self.anthropic_model, "openai": self.openai_model}.get(self.llm_provider)
        return f"{self.llm_provider}:{model}" if model else "offline"

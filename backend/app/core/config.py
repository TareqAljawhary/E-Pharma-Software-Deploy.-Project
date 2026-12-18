from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App settings, read from environment variables or a .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "E-Pharma API"
    database_url: str = "sqlite:///./epharma.db"
    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 60
    # "Keep me logged in" on the login page: the login then lasts this many days.
    remember_me_days: int = 7
    upload_dir: str = "./storage/prescriptions"
    max_upload_bytes: int = 5 * 1024 * 1024  # 5 MB (FR5)
    # Product photos the admin uploads. These are public (anyone can see a product photo),
    # so they are kept apart from prescriptions and served at /media/products/<file>.
    product_image_dir: str = "./storage/product-images"
    max_image_bytes: int = 5 * 1024 * 1024  # 5 MB
    # Pharmacist proof documents (diploma, licence). Private, like prescriptions.
    document_dir: str = "./storage/pharmacy-documents"
    cors_origins: str = "http://localhost:5173,http://localhost:5174,http://localhost:3000"
    # The E-Pharma Panel (pharmacists and admins). Always allowed, even if an older .env lists only the shop.
    panel_origin: str = "http://localhost:5174"
    # AI assistant (WP5). Leave LLM_API_KEY empty to use the offline answer.
    llm_api_key: str = ""
    llm_model: str = "claude-opus-5-5"
    llm_effort: str = "low"  # low / medium / high: more effort = slower, more thorough
    llm_timeout_seconds: float = 30.0
    # Observability. LOG_FORMAT=json writes one JSON object per log line (for Loki),
    # LOG_FORMAT=text is easier to read in a terminal.
    log_format: str = "json"
    log_level: str = "INFO"
    # Shown in the startup log and in the epharma_app_info metric, e.g. "Software Deployment Project: Tareq Aljawhary ...".
    app_owner: str = "E-Pharma Software Deployment Project"
    # /demo/slow and /demo/error exist only when this is true (to show slow requests and errors in Grafana).
    demo_endpoints: bool = False

    @field_validator("llm_api_key", "llm_model", "llm_effort", mode="before")
    @classmethod
    def _clean(cls, v):
        # People often paste the key with spaces or quotes around it ("..." or the curly
        # quotes Word/WhatsApp add). Remove them so the key still works.
        if isinstance(v, str):
            v = v.strip().strip('"\'\u201c\u201d\u2018\u2019').strip()
        return v

    @property
    def ai_enabled(self) -> bool:
        return bool(self.llm_api_key)

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        if self.panel_origin and self.panel_origin not in origins:
            origins.append(self.panel_origin)
        return origins


@lru_cache
def get_settings() -> Settings:
    return Settings()

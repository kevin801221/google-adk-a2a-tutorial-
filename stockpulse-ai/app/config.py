"""集中管理環境變數與設定值，避免散落在各模組。"""
from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()


class Settings(BaseModel):
    google_api_key: str
    gemini_model: str
    a2a_base_url: str
    allowed_origins: list[str]
    gcp_project_id: str
    gcp_region: str
    port: int

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            google_api_key=os.getenv("GOOGLE_API_KEY", ""),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            a2a_base_url=os.getenv("A2A_BASE_URL", "http://localhost:8080"),
            allowed_origins=[
                o.strip()
                for o in os.getenv(
                    "ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:8080"
                ).split(",")
                if o.strip()
            ],
            gcp_project_id=os.getenv("GCP_PROJECT_ID", "your-gcp-project-id"),
            gcp_region=os.getenv("GCP_REGION", "asia-east1"),
            port=int(os.getenv("PORT", "8080")),
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_env()

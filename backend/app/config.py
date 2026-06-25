from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    # Database
    database_url: str

    # JWT
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    # Xunfei Voiceprint
    xunfei_vp_app_id: str
    xunfei_vp_access_key_id: str
    xunfei_vp_access_key_secret: str

    # Xunfei Transcription
    xunfei_trans_app_id: str
    xunfei_trans_access_key_id: str
    xunfei_trans_access_key_secret: str

    # LLM
    minimax_api_key: str
    minimax_base_url: str = "https://api.minimax.chat/v1"
    deepseek_api_key: str
    deepseek_base_url: str = "https://api.deepseek.com/v1"
    llm_thinking_mode: str = "disabled"

    # Storage
    storage_audio_path: str = "./storage/audio"

    # API
    api_v1_prefix: str = "/api/v1"
    api_base_url: str = "http://localhost:8000"
    debug: bool = False

    # Local engine
    local_engine_enabled: bool = False
    local_engine_device: str = "auto"
    local_engine_vp_threshold: float = 0.6
    local_engine_ncpu: int = 4

    # Logging
    log_level: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()

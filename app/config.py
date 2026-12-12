import os
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    PROJECT_NAME: str = "MyYaris Backend"
    VERSION: str = "1.0.0"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Base storage directory (local to host)
    DATA_DIR: str = os.getenv(
        "MYYARIS_DATA_DIR",
        str(Path.home() / ".local" / "share" / "myyaris"),
    )

    # Database
    DATABASE_URL: str = ""
    OBD_TELEMETRY_RETENTION_DAYS: int = Field(default=0, ge=0)

    # Audio handling
    AUDIO_TEMP_DIR: str = ""
    AUDIO_RETENTION_HOURS: int = 24
    MAX_AUDIO_FILE_SIZE_BYTES: int = 15 * 1024 * 1024  # 15 MB

    # Media library & Cache (V2.0)
    LOCAL_TRACKS_DIR: str = ""
    MEDIA_CACHE_DIR: str = ""
    MEDIA_CACHE_MAX_BYTES: int = 50 * 1024 * 1024 * 1024  # 50 GB
    NETEASE_API_BASE_URL: str = "http://127.0.0.1:3001"
    DJ_PUBLIC_BASE_URL: str = ""
    DJ_SESSION_TTL_SECONDS: int = 4 * 3600

    # Offline SD download (V3.0)
    OFFLINE_CLAIM_TIMEOUT_MINUTES: int = 30
    OFFLINE_RECHECK_SECONDS: int = 7 * 24 * 3600  # saved items older than this surface stale=true (need re-verify)
    OFFLINE_MAX_CLAIM_ATTEMPTS: int = 3  # a claimed item that repeatedly times out becomes failed

    # Owner favorite playlist metadata catalog (bounded, persistent, white-listed metadata only)
    NETEASE_FAV_CHECK_TTL_SECONDS: float = 60.0  # no upstream call at all inside this window
    NETEASE_FAV_FULL_RECHECK_SECONDS: float = 6 * 3600.0  # bounded re-verify of title/cover/permission edits
    NETEASE_FAV_FORCE_MIN_INTERVAL_SECONDS: float = 15.0  # manual refresh spam guard
    NETEASE_FAV_MAX_TRACKS: int = 5000
    NETEASE_FAV_MAX_FILE_BYTES: int = 8 * 1024 * 1024

    # Task & Polling policies
    TASK_DEFAULT_EXPIRY_MINUTES: int = 60
    ACK_TIMEOUT_SECONDS: int = 30
    LONG_POLL_TIMEOUT_SECONDS: int = 20
    MAX_ACTIVE_LONG_POLL_PER_DEVICE: int = 2
    DEFAULT_CAR_DEVICE_ID: str = "car_p3pro"

    # Pre-shared tokens for authentication (Must be configured in .env or environment)
    CAR_TOKEN: str = ""
    PHONE_TOKEN: str = ""
    ADMIN_TOKEN: str = ""

    # User Account & Session Authentication (Cookie & DB Sessions)
    SESSION_COOKIE_NAME: str = "myyaris_session"
    CSRF_COOKIE_NAME: str = "myyaris_csrf"
    SESSION_EXPIRE_DAYS: int = 30
    COOKIE_SECURE: bool = True
    COOKIE_SAMESITE: str = "lax"
    MAX_FAILED_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_MINUTES: int = 15
    AVATARS_DIR: str = ""
    ENABLE_LEGACY_TOKEN_AUTH: bool = True
    ENABLE_BOOTSTRAP_ADMIN: bool = True
    ALLOWED_ORIGINS: str = "*"

    # External providers
    ASR_PROVIDER: str = "none"  # none | whisper_local | openai | mock (test only)
    ASR_API_KEY: str = ""
    NLP_PROVIDER: str = "none"  # none | openai | gemini | mock (test only)
    NLP_API_KEY: str = ""
    MAPS_PROVIDER: str = "nominatim"  # nominatim | google | none | mock (test only)
    GOOGLE_MAPS_API_KEY: str = ""

    # AI Voice Assistant (DeepSeek + Google Places New + Whisper + Chinese Edge-TTS)
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    DEEPSEEK_MODEL: str = "deepseek-chat"
    GOOGLE_PLACES_API_KEY: str = ""
    ASSISTANT_TTS_VOICE: str = "zh-CN-XiaoxiaoNeural"
    WHISPER_MODEL_SIZE: str = "small"

    # Nominatim (OpenStreetMap) Provider Settings
    NOMINATIM_BASE_URL: str = "https://nominatim.openstreetmap.org/search"
    NOMINATIM_USER_AGENT: str = "MyYaris/1.0 (https://github.com/JamesXiaoMo/MyYaris)"
    NOMINATIM_COUNTRY_CODES: str = "jp"
    NOMINATIM_RATE_LIMIT_SECONDS: float = 1.05
    NOMINATIM_CACHE_TTL_SECONDS: float = 86400.0

    # Mock fallback is strictly disabled in production to prevent fake navigation coordinates
    ALLOW_MOCK_FALLBACK: bool = False

    def init_directories(self) -> None:
        data_path = Path(self.DATA_DIR)
        data_path.mkdir(parents=True, exist_ok=True)
        if not self.AUDIO_TEMP_DIR:
            self.AUDIO_TEMP_DIR = str(data_path / "audio_temp")
        Path(self.AUDIO_TEMP_DIR).mkdir(parents=True, exist_ok=True)

        if not self.LOCAL_TRACKS_DIR:
            self.LOCAL_TRACKS_DIR = os.getenv(
                "MYYARIS_LOCAL_TRACKS_DIR",
                str(data_path / "media" / "local_tracks"),
            )
        Path(self.LOCAL_TRACKS_DIR).mkdir(parents=True, exist_ok=True)

        if not self.MEDIA_CACHE_DIR:
            self.MEDIA_CACHE_DIR = os.getenv(
                "MYYARIS_MEDIA_CACHE_DIR",
                str(data_path / "media" / "cache"),
            )
        Path(self.MEDIA_CACHE_DIR).mkdir(parents=True, exist_ok=True)

        if not self.AVATARS_DIR:
            self.AVATARS_DIR = str(data_path / "avatars")
        Path(self.AVATARS_DIR).mkdir(parents=True, exist_ok=True)

        if not self.DATABASE_URL:
            db_file = data_path / "myyaris.db"
            self.DATABASE_URL = f"sqlite:///{db_file}"


settings = Settings()
settings.init_directories()

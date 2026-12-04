import os
from functools import lru_cache
from typing import Optional

from pydantic import EmailStr, SecretStr, ValidationInfo, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

MIN_SECRET_LENGTH = 32

# Values that must never be accepted as real secrets (old defaults, template placeholders).
KNOWN_PLACEHOLDERS = {
    "change-me-in-production-use-long-random-string",
    "change-me-32-byte-key-for-prod!",
    "ChangeThisPassword123!",
    "YourSecurePassword123!",  # example from older README versions
}
GENERATE_HINT = 'generate one with: python -c "import secrets; print(secrets.token_hex(32))"'


def _is_placeholder(raw: str) -> bool:
    return raw in KNOWN_PLACEHOLDERS or raw.startswith("<") or "change-me" in raw.lower()


class Settings(BaseSettings):
    # APP_DISABLE_DOTENV=1 switches off reading .env (used by the test suite).
    # It can only disable .env, never point to a different file.
    model_config = SettingsConfigDict(
        env_file=None if os.environ.get("APP_DISABLE_DOTENV") == "1" else ".env",
        extra="ignore",
        hide_input_in_errors=True,
    )

    # Security: no defaults. The app refuses to start without strong values.
    secret_key: SecretStr
    encryption_key: SecretStr

    # JWT
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # Database
    database_url: str = "sqlite+aiosqlite:///./medical_appointments.db"

    # Rate Limiting
    rate_limit_per_minute: int = 60

    # CORS
    allowed_origins: str = "http://localhost:3000"

    # Admin: created on first start only if both are set. No defaults, so no
    # installation inherits a predictable admin account from this repo.
    admin_email: Optional[EmailStr] = None
    admin_password: Optional[SecretStr] = None

    @field_validator("secret_key", "encryption_key")
    @classmethod
    def _strong_secret(cls, value: SecretStr, info: ValidationInfo) -> SecretStr:
        raw = value.get_secret_value()
        name = info.field_name.upper()
        if _is_placeholder(raw):
            raise ValueError(f"{name} is a placeholder; {GENERATE_HINT}")
        if len(raw) < MIN_SECRET_LENGTH:
            raise ValueError(f"{name} must be at least {MIN_SECRET_LENGTH} characters; {GENERATE_HINT}")
        return value

    @field_validator("admin_password")
    @classmethod
    def _no_placeholder_admin_password(cls, value: Optional[SecretStr]) -> Optional[SecretStr]:
        if value is not None and _is_placeholder(value.get_secret_value()):
            raise ValueError("ADMIN_PASSWORD is a placeholder; set a real password or leave it unset")
        return value

    @model_validator(mode="after")
    def _admin_email_required_with_password(self) -> "Settings":
        if self.admin_password is not None and self.admin_email is None:
            raise ValueError("ADMIN_EMAIL must be set when ADMIN_PASSWORD is set")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

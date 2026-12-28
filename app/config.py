from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Dhaba Express Online"
    database_url: str = "sqlite:///./db/dhaba.db"
    secret_key: str = Field(repr=False)
    token_minutes: int = Field(default=30, gt=0)
    refresh_days: int = Field(default=7, gt=0)
    staff_username: str = "owner"
    staff_password: SecretStr
    stoves: int = Field(default=2, ge=1, le=2)
    cook_seconds: float = Field(default=2, ge=0, le=30)
    payment_timeout: float = Field(default=2, gt=0, le=2)
    payment_fail_rate: float = Field(default=0.2, ge=0, le=1)
    payment_max_delay: float = Field(default=3, ge=0)
    city_lat: float = 24.86
    city_lon: float = 67.01
    weather_url: str = "https://api.open-meteo.com/v1/forecast"
    poll_seconds: float = Field(default=0.5, gt=0)
    events_max_seconds: float = Field(default=45, gt=0)
    frontend_origins: str = ""
    secure_cookies: bool = False
    cron_secret: SecretStr | None = None

    @field_validator("secret_key")
    @classmethod
    def key_length(cls, value: str) -> str:
        if len(value.encode()) < 32:
            raise ValueError("SECRET_KEY must contain at least 32 bytes")
        return value

    @field_validator("staff_password")
    @classmethod
    def password_length(cls, value: SecretStr) -> SecretStr:
        if not 8 <= len(value.get_secret_value()) <= 64:
            raise ValueError("Staff password must contain 8 to 64 characters")
        return value

    @property
    def origins(self) -> list[str]:
        return [origin.strip().rstrip("/") for origin in self.frontend_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

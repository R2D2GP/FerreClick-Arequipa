from pydantic import model_validator
from pydantic_settings import BaseSettings

DB_FILE = "ferreclick.db"


class Settings(BaseSettings):
    use_sqlite: bool = True

    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "ferreclick"
    db_user: str = "ferre"
    db_password: str = ""

    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: str = ""

    minio_host: str = "localhost"
    minio_port: int = 9000
    minio_user: str = "ferre"
    minio_password: str = ""

    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    jwt_access_expire_minutes: int = 30
    jwt_refresh_expire_days: int = 7

    openai_api_key: str = ""
    pgvector_enabled: bool = False

    app_env: str = "development"
    app_debug: bool = True

    cors_origins: list[str] = ["*"]

    @property
    def database_url(self) -> str:
        if self.use_sqlite:
            return f"sqlite+aiosqlite:///./{DB_FILE}"
        return (
            f"postgresql+asyncpg://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )

    @model_validator(mode="after")
    def validate_production(self):
        if self.app_env != "production":
            return self

        if not self.jwt_secret_key or len(self.jwt_secret_key) < 32:
            raise ValueError(
                "JWT_SECRET_KEY must be at least 32 characters in production"
            )
        if not self.db_password:
            raise ValueError("DB_PASSWORD must be set in production")
        if not self.minio_password:
            raise ValueError("MINIO_PASSWORD must be set in production")
        if self.app_debug:
            self.app_debug = False
        return self

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    GITHUB_TOKEN: str = ""
    GITHUB_USERNAME: str = ""
    DATABASE_URL: str = "sqlite:///devfuel.db"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

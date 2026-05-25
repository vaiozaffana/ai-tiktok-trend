from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "TikTok Trend Content Generator"
    openrouter_api_key: str | None = None
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openai_api_key: str | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    tavily_api_key: str
    redis_url: str = "redis://localhost:6379/0"
    database_url: str = "sqlite:///./tiktok_trends.db"
    model: str
    markdown_output_raw_dir: str = "outputs/markdown/raw"
    markdown_output_clean_dir: str = "outputs/markdown/clean"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    
settings = Settings() # type: ignore
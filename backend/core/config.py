from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    groq_api_key: str
    groq_model: str = "llama-3.3-70b-versatile"   # free, 14400 req/day
    storage_dir: str = "storage/sessions"

    class Config:
        env_file = ".env"


settings = Settings()

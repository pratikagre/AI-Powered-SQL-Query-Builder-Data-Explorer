import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Gemini Configuration
    # Uses env GEMINI_API_KEY or loads from system.
    # Fallback to empty string if not configured.
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = "gemini-2.5-flash"
    
    # Server configuration
    host: str = "0.0.0.0"
    port: int = 8000

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

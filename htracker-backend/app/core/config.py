from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "HTRACKER Backend"
    
    # DATABASE_URL can be set to MySQL (mysql+pymysql://user:password@host/db) or PostgreSQL
    # Defaulting to SQLite for easy first run (supports both async/sync if configured correctly)
    DATABASE_URL: str = "sqlite:///./htracker.db"
    
    SECRET_KEY: str = "SUPER_SECRET_KEY_FOR_JWT_HTRACKER"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7 # 7 days
    
    VITAL_ALERT_O2_THRESHOLD: int = 90
    VITAL_ALERT_HR_MIN: int = 50
    VITAL_ALERT_HR_MAX: int = 150

    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "htracker"

    class Config:
        env_file = ".env"

settings = Settings()

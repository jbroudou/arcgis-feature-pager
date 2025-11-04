"""Configuration management for the project."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
env_path = Path(__file__).parent.parent.parent / '.env'
load_dotenv(dotenv_path=env_path)


class Config:
    """Application configuration loaded from environment variables."""

    # Project settings
    PROJECT_NAME = os.getenv('PROJECT_NAME', 'arcgis-feature-pager')
    ENVIRONMENT = os.getenv('ENVIRONMENT', 'development')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'

    # Logging settings
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_DIR = Path(__file__).parent.parent.parent / 'log'

    # ArcGIS API settings
    DEFAULT_PAGE_SIZE = int(os.getenv('DEFAULT_PAGE_SIZE', '2000'))
    DEFAULT_SLEEP = float(os.getenv('DEFAULT_SLEEP', '0.3'))
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', '3'))

    @classmethod
    def validate(cls):
        """Validate required configuration values."""
        cls.LOG_DIR.mkdir(exist_ok=True)

        # Validate numeric settings
        if cls.DEFAULT_PAGE_SIZE <= 0:
            raise ValueError("DEFAULT_PAGE_SIZE must be positive")
        if cls.DEFAULT_SLEEP < 0:
            raise ValueError("DEFAULT_SLEEP must be non-negative")
        if cls.MAX_RETRIES < 0:
            raise ValueError("MAX_RETRIES must be non-negative")


config = Config()

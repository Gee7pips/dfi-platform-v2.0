import logging
import structlog
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List

# --- Logging Setup (Structlog) ---
def configure_logging():
    """Configures structlog for structured, JSON-based logging."""
    shared_processors: List[structlog.typing.Processor] = [
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]

    if settings.ENVIRONMENT == "production":
        # Use JSON format for production (easy ingestion by Cloud Logging)
        processor = structlog.processors.JSONRenderer()
    else:
        # Use ConsoleRenderer for development (human-readable)
        processor = structlog.processors.ConsoleRenderer()

    structlog.configure(
        processors=shared_processors + [processor],
        wrapper_class=structlog.make_filtering_bound_logger(logging.NOTSET),
        cache_logger_on_first_use=True,
    )

    # Configure standard logging to use structlog
    logging.basicConfig(level=settings.LOG_LEVEL)
    
    # Capture warnings
    logging.captureWarnings(True)

    # Set up a root logger to catch standard library logging
    root_logger = logging.getLogger()
    root_logger.handlers = [
        logging.StreamHandler()
    ]
    root_logger.handlers[0].setFormatter(structlog.stdlib.ProcessorFormatter(
        processor=processor,
        foreign_pre_chain=shared_processors,
    ))

# --- Settings Model (Pydantic-Settings) ---
class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    # Core Settings
    PROJECT_NAME: str = "DFI Platform API"
    VERSION: str = "2.1.0"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    
    # API Settings
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "YOUR_SUPER_SECRET_KEY" # Placeholder - MUST be changed
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7 # 7 days
    
    # GCP Settings
    GCP_PROJECT_ID: str = "dfi-platform-prod"
    BQ_DATASET: str = "dfi_risk_data"
    VERTEX_ENDPOINT_ID: str = "sme_credit_risk_v1"
    
    # Security/Compliance Settings
    JURISDICTIONS: List[str] = ["ZA", "NG", "KE", "GH", "EG"]
    DEFAULT_JURISDICTION: str = "ZA"

settings = Settings()
configure_logging()
logger = structlog.get_logger()

# Example usage: logger.info("Application started", version=settings.VERSION, env=settings.ENVIRONMENT)

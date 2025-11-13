"""
Base Service Module
Contains common utilities and base classes for DFI services.
"""
import structlog
from typing import Dict, Any
from datetime import datetime

logger = structlog.get_logger()

class BaseService:
    """Base class for all DFI services."""
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.logger = logger.bind(service=service_name)
        self.logger.info("Service initialized")

    def _mock_delay(self, min_ms: int = 50, max_ms: int = 150):
        """Simulates network latency for mock services."""
        import time
        import random
        delay = random.randint(min_ms, max_ms) / 1000.0
        time.sleep(delay)
        self.logger.debug("Mock delay complete", duration_ms=delay * 1000)

    def get_status(self) -> Dict[str, Any]:
        """Returns the operational status of the service."""
        self._mock_delay(10, 50)
        return {
            "service_name": self.service_name,
            "status": "operational",
            "last_check": datetime.now().isoformat(),
            "dependencies": ["BigQuery", "Vertex AI"]
        }

# Initialize the logger for the module
logger = structlog.get_logger()

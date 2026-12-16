import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from codecarbon import EmissionsTracker, OutputMethod
from dotenv import load_dotenv

from .carbon_report import get_emissions_csv_path

load_dotenv()

logger = logging.getLogger(__name__)

carbon_status: dict[str, Any] = {
    "enabled": False,
    "tracking": False,
    "projectName": "pyro-openwebcams-backend",
    "finalEmissionsKg": None,
    "error": None,
}

tracker: EmissionsTracker | None = None


def _enabled() -> bool:
    return os.getenv("CODECARBON_ENABLED", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


@asynccontextmanager
async def carbon_lifespan() -> AsyncIterator[None]:
    global tracker

    project_name = os.getenv(
        "CODECARBON_PROJECT_NAME", "pyro-openwebcams-backend"
    )
    output_path = get_emissions_csv_path()

    carbon_status.update(
        {
            "enabled": _enabled(),
            "tracking": False,
            "projectName": project_name,
            "finalEmissionsKg": None,
            "error": None,
        }
    )

    if carbon_status["enabled"]:
        os.makedirs(output_path.parent, exist_ok=True)
        try:
            tracker = EmissionsTracker(
                project_name=project_name,
                output_dir=str(output_path.parent),
                output_file=output_path.name,
                output_methods=[OutputMethod.CSV],
                log_level="error",
            )
            tracker.start()
            carbon_status["tracking"] = True
        except Exception as error:
            carbon_status["error"] = str(error)
            logger.warning("CodeCarbon tracking could not start: %s", error)

    try:
        yield
    finally:
        if tracker is not None:
            try:
                emissions = tracker.stop()
                carbon_status["finalEmissionsKg"] = emissions
            except Exception as error:
                carbon_status["error"] = str(error)
                logger.warning("CodeCarbon tracking could not stop cleanly: %s", error)
            finally:
                carbon_status["tracking"] = False
                tracker = None

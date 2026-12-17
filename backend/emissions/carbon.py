import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from codecarbon import EmissionsTracker, OutputMethod
from dotenv import load_dotenv

from .carbon_report import get_emissions_csv_path

load_dotenv()

logger = logging.getLogger(__name__)


def _enabled() -> bool:
    return os.getenv("CODECARBON_ENABLED", "false").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


@asynccontextmanager
async def carbon_lifespan() -> AsyncIterator[None]:
    project_name = os.getenv(
        "CODECARBON_PROJECT_NAME", "pyro-openwebcams-backend"
    )
    output_path = get_emissions_csv_path()
    tracker: EmissionsTracker | None = None

    if _enabled():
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
        except Exception as error:
            tracker = None
            logger.warning("CodeCarbon tracking could not start: %s", error)

    try:
        yield
    finally:
        if tracker is not None:
            try:
                emissions = tracker.stop()
                logger.info("Backend emissions: %s kgCO2eq", emissions)
            except Exception as error:
                logger.warning("CodeCarbon tracking could not stop cleanly: %s", error)

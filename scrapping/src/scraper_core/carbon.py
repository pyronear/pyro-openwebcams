import logging
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from codecarbon import EmissionsTracker, OutputMethod

logger = logging.getLogger(__name__)


def _enabled() -> bool:
    return os.getenv("CODECARBON_ENABLED", "true").strip().lower() == "true"


@contextmanager
def track_emissions() -> Iterator[None]:
    if not _enabled():
        yield
        return

    output_dir = Path(__file__).resolve().parents[2] / "emissions"
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        tracker = EmissionsTracker(
            project_name="pyro-openwebcams-scraper",
            output_dir=str(output_dir),
            output_file="scraper_emissions.csv",
            output_methods=[OutputMethod.CSV],
            log_level="error",
        )
        tracker.start()
    except Exception as error:
        logger.warning("CodeCarbon tracking could not start: %s", error)
        yield
        return

    try:
        yield
    finally:
        try:
            emissions = tracker.stop()
            logger.info("CodeCarbon scraper emissions: %s kgCO2eq", emissions)
        except Exception as error:
            logger.warning("CodeCarbon tracking could not stop cleanly: %s", error)

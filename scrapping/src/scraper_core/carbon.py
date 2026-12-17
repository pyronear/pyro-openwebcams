import logging
import os
from contextlib import contextmanager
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

    tracker_options = {}
    experiment_id = os.getenv("CODECARBON_SCRAPER_EXPERIMENT_ID", "").strip()
    if experiment_id:
        tracker_options["experiment_id"] = experiment_id

    try:
        tracker = EmissionsTracker(
            project_name="pyro-openwebcams-scraper",
            output_methods=[OutputMethod.API],
            log_level="error",
            **tracker_options,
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

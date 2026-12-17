import asyncio

from codecarbon import OutputMethod

from emissions import carbon


def test_tracker_sends_emissions_to_codecarbon_api(monkeypatch):
    monkeypatch.setenv("CODECARBON_ENABLED", "true")
    monkeypatch.setenv("CODECARBON_API_KEY", "test-api-key")
    monkeypatch.setenv("CODECARBON_EXPERIMENT_ID", "test-experiment-id")
    monkeypatch.setenv(
        "CODECARBON_BACKEND_EXPERIMENT_ID", "backend-experiment-id"
    )
    tracker_options = {}

    class FakeTracker:
        def __init__(self, **kwargs):
            tracker_options.update(kwargs)

        def start(self):
            pass

        def stop(self):
            return 0.001

    monkeypatch.setattr(carbon, "EmissionsTracker", FakeTracker)

    async def run_tracker():
        async with carbon.carbon_lifespan():
            pass

    asyncio.run(run_tracker())

    assert tracker_options["output_methods"] == [
        OutputMethod.API,
    ]
    assert tracker_options["experiment_id"] == "backend-experiment-id"

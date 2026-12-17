import pytest

from scraper_core import carbon


def test_tracking_is_enabled_by_default(monkeypatch):
    monkeypatch.delenv("CODECARBON_ENABLED", raising=False)
    events = []

    class FakeTracker:
        def __init__(self, **kwargs):
            events.append(("init", kwargs))

        def start(self):
            events.append("start")

        def stop(self):
            events.append("stop")
            return 0.001

    monkeypatch.setattr(carbon, "EmissionsTracker", FakeTracker)
    with carbon.track_emissions():
        pass

    assert events[0][0] == "init"
    assert events[0][1]["output_methods"] == [
        carbon.OutputMethod.CSV,
        carbon.OutputMethod.API,
    ]
    assert events[1:] == ["start", "stop"]


def test_tracking_can_be_disabled_explicitly(monkeypatch):
    monkeypatch.setenv("CODECARBON_ENABLED", "false")

    def unexpected_tracker(**kwargs):
        raise AssertionError("tracker should not be created")

    monkeypatch.setattr(carbon, "EmissionsTracker", unexpected_tracker)

    with carbon.track_emissions():
        pass


def test_tracker_stops_when_scrape_fails(monkeypatch):
    monkeypatch.setenv("CODECARBON_ENABLED", "true")
    events = []

    class FakeTracker:
        def __init__(self, **kwargs):
            events.append(("init", kwargs))

        def start(self):
            events.append("start")

        def stop(self):
            events.append("stop")
            return 0.001

    monkeypatch.setattr(carbon, "EmissionsTracker", FakeTracker)

    with pytest.raises(RuntimeError, match="scrape failed"):
        with carbon.track_emissions():
            raise RuntimeError("scrape failed")

    assert events[0][0] == "init"
    assert events[1:] == ["start", "stop"]


def test_scrape_continues_if_tracker_cannot_start(monkeypatch):
    monkeypatch.setenv("CODECARBON_ENABLED", "true")

    def failing_tracker(**kwargs):
        raise RuntimeError("tracker unavailable")

    monkeypatch.setattr(carbon, "EmissionsTracker", failing_tracker)
    ran = False

    with carbon.track_emissions():
        ran = True

    assert ran

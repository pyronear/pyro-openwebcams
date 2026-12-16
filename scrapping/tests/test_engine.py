import requests

from fakes import FakeSession, make_response
from scraper_core.api_store import ApiWebcamStore, SubmitOutcome, to_webcam_update
from scraper_core.engine import ScraperEngine
from scraper_core.models import ScrapedItem
from sources.base import BaseWebSource


class FakeSource(BaseWebSource):
    name = "fake"

    def __init__(self, items: list[ScrapedItem]) -> None:
        self.items = {item.url: item for item in items}

    def discover_candidates(self, session):
        return [{"url": url} for url in self.items]

    def accepts(self, session, candidate):
        return True, None

    def build_item(self, session, candidate, reason):
        return self.items[candidate["url"]]


class RecordingStore:
    def __init__(self) -> None:
        self.submitted: list[str] = []

    def submit(self, item: ScrapedItem) -> SubmitOutcome:
        self.submitted.append(item.url)
        return SubmitOutcome.CREATED


def cam(url: str, name: str = "Cam", reachable: bool = True) -> ScrapedItem:
    return ScrapedItem(
        source_name="fake",
        url=url,
        name=name,
        latitude=45.5,
        longitude=6.5,
        is_reachable=reachable,
        http_status=200 if reachable else 404,
    )


def run(items: list[ScrapedItem], store) -> list[ScrapedItem]:
    engine = ScraperEngine(FakeSource(items), store, delay_seconds=0, session=FakeSession())
    return engine.run()


def test_same_camera_under_several_urls_is_submitted_once():
    store = RecordingStore()

    run([cam("https://x/a/photo"), cam("https://x/a/live")], store)

    assert store.submitted == ["https://x/a/photo"]


def test_unreachable_pages_are_not_submitted():
    store = RecordingStore()

    run([cam("https://x/ok", "Ok"), cam("https://x/ko", "Ko", reachable=False)], store)

    assert store.submitted == ["https://x/ok"]


def test_api_rejection_does_not_stop_the_run():
    class RejectingStore(RecordingStore):
        def submit(self, item):
            super().submit(item)
            raise requests.HTTPError(response=make_response(422, {"detail": "invalid"}))

    store = RejectingStore()

    run([cam("https://x/a", "A"), cam("https://x/b", "B")], store)

    assert store.submitted == ["https://x/a", "https://x/b"]


def test_api_store_maps_conflicts_and_sends_webcam_create_payload():
    sent = []

    def post(url, payload):
        sent.append((url, payload))
        field = {"Dup url": "url", "Dup name": "name"}.get(payload["name"])
        if field:
            return make_response(409, {"detail": {"code": "duplicate", "field": field}})
        return make_response(201)

    store = ApiWebcamStore("http://api/", session=FakeSession(post=post))

    assert store.submit(cam("https://x/1", "New")) == SubmitOutcome.CREATED
    assert store.submit(cam("https://x/2", "Dup url")) == SubmitOutcome.DUPLICATE_URL
    assert store.submit(cam("https://x/3", "Dup name")) == SubmitOutcome.DUPLICATE_NAME
    assert sent[0] == (
        "http://api/api/v1/webcams",
        {
            "name": "New",
            "url": "https://x/1",
            "angleOfView": 90.0,
            "latitude": 45.5,
            "longitude": 6.5,
            "elevation": None,
            "refreshMinutes": None,
            "mediaType": None,
            "activityStatus": None,
        },
    )


def conflict(field: str, existing_id: str, existing_url: str):
    detail = {"code": "duplicate", "field": field, "id": existing_id, "url": existing_url}
    return lambda url, payload: make_response(409, {"detail": detail})


def measured_cam(url: str, **fields) -> ScrapedItem:
    item = cam(url)
    for key, value in fields.items():
        setattr(item, key, value)
    return item


def test_api_store_updates_the_same_camera_with_patch():
    patched = []
    session = FakeSession(
        post=conflict("name", "abc", "https://x/1"),
        patch=lambda url, payload: patched.append((url, payload)) or make_response(200),
    )
    store = ApiWebcamStore("http://api", session=session)
    item = measured_cam(
        "https://x/1", refresh_minutes=10, media_type="IMAGE", activity_status="ACTIVE"
    )

    assert store.submit(item) == SubmitOutcome.UPDATED
    assert patched == [
        (
            "http://api/api/v1/webcams/abc",
            {"refreshMinutes": 10, "mediaType": "IMAGE", "activityStatus": "ACTIVE"},
        )
    ]


def test_api_store_never_touches_another_webcam_with_the_same_name():
    session = FakeSession(post=conflict("name", "abc", "https://elsewhere/cam"))
    store = ApiWebcamStore("http://api", session=session)

    assert store.submit(measured_cam("https://x/1", refresh_minutes=10)) == (
        SubmitOutcome.DUPLICATE_NAME
    )
    assert ("PATCH", "http://api/api/v1/webcams/abc") not in session.calls


def test_webcam_update_keeps_previous_measures_but_clears_live_refresh():
    assert to_webcam_update(measured_cam("https://x/1", activity_status="ACTIVE")) == {
        "activityStatus": "ACTIVE"
    }
    assert to_webcam_update(measured_cam("https://x/1", media_type="LIVE")) == {
        "mediaType": "LIVE",
        "refreshMinutes": None,
    }

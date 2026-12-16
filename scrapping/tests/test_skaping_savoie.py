from datetime import datetime
from zoneinfo import ZoneInfo

from fakes import FakeSession, make_response
from scraper_core.media_timing import MediaType
from sources.skaping_savoie import (
    SkapingSavoieSource,
    normalize_url,
    parse_map,
    parse_media_type,
    parse_slugs,
    parse_snapshot_url,
)


def popup(idx: int, path: str) -> str:
    """Reproduit le JavaScript de la carte Skaping pour un popup."""
    content = (
        f'<div><iframe src=\\"//www.skaping.com/{path}\\"></iframe></div>'
        f'<br /><a target=\\"_blank\\" href=\\"http://www.skaping.com/{path}\\">x</a>'
    )
    return f'windows[{idx}] = L.popup({{\n autoClose: false\n}}).setContent("{content}");\n'


def marker(idx: int, lat: float, lon: float) -> str:
    return (
        f"markers[{idx}] = L.marker([{lat}, {lon}], {{ icon: customIcon,\n}}).addTo(map)\n"
        f".bindPopup(windows[{idx}]);\n"
    )


def test_parse_map_pairs_each_marker_with_its_own_popup():
    # Sur le vrai site, windows[N] est déclaré avant markers[N] : chaque marqueur
    # doit garder SA popup, pas celle du marqueur suivant.
    html = (
        popup(1, "pra-loup/molanes")
        + marker(1, 44.36, 6.60)
        + popup(2, "quiberon/port-haliguen")
        + marker(2, 47.48, -3.10)
    )

    candidates = {c["url"]: c for c in parse_map(html)}

    assert candidates["https://www.skaping.com/pra-loup/molanes"]["lat"] == 44.36
    assert candidates["https://www.skaping.com/quiberon/port-haliguen"]["lat"] == 47.48


def test_parse_map_prefers_main_page_over_video_view():
    html = (
        popup(1, "brehal/plage/video")
        + marker(1, 48.9, -1.5)
        + popup(2, "brehal/plage")
        + marker(2, 48.9, -1.5)
    )

    assert [c["url"] for c in parse_map(html)] == ["https://www.skaping.com/brehal/plage"]


def test_normalize_url():
    assert normalize_url("//www.skaping.com/a/b/") == "https://www.skaping.com/a/b"
    assert normalize_url("http://www.skaping.com/a") == "https://www.skaping.com/a"
    assert normalize_url("/a/b") == "https://www.skaping.com/a/b"


def test_parse_slugs():
    assert parse_slugs("https://www.skaping.com/valdisere/la-daille/video") == (
        "valdisere",
        "la-daille/video",
    )
    assert parse_slugs("https://www.skaping.com/valdisere") == ("valdisere", None)


def geo_api(code: str, nom: str):
    return lambda url, params: make_response(200, [{"nom": nom, "codeDepartement": code}])


def test_accepts_rejects_far_away_points_without_network_call():
    session = FakeSession()

    accepted, _ = SkapingSavoieSource().accepts(session, {"lat": 47.48, "lon": -3.10})

    assert not accepted
    assert session.calls == []


def test_accepts_relies_on_the_departement_of_the_commune():
    source = SkapingSavoieSource()
    annecy = {"lat": 45.899, "lon": 6.129}  # dans le rectangle, mais en Haute-Savoie

    assert source.accepts(FakeSession(get=geo_api("74", "Annecy")), annecy) == (False, None)
    assert source.accepts(FakeSession(get=geo_api("73", "Bonneval-sur-Arc")), annecy) == (
        True,
        "Bonneval-sur-Arc (73)",
    )


def test_build_item_reads_page_metadata():
    page = (
        '<html><head><title>fallback</title>'
        '<meta property="og:title" content=" Webcam - Tignes 360 ">'
        '<meta name="description" content="Vue sur le lac">'
        '<meta property="og:image" content="//cdn.skaping.com/img.jpg">'
        "</head></html>"
    )
    session = FakeSession(get=lambda url, params: make_response(200, text=page))
    candidate = {"url": "https://www.skaping.com/tignes/lac", "lat": 45.46, "lon": 6.90}

    item = SkapingSavoieSource().build_item(session, candidate, "Tignes (73)")

    assert item.name == "Webcam - Tignes 360"
    assert item.angle_of_view == 360.0
    assert item.description == "Vue sur le lac"
    assert item.snapshot_url == "https://cdn.skaping.com/img.jpg"
    assert item.is_reachable


def test_build_item_marks_unreachable_pages():
    session = FakeSession(get=lambda url, params: make_response(404, text="not found"))
    candidate = {
        "url": "https://www.skaping.com/zone/cam",
        "lat": 45.4,
        "lon": 6.5,
        "zone": "zone",
        "cam_slug": "cam",
    }

    item = SkapingSavoieSource().build_item(session, candidate, None)

    assert not item.is_reachable
    assert item.http_status == 404
    assert item.name == "Zone - Cam"


def test_parse_media_type():
    assert parse_media_type('"player":{"mediaTypes":["image"]}') == MediaType.IMAGE
    assert parse_media_type('"mediaTypes":["video"]') == MediaType.VIDEO
    assert parse_media_type('"mediaTypes":["frame"]') == MediaType.LIVE
    assert parse_media_type('"mediaTypes":["video","image"]') == MediaType.IMAGE
    assert parse_media_type("<html></html>") is None


def test_parse_snapshot_url_handles_photos_and_videos():
    base = "https://skaping.s3.gra.io.cloud.ovh.net/grand-lac/grand-port"
    paris = ZoneInfo("Europe/Paris")

    assert parse_snapshot_url(f"{base}/2026/12/16/large/12-00.jpg") == (
        base,
        "large/",
        datetime(2026, 12, 16, 12, 0, tzinfo=paris),
    )
    assert parse_snapshot_url(f"{base}/2026/12/16/11-51.jpg") == (
        base,
        "",
        datetime(2026, 12, 16, 11, 51, tzinfo=paris),
    )
    assert parse_snapshot_url("https://cdn.example.org/live/thumbnail.jpg") is None


def camera_page(media_types: str, og_image: str) -> str:
    return (
        f'<html><head><meta property="og:image" content="{og_image}"></head>'
        f'<body><script>var config = {{"player":{{"mediaTypes":{media_types}}}}};'
        "</script></body></html>"
    )


def test_build_item_measures_refresh_and_activity_of_a_photo_webcam():
    base = "https://skaping.s3.gra.io.cloud.ovh.net/valmorel/col"
    published = {f"{base}/2026/12/16/large/{t}.jpg" for t in ("11-30", "11-45", "12-00")}
    session = FakeSession(
        get=lambda url, params: make_response(
            200, text=camera_page('["image"]', f"{base}/2026/12/16/large/12-00.jpg")
        ),
        head=lambda url: make_response(200 if url in published else 403),
    )
    source = SkapingSavoieSource(
        probe_delay_seconds=0,
        now=lambda: datetime(2026, 12, 16, 12, 20, tzinfo=ZoneInfo("Europe/Paris")),
    )
    candidate = {"url": "https://www.skaping.com/valmorel/col", "lat": 45.4, "lon": 6.4}

    item = source.build_item(session, candidate, None)

    assert item.media_type == "IMAGE"
    assert item.refresh_intervals == [15, 15]
    assert item.refresh_minutes == 15
    assert item.activity_status == "ACTIVE"
    assert item.last_media_at == "2026-12-16T12:00:00+01:00"


def test_build_item_keeps_no_refresh_for_a_live_stream():
    thumbnail = "https://cdn.example.org/live/thumbnail.jpg"
    session = FakeSession(
        get=lambda url, params: make_response(200, text=camera_page('["frame"]', thumbnail)),
        head=lambda url: make_response(
            200, headers={"Last-Modified": "Wed, 02 Dec 2026 10:00:00 GMT"}
        ),
    )
    source = SkapingSavoieSource(
        probe_delay_seconds=0,
        now=lambda: datetime(2026, 12, 16, 12, 0, tzinfo=ZoneInfo("Europe/Paris")),
    )
    candidate = {"url": "https://www.skaping.com/chambery/live", "lat": 45.5, "lon": 5.9}

    item = source.build_item(session, candidate, None)

    assert item.media_type == "LIVE"
    assert item.refresh_minutes is None
    assert item.activity_status == "INACTIVE"  # vignette figée depuis 14 jours
    assert session.calls == [("GET", candidate["url"]), ("HEAD", thumbnail)]

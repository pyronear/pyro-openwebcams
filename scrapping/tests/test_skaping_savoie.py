from fakes import FakeSession, make_response
from sources.skaping_savoie import (
    SkapingSavoieSource,
    normalize_url,
    parse_map,
    parse_slugs,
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

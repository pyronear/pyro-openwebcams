from fakes import FakeSession, make_response
from sources.france_montagnes_savoie import (
    FranceMontagnesSavoieSource,
    clean_webcam_url,
    format_station_name,
    parse_elevation,
    parse_listing_station_urls,
    parse_station_page,
)


def station_html(
    title: str,
    lat: str,
    lng: str,
    links: list[tuple[str, str]],
    include_section: bool = True,
) -> str:
    items = "\n".join(
        f'<li><a href="{href}">{label}</a></li>' for label, href in links
    )
    section = (
        f'<div id="section-webcams"><ul>{items}</ul></div>' if include_section else ""
    )
    return (
        f"<html><body><h1>{title}</h1>"
        f'<div data-lat="{lat}" data-lng="{lng}"></div>'
        f"{section}</body></html>"
    )


def test_parse_listing_station_urls_extracts_unique_station_links():
    html = """
    <html><body>
      <a href="/sit/tignes-statanmsm01730049/">Tignes</a>
      <a href="https://www.france-montagnes.com/sit/aussois-statanmsm01730003">Aussois</a>
      <a href="/sit/tignes-statanmsm01730049/">Doublon</a>
      <a href="/webcams-des-stations-de-ski/">Ignorer</a>
    </body></html>
    """
    assert parse_listing_station_urls(html) == [
        "https://www.france-montagnes.com/sit/tignes-statanmsm01730049/",
        "https://www.france-montagnes.com/sit/aussois-statanmsm01730003/",
    ]


def test_clean_webcam_url_strips_stray_encoded_quotes_and_ignores_invalid():
    assert (
        clean_webcam_url("http://m.webcam-hd.com/valfrejus/cam?pk=1%22")
        == "http://m.webcam-hd.com/valfrejus/cam?pk=1"
    )
    assert clean_webcam_url("//cdn.example.com/cam") == "https://cdn.example.com/cam"
    assert clean_webcam_url("#section-webcams") is None
    assert (
        clean_webcam_url("https://www.france-montagnes.com/webcams-des-stations-de-ski/")
        is None
    )


def test_format_station_name_handles_uppercase_and_french_elisions():
    assert format_station_name("TIGNES") == "Tignes"
    assert format_station_name("VAL D'ISÈRE") == "Val d'Isère"
    assert format_station_name("SAINT SORLIN D'ARVES") == "Saint Sorlin d'Arves"


def test_parse_elevation_extracts_plausible_altitudes_only():
    assert parse_elevation("Webcam Front de neige 1650m") == 1650
    assert parse_elevation("Domaine nordique - Alt. 1450 m") == 1450
    assert parse_elevation("2434m - Méribel (Tougnète)") == 2434
    assert parse_elevation("Webcam TS Mollaret (2000m") == 2000
    assert parse_elevation("Tignes 360") is None
    assert parse_elevation("Snowcam 2026") is None


def test_parse_station_page_skips_generic_hub_link_when_specific_cams_exist():
    html = station_html(
        "LES MENUIRES",
        " 45.324 ",
        " 6.5385 ",
        [
            ("Toutes les webcams de la station", "https://lesmenuires.com/fr/webcams"),
            ("La Croisette", "https://www.skaping.com/lesmenuires/croisette"),
            ("Le clocher", "https://lesmenuires.com/fr/webcam-clocher"),
        ],
    )

    candidates = parse_station_page(
        html, "https://www.france-montagnes.com/sit/les-menuires-statanmsm01730030/"
    )

    assert [c["url"] for c in candidates] == [
        "https://www.skaping.com/lesmenuires/croisette",
        "https://lesmenuires.com/fr/webcam-clocher",
    ]
    assert candidates[0]["lat"] == 45.324
    assert candidates[0]["lon"] == 6.5385
    assert candidates[0]["station_name"] == "Les Menuires"


def test_parse_station_page_keeps_hub_link_if_only_link_and_deduplicates_urls():
    corbier_html = station_html(
        "LE CORBIER",
        "45.2396",
        "6.2682",
        [("Webcams du Corbier", "https://www.le-corbier.com/webcams/")],
    )
    courchevel_html = station_html(
        "COURCHEVEL",
        "45.4122",
        "6.6372",
        [
            ("La Croisette", "https://courchevel.com/fr/livecams/webcam/"),
            ("Les Chenus", "https://courchevel.com/fr/livecams/webcam"),
        ],
    )

    assert len(parse_station_page(corbier_html, "https://www.france-montagnes.com/sit/le-corbier/")) == 1
    assert len(parse_station_page(courchevel_html, "https://www.france-montagnes.com/sit/courchevel/")) == 1


def test_discover_candidates_paginates_and_stops_on_empty_page():
    page1 = '<a href="/sit/tignes-1/">Tignes</a>'
    page2 = '<a href="/sit/aussois-2/">Aussois</a>'
    page3 = "<html><body>vide</body></html>"
    tignes = station_html(
        "TIGNES",
        "45.4696",
        "6.9",
        [("Tignes le Lac", "https://tignes.roundshot.com/lac/")],
    )
    aussois = station_html(
        "AUSSOIS",
        "45.2295",
        "6.7392",
        [("Armoise", "http://www.trinum.com/ibox/ftpcam/small_aussois_armoise.jpg")],
    )

    pages = {
        "https://www.france-montagnes.com/les-stations-en-savoie-fr/": make_response(200, text=page1),
        "https://www.france-montagnes.com/les-stations-en-savoie-fr/page/2/": make_response(200, text=page2),
        "https://www.france-montagnes.com/les-stations-en-savoie-fr/page/3/": make_response(200, text=page3),
        "https://www.france-montagnes.com/sit/tignes-1/": make_response(200, text=tignes),
        "https://www.france-montagnes.com/sit/aussois-2/": make_response(200, text=aussois),
    }
    session = FakeSession(get=lambda url, params: pages.get(url, make_response(404)))

    candidates = FranceMontagnesSavoieSource().discover_candidates(session)

    assert [c["url"] for c in candidates] == [
        "https://tignes.roundshot.com/lac/",
        "http://www.trinum.com/ibox/ftpcam/small_aussois_armoise.jpg",
    ]


def test_accepts_caches_geo_api_calls_for_same_station_coordinates():
    calls = 0

    def get(url, params):
        nonlocal calls
        calls += 1
        return make_response(200, [{"nom": "Tignes", "codeDepartement": "73"}])

    session = FakeSession(get=get)
    source = FranceMontagnesSavoieSource()
    cand_a = {"lat": 45.4696, "lon": 6.9}
    cand_b = {"lat": 45.4696, "lon": 6.9}

    assert source.accepts(session, cand_a) == (True, "Tignes (73)")
    assert source.accepts(session, cand_b) == (True, "Tignes (73)")
    assert calls == 1


def test_build_item_handles_roundshot_html_and_direct_jpeg_snapshot():
    roundshot_html = (
        '<html><head><title>Tignes - Le Lac</title>'
        '<meta property="og:title" content="">'
        '<meta property="og:image" content="/cams/220">'
        "</head></html>"
    )
    img_resp = make_response(200, text="binary-jpeg")
    img_resp.headers["Content-Type"] = "image/jpeg"

    responses = {
        "https://tignes.roundshot.com/lac/": make_response(200, text=roundshot_html),
        "http://www.trinum.com/cam.jpg": img_resp,
    }
    session = FakeSession(get=lambda url, params: responses[url])
    source = FranceMontagnesSavoieSource()

    item_html = source.build_item(
        session,
        {
            "url": "https://tignes.roundshot.com/lac/",
            "label": "Tignes le Lac",
            "station_name": "Tignes",
            "external_id": "tignes-statanmsm01730049",
            "lat": 45.4696,
            "lon": 6.9,
            "elevation": None,
        },
        "Tignes (73)",
    )
    assert item_html.name == "Tignes le Lac"
    assert item_html.angle_of_view == 360.0
    assert item_html.snapshot_url == "https://tignes.roundshot.com/cams/220"
    assert item_html.is_reachable

    item_img = source.build_item(
        session,
        {
            "url": "http://www.trinum.com/cam.jpg",
            "label": "Sommet 2400m",
            "station_name": "Aussois",
            "external_id": "aussois",
            "lat": 45.2295,
            "lon": 6.7392,
            "elevation": 2400,
        },
        "Aussois (73)",
    )
    assert item_img.name == "Aussois - Sommet 2400m"
    assert item_img.elevation == 2400
    assert item_img.snapshot_url == "http://www.trinum.com/cam.jpg"
    assert item_img.is_reachable


def test_build_item_marks_unreachable_pages():
    session = FakeSession(get=lambda url, params: make_response(404, text="not found"))
    item = FranceMontagnesSavoieSource().build_item(
        session,
        {
            "url": "https://example.com/dead",
            "label": "Snowpark",
            "station_name": "Tignes",
            "lat": 45.4696,
            "lon": 6.9,
        },
        "Tignes (73)",
    )
    assert not item.is_reachable
    assert item.http_status == 404
    assert item.name == "Tignes - Snowpark"

"""Webcam URL normalization, shared by every source (form, scrapers).

The same camera often reaches the API under slightly different URLs: with or
without a trailing slash, with http or https, with an uppercase host. URLs are
stored in one normal form, and duplicates are looked up across these variants.
"""

from urllib.parse import urlsplit, urlunsplit

DEFAULT_PORTS = {"http": 80, "https": 443}


def normalize_webcam_url(url: str) -> str:
    """Normal form of a webcam URL.

    Lowercases the scheme and host, drops the default port and the trailing
    slash of the path. The scheme itself is kept: some webcams are only served
    over http, so rewriting it to https could break the link. The query string
    and the fragment are kept, as they can select a camera on a shared page.
    """
    parts = urlsplit(url.strip())
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower()
    if parts.port is not None and parts.port != DEFAULT_PORTS.get(scheme):
        host = f"{host}:{parts.port}"
    if parts.username:
        credentials = parts.username
        if parts.password:
            credentials += f":{parts.password}"
        host = f"{credentials}@{host}"
    return urlunsplit(
        (scheme, host, parts.path.rstrip("/"), parts.query, parts.fragment)
    )


def url_variants(url: str) -> list[str]:
    """URLs that denote the same webcam as `url`, for the duplicate check.

    `url` is expected in normal form. The variants cover the other scheme
    (http/https) and a trailing slash, so that URLs stored before
    normalization existed are still found.
    """
    parts = urlsplit(url)
    schemes = {parts.scheme} | (
        {"http", "https"} if parts.scheme in DEFAULT_PORTS else set()
    )
    variants = []
    for scheme in sorted(schemes):
        for path in (parts.path, parts.path + "/"):
            variants.append(
                urlunsplit(
                    (scheme, parts.netloc, path, parts.query, parts.fragment)
                )
            )
    return variants

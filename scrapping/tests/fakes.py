import json

import requests


def make_response(status_code: int, body: object = None, text: str | None = None) -> requests.Response:
    resp = requests.Response()
    resp.status_code = status_code
    content = text if text is not None else json.dumps(body if body is not None else {})
    resp._content = content.encode("utf-8")
    resp.encoding = "utf-8"
    return resp


class FakeSession:
    """Remplace `requests.Session` : renvoie des réponses préparées et garde les appels."""

    def __init__(self, get=None, post=None) -> None:
        self._get = get or (lambda url, params: make_response(404))
        self._post = post or (lambda url, payload: make_response(201))
        self.calls: list[tuple[str, str]] = []

    def get(self, url, params=None, timeout=None, **kwargs):
        self.calls.append(("GET", url))
        return self._get(url, params)

    def post(self, url, json=None, timeout=None, **kwargs):
        self.calls.append(("POST", url))
        return self._post(url, json)

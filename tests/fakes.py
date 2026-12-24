"""A minimal stand-in for requests.Session so acquisition tests never touch the network."""

from __future__ import annotations

import json

import requests


class FakeResponse:
    def __init__(
        self,
        body=b"",
        status: int = 200,
        headers: dict | None = None,
        url: str = "",
        set_length: bool = True,
    ):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
            headers = {"Content-Type": "application/json", **(headers or {})}
        elif isinstance(body, str):
            body = body.encode()
        self.content = body
        self.status_code = status
        self.headers = dict(headers or {})
        if set_length:
            self.headers.setdefault("Content-Length", str(len(body)))
        self.url = url

    @property
    def text(self) -> str:
        return self.content.decode("utf-8", errors="replace")

    def json(self):
        return json.loads(self.content)

    def iter_content(self, size):
        for i in range(0, len(self.content), size):
            yield self.content[i : i + size]

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code} for {self.url}")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeSession:
    """Routes are {(METHOD, url): FakeResponse | callable(params, data) -> FakeResponse}."""

    def __init__(self, routes: dict):
        self.routes = routes
        self.calls: list[tuple[str, str, dict | None, dict | None]] = []

    def request(self, method, url, params=None, data=None, **kwargs):
        self.calls.append((method, url, params, data))
        route = self.routes.get((method, url))
        if route is None and method == "HEAD":
            route = self.routes.get(("GET", url))
        if route is None:
            return FakeResponse(b"not found", status=404, url=url)
        resp = route(params, data) if callable(route) else route
        resp.url = resp.url or url
        return resp

    def get(self, url, params=None, **kwargs):
        return self.request("GET", url, params=params)

    def post(self, url, data=None, **kwargs):
        return self.request("POST", url, data=data)

    def head(self, url, **kwargs):
        return self.request("HEAD", url)

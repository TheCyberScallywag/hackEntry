"""The server-rendered pages, as one signed-in person at a time: cookie session and CSRF."""

import re

from fastapi.testclient import TestClient

from app.runtime import DEMO_PASSWORD, Runtime
from tests.support.demo import demo_email

CSRF_RE = re.compile(r'name="csrf_token" value="([^"]+)"')


class Web:
    """A TestClient plus helpers to act as one signed-in person at a time."""

    def __init__(self, client: TestClient) -> None:
        self.client = client

    @property
    def rt(self) -> Runtime:
        return self.client.app.state.rt

    def csrf(self, path: str = "/signin") -> str:
        match = CSRF_RE.search(self.client.get(path).text)
        assert match, f"no CSRF token on {path}"
        return match.group(1)

    def sign_in(self, key: str, password: str = DEMO_PASSWORD) -> Web:
        self.client.cookies.clear()
        token = self.csrf("/signin")
        r = self.client.post(
            "/signin",
            data={"email": demo_email(key), "password": password, "csrf_token": token},
            follow_redirects=False,
        )
        assert r.status_code == 303, r.text
        return self

    def post(self, path: str, data: dict | None = None, *, csrf_from: str = "/home", **kw):
        payload = {"csrf_token": self.csrf(csrf_from), **(data or {})}
        return self.client.post(path, data=payload, follow_redirects=False, **kw)

    def get(self, path: str, **kw):
        return self.client.get(path, **kw)

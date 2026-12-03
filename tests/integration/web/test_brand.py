"""The brand on the running web app: its theme, title and images come from brand/brand.toml.
The brand kit itself is tested in tests/unit/test_brandkit.py."""

import re

from app import brandkit
from app.brandkit import load
from tests.support.web import Web

HEX = re.compile(r"#[0-9a-fA-F]{6}\b")


def test_the_web_app_serves_the_brand(web: Web):
    brand = load()
    css = web.client.get("/theme.css")
    assert css.status_code == 200 and css.headers["content-type"].startswith("text/css")
    assert css.text == brandkit.tokens_css(brand)
    page = web.client.get("/").text
    assert f"<title>{brand.tagline} · {brand.name}</title>" in page
    assert 'href="/theme.css"' in page and brand.images["hero_alt"] in page
    assert f'<meta name="theme-color" content="{brand.primary}">' in page
    for image in ("logo", "mark", "favicon", "hero"):
        assert web.client.get(f"/brand/{brand.images[image]}").status_code == 200

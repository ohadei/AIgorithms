"""Build the site and check that its pages fit together."""
import re
from html import unescape
from urllib.parse import urldefrag

import pytest

import build


@pytest.fixture(scope="module", params=[False, True], ids=["site", "preview"])
def site(request, tmp_path_factory):
    out = tmp_path_factory.mktemp("built") / "site"
    build.main(out, request.param)
    return out


def pages(site):
    return {p: (site / p / "index.html").read_text("utf-8") for p in ("", *build.PAGES)}


def test_every_link_leads_somewhere(site):
    for page, html in pages(site).items():
        links = [unescape(x) for x in re.findall(r'(?:href|src)="([^"]+)"', html)]
        inside = [x for x in links if not re.match(r"https?:|data:", x)]
        assert len(inside) > 5
        for link in inside:
            path, anchor = urldefrag(link)
            target = (site / page / path).resolve()
            target = target / "index.html" if target.is_dir() else target
            assert target.is_file(), (page, link)
            if anchor:
                assert f'data-topic="{anchor}"' in target.read_text("utf-8"), (page, link)


def test_each_page_introduces_itself(site):
    seen = set()
    for page, html in pages(site).items():
        assert "{{" not in html
        title = re.search("<title>(.*?)</title>", html)[1]
        about = re.search('<meta name="description" content="(.*?)"', html)[1]
        address = build.SITE_URL + (page + "/" if page else "")
        assert f'<link rel="canonical" href="{address}">' in html
        assert f"<loc>{address}</loc>" in (site / "sitemap.xml").read_text()
        picture = re.search('og:image" content="(.*?)"', html)[1]
        assert (site / picture.removeprefix(build.SITE_URL)).is_file()
        assert html.count("<h1>") == 1 and not seen & {title, about}
        seen |= {title, about}

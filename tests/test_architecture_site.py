"""The web page must lead to the same places as the model."""

import re
from pathlib import Path

from scripts.architecture_site import IMAGE, for_the_web, views, with_menu

REPO = Path(__file__).parent.parent
MODEL = (REPO / "docs" / "workspace.dsl").read_text(encoding="utf-8")
DECISIONS = [path.name for path in (REPO / "docs" / "decisions").glob("[0-9]*.md")]


def test_decisions_lead_to_github():
    model = for_the_web(MODEL, DECISIONS)
    assert "{workspace}" not in model
    links = re.findall(r'url "\$\{CODE\}/(docs/decisions/[^"]+)"', model)
    assert len(links) == MODEL.count('url "{workspace}/decisions#')
    assert all((REPO / link).exists() for link in links)


def test_the_page_starts_without_an_introduction():
    assert for_the_web(MODEL, DECISIONS).count('"structurizr.introduction" "false"') == 1


def test_the_menu_shows_every_diagram_in_order():
    titles = [title for _, title in views(MODEL)]
    assert len(titles) == len(re.findall(r"^\s+title ", MODEL, re.MULTILINE))
    assert [title[0] for title in titles] == [str(number) for number in range(1, len(titles) + 1)]
    page = with_menu('<html><head></head><body class="x"><p></p></body></html>', MODEL)
    assert '<body class="x">\n<nav id="views"' in page
    assert '<a href="#Context">1 Context</a>' in page


def test_the_guide_uses_the_same_version():
    assert IMAGE in (REPO / "docs" / "architecture.md").read_text(encoding="utf-8")

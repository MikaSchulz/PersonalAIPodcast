"""The architecture document must not point to nowhere or forget a part of the program."""

import re
from pathlib import Path

import pytest

REPO = Path(__file__).parent.parent
DOCUMENT = REPO / "docs" / "architecture.md"
ON_GITHUB = "https://github.com/MikaSchulz/PersonalAIPodcast/blob/main/"
TEXT = DOCUMENT.read_text(encoding="utf-8")
CLICKS = re.findall(r'^ +click (\w+) href "([^"]+)"', TEXT, re.MULTILINE)
LINKS = re.findall(r"\]\(([^)\s]+)\)", TEXT)


def anchors(path: Path) -> set[str]:
    headings = re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8"), re.MULTILINE)
    return {re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-") for heading in headings}


def in_repo(link: str) -> tuple[Path, str] | None:
    """The file and heading a link leads to, or None if it leaves the repo."""
    if link.startswith(ON_GITHUB):
        path, _, heading = link.removeprefix(ON_GITHUB).partition("#")
        return REPO / path, heading
    if link.startswith("https://"):
        return None
    path, _, heading = link.partition("#")
    return (DOCUMENT.parent / path).resolve() if path else DOCUMENT, heading


@pytest.mark.parametrize("link", sorted({url for _, url in CLICKS} | set(LINKS)))
def test_every_link_leads_somewhere(link):
    target = in_repo(link)
    if target:
        path, heading = target
        assert path.exists()
        assert not heading or heading in anchors(path)


def test_every_element_can_be_clicked():
    diagrams = re.findall(r"```mermaid\n(.+?)```", TEXT, re.DOTALL)
    assert len(diagrams) == 7
    for diagram in diagrams:
        elements = set(re.findall(r'(\w+)[\[{]"<?', diagram)) - set(re.findall(r"subgraph (\w+)", diagram))
        assert elements == set(re.findall(r"^ +click (\w+) ", diagram, re.MULTILINE))
        styled = re.findall(r"^ +class (\S+) \w+$", diagram, re.MULTILINE)
        assert elements == {name for names in styled for name in names.split(",")}


def test_the_marking_does_not_rely_on_colour():
    marks = ("planned", "old", "outside")
    for diagram in re.findall(r"```mermaid\n(.+?)```", TEXT, re.DOTALL):
        labels = dict(re.findall(r'(\w+)[\[{]"(.+?)"', diagram))
        for names, look in re.findall(r"^ +class (\S+) (\w+)$", diagram, re.MULTILINE):
            for name in names.split(","):
                words = {mark for mark in marks if re.search(rf"\b{mark}\b", labels[name])}
                assert look in words if look in marks else not words, name


def test_mac_and_cloud_have_the_same_shape():
    """Only then can they be compared at a glance."""
    section = TEXT.split("## Mac and cloud")[1].split("\n## ")[0]
    mac, cloud = (
        re.findall(r"^ +(\w+) -\.?->?\S* .*?(\w+)$", diagram, re.MULTILINE)
        for diagram in re.findall(r"```mermaid\n(.+?)```", section, re.DOTALL)
    )
    assert len(mac) == 5
    assert mac == cloud


def test_every_module_is_linked():
    linked = {target[0].resolve() for link in LINKS if (target := in_repo(link))}
    modules = {path for path in (REPO / "podcast").glob("*.py") if path.name != "__init__.py"}
    assert modules | set((REPO / "podcast" / "prompts").glob("*.md")) <= linked

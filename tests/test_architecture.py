"""The architecture must match the code and must not point to nowhere."""

import ast
import re
from pathlib import Path

import pytest

REPO = Path(__file__).parent.parent
DOCS = REPO / "docs"
MODEL = (DOCS / "workspace.dsl").read_text(encoding="utf-8")
PAGE = (DOCS / "architecture.md").read_text(encoding="utf-8")
DECISIONS = sorted((DOCS / "decisions").glob("[0-9]*.md"))
MODULES = {path.stem: path for path in (REPO / "podcast").glob("*.py") if path.name != "__init__.py"}
URLS = re.findall(r'"(\$\{CODE\}/[^"]+|\{workspace\}/[^"]+)"', MODEL)
LINKS = re.findall(r"\]\(([^)\s]+)\)", PAGE)
COMPONENTS = re.findall(r'(\w+) = component "([^"]+)"[^\n]* \{\n\s+url "\$\{CODE\}/podcast/(\w+)\.py"', MODEL)


def header(path: Path) -> dict[str, str]:
    block = re.match(r"---\n(.+?)\n---\n\n# ", path.read_text(encoding="utf-8"), re.DOTALL)
    assert block, path.name
    return dict(line.split(": ", 1) for line in block[1].splitlines())


def anchors(path: Path) -> set[str]:
    headings = re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8"), re.MULTILINE)
    return {re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-") for heading in headings}


def imports(module: str) -> set[str]:
    """The other modules of the program that this one uses."""
    found = set()
    for node in ast.walk(ast.parse(MODULES[module].read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom):
            package = "podcast" if node.level else ""
            name = ".".join(filter(None, (package, node.module)))
            found |= {name, *(f"{name}.{alias.name}" for alias in node.names)}
        elif isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
    return {name for name in MODULES if f"podcast.{name}" in found}


@pytest.mark.parametrize("url", sorted(set(URLS)))
def test_every_link_in_the_model_leads_somewhere(url):
    if url.startswith("${CODE}/"):
        assert (REPO / url.removeprefix("${CODE}/")).exists()
    else:
        number = int(url.removeprefix("{workspace}/decisions#"))
        assert any(path.name.startswith(f"{number:04}-") for path in DECISIONS)


@pytest.mark.parametrize("link", sorted({link for link in LINKS if not link.startswith("https://")}))
def test_every_link_on_the_page_leads_somewhere(link):
    path, _, heading = link.partition("#")
    target = (DOCS / path).resolve() if path else DOCS / "architecture.md"
    assert target.exists()
    assert not heading or heading in anchors(target)


def test_every_element_has_a_link():
    kinds = "person|softwareSystem|container|component"
    elements = re.findall(rf"^\s+\w+ = (?:{kinds}) .+$", MODEL, re.MULTILINE)
    with_link = re.findall(rf"^\s+\w+ = (?:{kinds}) .+\{{\n\s+url ", MODEL, re.MULTILINE)
    # The podcast itself leads to its parts
    assert len(elements) - 1 == len(with_link)


def test_every_module_is_in_the_model():
    assert set(MODULES) == set(re.findall(r'url "\$\{CODE\}/podcast/(\w+)\.py"', MODEL))


def test_every_part_of_the_program_is_in_a_diagram():
    views = MODEL.split("    views {")[1]
    included = " ".join(re.findall(r"^\s+include (.+)$", views, re.MULTILINE)).split()
    parts = re.findall(r"(\w+) = component ", MODEL)
    assert {f"podcast.program.{part}" for part in parts} <= set(included)


def test_connections_match_the_imports():
    module = {name: file for name, _, file in COMPONENTS}
    # Planned connections are not in the code yet
    arrow = r"^ {8}podcast\.program\.(\w+) -> podcast\.program\.(\w+)(?!.*\"Planned\"$)"
    drawn = {
        (module[user], module[used])
        for user, used in re.findall(arrow, MODEL, re.MULTILINE)
        if user in module and used in module
    }
    assert drawn == {(user, used) for user in module.values() for used in imports(user)}


def test_only_the_start_of_an_episode_knows_who_answers():
    ways = {"claude_api", "claude_code"}
    # The check of the setup only tests the sign-in
    assert {name for name in MODULES if imports(name) & ways} == {"episode", "setup_check"}
    assert imports("ai") == set()


def test_mac_and_cloud_run_the_same_parts():
    places = re.findall(r"= deploymentEnvironment .+?\n        \}", MODEL, re.DOTALL)
    mac, cloud = (re.findall(r"Instance (\S+)", place) for place in places)
    mac.remove("claudePlan")  # only for tests, and refused in the cloud
    assert len(mac) == 4
    assert mac == cloud


def test_what_is_planned_or_outside_says_so():
    """The marking must not rely on colour."""
    kinds = "person|softwareSystem|container|component|deploymentNode"
    elements = re.findall(rf"^\s+(?:\w+ = )?(?:{kinds}) .+$", MODEL.split("    views {")[0], re.MULTILINE)
    for element in elements:
        _, *texts = re.findall(r'"([^"]*)"', element)
        marks = {"Planned", "Outside"}
        tags = marks & set(texts[-1].split(",") if texts else ())
        words = set(re.findall(r"\b(Planned|Outside)\b", " ".join(texts[:-1] if tags else texts)))
        assert tags == words, element


def test_decisions_can_be_read_by_structurizr():
    overview = (DOCS / "decisions" / "README.md").read_text(encoding="utf-8")
    for path in DECISIONS:
        fields = header(path)
        assert re.fullmatch(r"\d{4}-\d\d-\d\d", fields["date"]), path.name
        row = re.search(rf"\]\({re.escape(path.name)}\) \| .+ \| (\w+)", overview)
        assert row, path.name
        assert fields["status"].split(",")[0] == row[1], path.name

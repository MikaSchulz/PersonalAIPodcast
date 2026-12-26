"""Everything that is installed has one exact version, so an update never arrives unnoticed."""

import re
from pathlib import Path

import pytest
from packaging.requirements import Requirement

ROOT = Path(__file__).parent.parent
FILES = ("requirements", "requirements-dev", "requirements-transcribe")


def wanted(file_name: str) -> list[Requirement]:
    """The packages someone asked for, with the range of versions that is fine."""
    lines = (ROOT / file_name).read_text(encoding="utf-8").splitlines()
    return [Requirement(line) for line in lines if line.strip() and not line.startswith("#")]


def locked(file_name: str) -> dict[str, str]:
    """Every package in a finished list with its version. Fails if one has no exact version or no checksum."""
    text = (ROOT / file_name).read_text(encoding="utf-8")
    versions = {}
    for entry in re.split(r"\n(?=[A-Za-z0-9])", re.sub(r"^\s*#.*\n", "", text, flags=re.M)):
        match = re.match(r"([\w.-]+)==([\w.]+)", entry)
        assert match and "--hash=sha256:" in entry, f"not pinned: {entry.splitlines()[0]}"
        versions[match.group(1)] = match.group(2)
    return versions


@pytest.mark.parametrize("name", FILES)
def test_every_wanted_package_has_an_exact_version_in_its_range(name):
    versions = locked(f"{name}.txt")
    for package in wanted(f"{name}.in"):
        version = versions.get(package.name.lower())
        assert version and package.specifier.contains(version), f"{package}: update {name}.txt, see {name}.in"


def test_all_lists_agree_on_shared_packages():
    versions = {}
    for name in FILES:
        for package, version in locked(f"{name}.txt").items():
            assert versions.setdefault(package, version) == version, f"{package} in {name}.txt"


def test_actions_are_pinned_to_a_commit():
    for workflow in (ROOT / ".github" / "workflows").glob("*.yml"):
        for used in re.findall(r"uses: (.+)", workflow.read_text(encoding="utf-8")):
            assert re.fullmatch(r"[\w/-]+@[0-9a-f]{40} # v[\d.]+", used), f"{workflow.name}: {used}"

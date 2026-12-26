import pytest

from podcast import setup_check
from podcast.ai import AIError

CONFIG = {
    "episode": {"profile_path": "private/profile.yaml", "min_minutes": 3, "max_minutes": 30, "models": {"plan": "m"}}
}


@pytest.fixture(autouse=True)
def sign_in(monkeypatch):
    monkeypatch.setattr(setup_check, "signed_in", lambda model: None)


def test_what_is_only_missing_is_no_error_and_nothing_is_left_behind(tmp_path, capsys):
    assert setup_check.run(CONFIG) == 0
    lines = capsys.readouterr().out.splitlines()
    assert ["ok" in line for line in lines] == [True, False, False, True]
    assert sum("not set up yet" in line for line in lines) == 2
    assert not [path for path in tmp_path.rglob("*") if path.is_file()]


def test_everything_is_tested_even_if_one_part_is_broken(tmp_path, monkeypatch, capsys):
    def refuse(model):
        raise AIError("no sign-in")

    monkeypatch.setattr(setup_check, "signed_in", refuse)
    (tmp_path / "private/stilwissen").mkdir(parents=True)
    (tmp_path / "private/profile.yaml").write_text("abuot: x", encoding="utf-8")
    assert setup_check.run(CONFIG) == 1
    output = capsys.readouterr().out
    assert output.count("BROKEN") == 3 and "did you mean 'about'" in output and "no sign-in" in output

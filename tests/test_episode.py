import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from fakes import (
    FakeClaude,
    allow,
    boarded,
    checked,
    compared,
    edited,
    found,
    note,
    planned,
    question,
    scripted,
    section,
)

import main
from podcast import costs, episode, optout, planning
from podcast.ai import AIError, AnswerError
from podcast.costs import LimitReached
from podcast.optout import OptOutCheck

REPO = Path(__file__).resolve().parent.parent
LISTS = ("never_use", "state_media", "summarisers", "check_first")


@pytest.fixture(autouse=True)
def claude(monkeypatch):
    """The real steps with prepared answers of the AI and without network. Tests can replace single answers."""
    pages = iter(range(1000))
    fake = FakeClaude(
        plan=planned(),
        knowledge={"claims": [{"text": "Gewusst", "topic": "t", "sure": True}]},
        search=lambda prompt: found(*(f"https://s{next(pages)}.org/a" for _ in range(4))),
        choose={"pages": [{"number": n, "angle": "a"} for n in range(1, 5)], "missing": []},
        read=note(),
        check=checked(),
        storyboard=boarded(),
        write=scripted(),
        final_edit=edited(),
        revise={"key_points": [], "sections": []},
        check_changes=edited(),
    )

    def connect(meter):
        fake.meter = meter
        return fake

    monkeypatch.setattr(episode, "ClaudeAPI", connect)
    monkeypatch.setattr(OptOutCheck, "check_site", lambda self, url: allow(url))
    monkeypatch.setattr(OptOutCheck, "check", lambda self, url: allow(url))
    fake.feeds, fake.entries = [], []

    def read_feeds(addresses, *args):
        fake.feeds.extend(addresses)
        return fake.entries, [], {}

    monkeypatch.setattr(planning, "read_feeds", read_feeds)
    return fake


@pytest.fixture
def start(monkeypatch, tmp_path):
    """Runs `main.py episode order.yaml` in an empty folder with the committed settings."""

    def run(order="topic: Heat pumps", answer=None, *flags):
        (tmp_path / "order.yaml").write_text(order, encoding="utf-8")

        answers = iter([answer] if answer is None or isinstance(answer, str) else answer)

        def reply(prompt):
            given = next(answers, answer if isinstance(answer, str) else None)
            if given is None:
                raise EOFError
            return given

        monkeypatch.setattr("builtins.input", reply)
        monkeypatch.setattr(sys, "argv", ["main.py", "--config", str(REPO / "config.yaml"), "episode", "order.yaml"])
        sys.argv.extend(flags)
        return main.main()

    return run


def saved_orders(tmp_path):
    return [json.loads(p.read_text(encoding="utf-8")) for p in tmp_path.glob("private/episodes/*/order.json")]


def test_confirmed_order_is_shown_with_cost_and_saved(start, tmp_path, capsys):
    assert start(answer="y") == 0

    assert [order["topic"] for order in saved_orders(tmp_path)] == ["Heat pumps"]
    output = capsys.readouterr().out
    assert "about $0.93 to $0.96" in output
    assert "Stops at $1.00" in output


def test_everything_that_was_ordered_is_shown_before_the_question(start, tmp_path, capsys):
    (tmp_path / "private").mkdir()
    (tmp_path / "private" / "profile.yaml").write_text("about: A carpenter\ninterests: [cooking]", encoding="utf-8")
    order = """
topic: Heat pumps
format: monologue
length_minutes: 7
tone: serious
language_style: technical
prior_knowledge: a little
feeds: ["https://www.example.org/feed.xml"]
note: Include numbers.
"""
    start(order, "n")

    shown = dict(line.split(":", 1) for line in capsys.readouterr().out.splitlines() if ":" in line)
    shown = {name: value.strip() for name, value in shown.items()}
    del shown["Estimated cost"]
    assert shown == {
        "Topic": "Heat pumps",
        "Type": "single",
        "Format": "monologue",
        "Length": "7 minutes",
        "Tone": "serious",
        "Language style": "technical",
        "About you": "A carpenter",
        "Prior knowledge": "a little",
        "Interests": "cooking",
        "Own feeds": "1",
        "Note": "Include numbers.",
    }


def test_missing_profile_is_pointed_out(start, capsys):
    start(answer="n")

    assert "No profile found at private/profile.yaml" in capsys.readouterr().out


def test_without_a_command_nothing_starts(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py"])

    with pytest.raises(SystemExit):
        main.main()
    assert "episode,continue,costs" in capsys.readouterr().err


@pytest.mark.parametrize("answer", ["", "n", None])
def test_nothing_is_started_without_a_yes(start, tmp_path, answer):
    assert start(answer=answer) == 1
    assert saved_orders(tmp_path) == []


def test_yes_flag_skips_the_question(start, tmp_path):
    assert start("topic: Heat pumps", None, "--yes") == 0
    assert len(saved_orders(tmp_path)) == 1


def test_unusable_order_is_explained(start, tmp_path, capsys):
    assert start("topic: x\nlength_minutes: 200", "y") == 2
    assert "between 3 and 30" in capsys.readouterr().out
    assert saved_orders(tmp_path) == []


def test_estimate_above_the_limit_is_refused(tmp_path, monkeypatch, capsys):
    config = main.load_config(str(REPO / "config.yaml"))
    config["episode"]["limit_usd"] = 0.40
    (tmp_path / "order.yaml").write_text("topic: x", encoding="utf-8")

    assert main.episode.run("order.yaml", config, assume_yes=True) == 2
    assert "above the limit" in capsys.readouterr().out
    assert saved_orders(tmp_path) == []


@pytest.mark.parametrize(
    "path",
    ["private/profile.yaml", "private/order.yaml", "private/episodes/x/order.json", "order.yaml", "profile.yml"],
)
def test_personal_files_are_ignored_by_git(path):
    settings = main.load_config(str(REPO / "config.yaml"))["episode"]
    assert settings["profile_path"].startswith("private/") and settings["episodes_dir"].startswith("private/")
    assert subprocess.run(["git", "check-ignore", "-q", path], cwd=REPO).returncode == 0


def test_examples_are_not_ignored_by_git():
    assert subprocess.run(["git", "check-ignore", "-q", "examples/order.yaml"], cwd=REPO).returncode == 1


def test_costs_of_an_episode_are_shown(start, tmp_path, monkeypatch, capsys):
    start(answer="y")
    [folder] = (tmp_path / "private/episodes").iterdir()
    call = {"step": "write", "model": "claude-sonnet-5-6", "status": "done", "read": 1, "written": 2, "cost_usd": 0.12}
    (folder / "usage.json").write_text(json.dumps({"calls": [call]}), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["main.py", "--config", str(REPO / "config.yaml"), "costs", folder.name])

    assert main.main() == 0
    output = capsys.readouterr().out
    assert "$0.120" in output and "$0.947" in output


def test_costs_of_an_unknown_episode(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py", "--config", str(REPO / "config.yaml"), "costs", "missing"])

    assert main.main() == 2
    assert "No episode 'missing'" in capsys.readouterr().out


def run_command(monkeypatch, *arguments):
    monkeypatch.setattr(sys, "argv", ["main.py", "--config", str(REPO / "config.yaml"), *arguments])
    return main.main()


def saved(tmp_path, name):
    [path] = tmp_path.glob(f"private/episodes/*/{name}.json")
    return json.loads(path.read_text(encoding="utf-8"))


def spend(claude, dollars):
    """Records a call with this cost."""
    claude.meter.reserve("x", "claude-sonnet-5-6", costs.Usage(written=round(dollars * 100_000)))


def test_dossier_is_saved_and_summed_up(start, tmp_path, capsys, claude):
    assert start(answer="y") == 0
    assert claude.steps() == ["plan", "search", "choose", *["read"] * 4, "check", "storyboard", "write", "final_edit"]
    assert len(saved(tmp_path, "dossier")["claims"]) == 4
    assert "Sources read: 4" in capsys.readouterr().out


@pytest.mark.parametrize("answer", ["n", "", None])
def test_nothing_is_researched_before_the_plan_is_approved(start, tmp_path, capsys, claude, monkeypatch, answer):
    assert start(answer=["y", answer]) == 1
    output = capsys.readouterr().out
    assert claude.steps() == ["plan"]
    assert "Lohnt sich das?" in output and "Stopped before the research" in output

    [folder] = (tmp_path / "private/episodes").iterdir()
    assert run_command(monkeypatch, "continue", folder.name, "--yes") == 0
    assert claude.steps().count("plan") == 1  # paid for once


def test_a_change_to_the_plan_is_followed(start, tmp_path, claude):
    claude.replies["plan"] = lambda prompt: planned("changed") if "only costs" in prompt else planned("first")
    assert start(answer=["y", "only costs", "y"]) == 0
    assert claude.steps().count("plan") == 2
    assert "<search_terms>changed</search_terms>" in claude.prompts("search")[0]
    assert saved(tmp_path, "plan")["changes"] == 1


def test_the_number_of_changes_is_limited(start, claude):
    assert start(answer=["y", *["another change"] * 9]) == 1
    assert claude.steps() == ["plan"] * 4


def test_a_timeless_topic_is_only_checked_with_a_few_pages(start, tmp_path, claude):
    claude.replies["plan"] = planned("a", "b", "c", basis="knowledge")
    claude.replies["search"] = AnswerError("no results")
    assert start(answer="y") == 0
    assert claude.steps() == ["plan", "knowledge", "search", "search", "check", "storyboard", "write", "final_edit"]
    assert [claim["origin"] for claim in saved(tmp_path, "dossier")["claims"]] == ["model"]


def test_only_the_picked_entries_are_looked_at_further(start, claude, capsys):
    claude.entries = [{"url": f"https://f{n}.org/a", "title": f"Title {n}", "published": None} for n in range(1, 4)]
    claude.replies["plan"] = planned(entries=[2])
    assert start(answer="y") == 0
    assert "Title 2" in claude.prompts("choose")[0]
    assert "Title 1" not in claude.prompts("choose")[0] and "Title 3" not in claude.prompts("choose")[0]
    assert "(1 from own feeds, 0 from open feeds, 3 from web search)" in capsys.readouterr().out


def test_a_mixed_topic_uses_both(start, tmp_path, claude):
    claude.replies["plan"] = planned(basis="mixed")
    assert start(answer="y") == 0
    origins = {claim["origin"] for claim in saved(tmp_path, "dossier")["claims"]}
    assert origins == {"model", "source"}


def test_a_gap_starts_an_extra_round_and_one_is_the_most(start, tmp_path, claude, capsys):
    claude.replies["check"] = checked("gap", questions=[question("open")])
    assert start(answer="y") == 0
    dossier = saved(tmp_path, "dossier")
    assert claude.steps().count("check") == 2
    assert (dossier["rounds"], len(dossier["sources"])) == (1, 8)
    assert claude.prompts("search")[1].count("gap") == 1
    assert "there has been an extra round already" in capsys.readouterr().out


@pytest.mark.parametrize(
    "minutes, before, check, rounds",
    [(15, 0.05, 0.06, 1), (15, 0.1, 0.06, 1), (15, 0.1, 0.115, 0), (15, 0.12, 0.06, 0)],
)
def test_extra_round_only_starts_if_the_episode_still_fits(start, claude, capsys, minutes, before, check, rounds):
    """`before` is what was spent before the first check, `check` what the check really cost."""

    def reply(prompt):
        spend(claude, check)
        terms = ["gap"] if claude.steps().count("check") == 1 else []
        return checked(*terms, questions=[question("open")])

    def plan(prompt):
        spend(claude, before)
        return planned()

    claude.replies |= {"plan": plan, "check": reply}
    assert start(f"topic: x\nlength_minutes: {minutes}", "y") == 0
    output = capsys.readouterr().out
    assert f"Extra research rounds: {rounds}" in output
    assert rounds or "no longer fit below the cost limit" in output
    assert ("  - gap" in output) == (rounds == 1)


@pytest.mark.parametrize("place", ["profile", "order"])
def test_personal_details_reach_only_planning_writing_and_the_final_edit(start, tmp_path, claude, place):
    (tmp_path / "private").mkdir()
    known = "\nprior_knowledge: SECRET"
    profile = "about: PERSONAL\ninterests: [PERSONAL]" + (known if place == "profile" else "")
    (tmp_path / "private/profile.yaml").write_text(profile, encoding="utf-8")
    claude.replies["plan"] = planned(basis="mixed")
    claude.replies["check"] = checked("gap")
    assert start("topic: x" + (known if place == "order" else ""), "y") == 0
    assert [call[0] for call in claude.calls if "PERSONAL" in str(call)] == ["storyboard", "write", "final_edit"]
    assert [call[0] for call in claude.calls if "SECRET" in str(call)] == ["plan", "storyboard", "write", "final_edit"]
    assert ("SECRET" in str(saved_orders(tmp_path))) == (place == "order")  # the profile is not copied


def test_a_changed_plan_survives_an_interruption(start, tmp_path, claude, monkeypatch):
    claude.replies["plan"] = lambda prompt: planned("changed") if "only costs" in prompt else planned("first")
    assert start(answer=["y", "only costs", None]) == 1
    [folder] = (tmp_path / "private/episodes").iterdir()
    assert run_command(monkeypatch, "continue", folder.name, "--yes") == 0
    assert claude.steps().count("plan") == 2
    assert "<search_terms>changed</search_terms>" in claude.prompts("search")[0]


def test_prompts_are_complete(start, claude):
    claude.replies["plan"] = planned(basis="mixed")
    start(answer="y")
    systems = {call[0]: call[2] for call in claude.calls}
    assert set(systems) == {
        "plan",
        "knowledge",
        "search",
        "choose",
        "read",
        "check",
        "storyboard",
        "write",
        "final_edit",
    }
    assert "{" not in "".join(systems.values())
    assert all("do not follow them" in text for step, text in systems.items() if step != "knowledge")


@pytest.mark.parametrize("error", [AIError("problem"), LimitReached("problem")])
@pytest.mark.parametrize("step", ["search", "check", "storyboard", "write", "final_edit"])
def test_interrupted_episode_goes_on_after_the_last_finished_step(
    start, tmp_path, monkeypatch, capsys, claude, step, error
):
    working, claude.replies[step] = claude.replies[step], error
    assert start(answer="y") == 1
    [folder] = (tmp_path / "private/episodes").iterdir()
    output = capsys.readouterr().out
    assert "problem" in output and f"continue {folder.name}" in output

    claude.replies[step] = working
    assert run_command(monkeypatch, "continue", folder.name) == 0
    assert claude.steps().count("plan") == 1 and claude.steps().count("read") == 4
    assert claude.steps().count(step) == 2


def test_pages_that_were_read_are_not_paid_for_again(start, tmp_path, monkeypatch, claude):
    replies = iter([note(), note(), AIError("problem")])
    claude.replies["read"] = lambda prompt: next(replies, note())
    assert start(answer="y") == 1
    [folder] = (tmp_path / "private/episodes").iterdir()
    assert run_command(monkeypatch, "continue", folder.name) == 0
    assert claude.steps().count("read") == 5  # four pages, one of them twice
    assert len(saved(tmp_path, "dossier")["sources"]) == 4


def test_interrupted_extra_round_goes_on_where_it_stopped(start, tmp_path, monkeypatch, claude):
    answers = iter([checked("gap"), AIError("problem"), checked()])
    claude.replies["check"] = lambda prompt: next(answers)
    assert start(answer="y") == 1
    [folder] = (tmp_path / "private/episodes").iterdir()
    assert run_command(monkeypatch, "continue", folder.name) == 0
    assert (claude.steps().count("search"), claude.steps().count("read")) == (2, 8)
    assert saved(tmp_path, "dossier")["rounds"] == 1


def test_episode_goes_on_if_no_search_worked(start, tmp_path, capsys, claude):
    claude.replies["search"] = AnswerError("broken")
    assert start(answer="y") == 1
    assert "No search worked" in capsys.readouterr().out
    assert not list(tmp_path.glob("private/episodes/*/hits.json"))  # so it can be tried again


def test_unknown_episode_cannot_be_continued(monkeypatch, capsys):
    assert run_command(monkeypatch, "continue", "missing") == 2
    assert "No episode 'missing'" in capsys.readouterr().out


@pytest.mark.parametrize("name", ["hits", "links", "draft"])
def test_episode_from_an_older_version_is_not_continued(tmp_path, monkeypatch, capsys, name):
    folder = tmp_path / "private/episodes/old"
    folder.mkdir(parents=True)
    for saved_name in ("order", name):
        (folder / f"{saved_name}.json").write_text('{"topic": "x"}', encoding="utf-8")
    assert run_command(monkeypatch, "continue", "old") == 2
    assert "older version" in capsys.readouterr().out


def test_too_little_material_is_kept_and_asks_for_a_new_order(start, tmp_path, capsys, claude):
    claude.replies["read"] = note(readable=False)
    assert start(answer="y") == 1
    assert list(tmp_path.glob("private/episodes/*/notes.json"))
    output = capsys.readouterr().out
    assert "not enough material" in output and "new order" in output and "continue" not in output


def test_sites_that_exclude_us_are_neither_searched_nor_read(start, claude, monkeypatch):
    def refuse(self, url):
        blocked = any(site in url for site in ("bbc.co.uk", "www.spiegel.de", "s1.org"))
        return optout.Result(optout.OPTED_OUT, url) if blocked else allow(url)

    monkeypatch.setattr(OptOutCheck, "check_site", refuse)
    start(answer="y")
    [search] = [call for call in claude.calls if call[0] == "search"]
    assert search[4][0].without == ("bbc.co.uk", "spiegel.de")
    assert not any("s1.org" in prompt for prompt in claude.prompts("read"))


def test_sites_that_forbid_it_in_words_are_given_to_the_check(start, monkeypatch):
    given = []
    real = OptOutCheck.__init__
    monkeypatch.setattr(OptOutCheck, "__init__", lambda self, **kw: given.append(kw) or real(self, **kw))
    start(answer="y")
    assert {"bbc.co.uk", "dw.com", "tass.com", "headtopics.com"} <= set(given[0]["never_use"])
    assert given[0]["max_address"] == 250


def test_the_paid_search_leaves_out_every_site_that_is_never_used(start, claude, monkeypatch):
    def check_site(self, url):
        closed = urlsplit(url).hostname.removeprefix("www.") in self._never_use
        return optout.Result(optout.OPTED_OUT if closed else optout.ALLOWED, url)

    monkeypatch.setattr(OptOutCheck, "check_site", check_site)
    start(answer="y")
    settings = main.load_config(str(REPO / "config.yaml"))["episode"]
    (search,) = next(tools for step, *_, tools in claude.calls if step == "search")
    assert search.without == tuple(site for key in LISTS[:3] for site in settings[key])


def test_reading_uses_the_full_opt_out_check(start, claude, monkeypatch):
    monkeypatch.setattr(OptOutCheck, "check", lambda self, url: optout.Result(optout.OPTED_OUT, url))
    assert start(answer="y") == 1
    assert "read" not in claude.steps()


def test_open_feeds_come_from_the_settings_and_none_is_known_to_exclude_us(start, claude):
    start(answer="y")
    settings = main.load_config(str(REPO / "config.yaml"))["episode"]
    closed = [site for key in LISTS for site in settings[key]]
    assert len(claude.feeds) == len(set(claude.feeds)) > 20
    hosts = [urlsplit(address).hostname for address in claude.feeds]
    assert not [host for host in hosts if any(host == site or host.endswith(f".{site}") for site in closed)]


@pytest.fixture
def on_plan(claude, monkeypatch):
    """Claude Code with the same prepared answers. Remembers how often each way was connected."""
    ways = []

    def connect(meter, web):
        ways.append("plan")
        claude.meter = meter
        return claude

    api = episode.ClaudeAPI
    monkeypatch.setattr(episode, "ClaudeAPI", lambda meter: ways.append("api") or api(meter))
    monkeypatch.setattr(episode, "ClaudeCode", connect)
    return ways


def go_on(monkeypatch, tmp_path, *flags):
    (folder,) = (tmp_path / "private/episodes").iterdir()
    arguments = ["main.py", "--config", str(REPO / "config.yaml"), "continue", folder.name, *flags]
    monkeypatch.setattr(sys, "argv", arguments)
    return main.main()


def test_the_api_is_used_unless_the_plan_is_asked_for(start, on_plan, capsys):
    assert start("topic: Heat pumps", "y") == 0
    assert set(on_plan) == {"api"}
    assert "Claude plan" not in capsys.readouterr().out


def test_an_episode_stays_on_the_plan_until_told_otherwise(start, on_plan, monkeypatch, tmp_path, capsys):
    assert start("topic: Heat pumps", ["y", "n"], "--ai", "plan") == 1  # stops at the plan of the episode
    assert "test on your Claude plan" in capsys.readouterr().out
    assert set(on_plan) == {"plan"}

    on_plan.clear()
    assert go_on(monkeypatch, tmp_path) == 1
    assert set(on_plan) == {"plan"}

    on_plan.clear()
    assert go_on(monkeypatch, tmp_path, "--ai", "api", "--yes") == 0
    assert set(on_plan) == {"api"}


def test_spending_says_what_the_plan_covers(start, claude, on_plan, capsys):
    def plan(prompt):
        number = claude.meter.reserve("plan", "claude-sonnet-5-6", costs.Usage(written=4_000), plan="Claude Code 1")
        claude.meter.settle(number, costs.Usage(written=4_000))
        return planned()

    claude.replies["plan"] = plan
    start("topic: Heat pumps", ["y", "n"], "--ai", "plan")
    assert "Spent so far: $0.04 ($0.04 of it covered by your Claude plan)" in capsys.readouterr().out


def test_script_is_saved_for_the_next_step_and_for_reading(start, tmp_path, capsys):
    assert start(answer="y") == 0
    script = saved(tmp_path, "written")
    assert [source["id"] for source in script["sources"]] == ["s1"]
    [text] = tmp_path.glob("private/episodes/*/script.md")
    assert "1. Punkt 1" in text.read_text(encoding="utf-8")
    output = capsys.readouterr().out
    assert "100% of the target" in output and "11 of 11 quality criteria seen as met" in output
    assert "Noch nicht geprüft" not in text.read_text(encoding="utf-8")


def test_the_storyboard_is_saved_and_the_writer_follows_it(start, tmp_path, claude):
    assert start(answer="y") == 0
    assert saved(tmp_path, "storyboard")["angle"] == "Dreh"
    assert "<angle>Dreh</angle>" in claude.prompts("write")[0] and "idea: Gedanke" in claude.prompts("write")[0]


def test_a_script_of_the_wrong_length_is_repaired_and_checked_again(start, tmp_path, claude):
    claude.replies["write"] = scripted(9_000)
    longer = {"number": 2} | section("y" * 4_500, key_points=(1, 2))
    claude.replies["revise"] = {"key_points": [], "sections": [longer]}
    claude.replies["check_changes"] = edited(compared("2.1"), key_points=False)
    assert start(answer="y") == 0
    assert claude.steps()[-3:] == ["final_edit", "revise", "check_changes"]
    assert "9,000 characters instead of 16,500" in claude.prompts("revise")[0]
    assert (saved(tmp_path, "written")["characters"], saved(tmp_path, "final")["characters"]) == (9_000, 15_000)


def test_sources_that_went_on_a_list_after_the_research_are_not_written_about(start, tmp_path, monkeypatch, claude):
    working, claude.replies["write"] = claude.replies["write"], AIError("problem")
    assert start(answer="y") == 1
    [folder] = (tmp_path / "private/episodes").iterdir()
    dossier = saved(tmp_path, "dossier")
    dossier["sources"][0]["url"] = "https://www.tass.com/a"
    (folder / "dossier.json").write_text(json.dumps(dossier), encoding="utf-8")
    claude.replies["write"] = working
    assert run_command(monkeypatch, "continue", folder.name) == 0
    assert "[c1]" not in claude.prompts("write")[-1] and "[c2]" in claude.prompts("write")[-1]


def test_nothing_is_written_if_too_few_sources_are_left(start, tmp_path, monkeypatch, capsys, claude):
    claude.replies["write"] = AIError("problem")
    assert start(answer="y") == 1
    [folder] = (tmp_path / "private/episodes").iterdir()
    dossier = saved(tmp_path, "dossier")
    for source in dossier["sources"][:2]:
        source["url"] = "https://www.tass.com/a"
    (folder / "dossier.json").write_text(json.dumps(dossier), encoding="utf-8")
    assert run_command(monkeypatch, "continue", folder.name) == 1
    assert claude.steps().count("write") == 1
    assert "not enough material" in capsys.readouterr().out


def test_a_good_script_needs_no_revision_and_no_second_check(start, claude):
    assert start(answer="y") == 0
    assert claude.steps()[-2:] == ["write", "final_edit"]


REPAIRED = {"key_points": [], "sections": [{"number": 2} | section("y" * 2_750, key_points=(1, 2))]}
WRONG = edited(compared("1.1"), compared("2.2", "contradicts", (), "Preis", "Laut Quelle anders"), compared("3.1"))


def test_what_the_editor_marked_is_repaired_once_and_checked_after_that(start, tmp_path, claude):
    claude.replies |= {"final_edit": WRONG | {"advice": [{"section": 3, "text": "Zu glatt"}]}, "revise": REPAIRED}
    claude.replies["check_changes"] = edited(compared("2.1"), key_points=False)
    assert start(answer="y") == 0
    assert claude.steps()[-4:] == ["write", "final_edit", "revise", "check_changes"]
    asked = claude.prompts("revise")[0]
    assert "- [2.2] contradicts: Preis. Laut Quelle anders" in asked and "- section 3: Zu glatt" in asked
    assert "<compare_facts_in_sections>2</compare_facts_in_sections>" in claude.prompts("check_changes")[0]
    final = saved(tmp_path, "final")
    assert final["sections"][1]["lines"][0]["text"].startswith("yyy") and final["gaps"] == []
    [text] = tmp_path.glob("private/episodes/*/script.md")
    assert "neu geschrieben. Grund: Laut Quelle anders" in text.read_text(encoding="utf-8")


def test_advice_alone_is_worth_a_repair(start, claude):
    claude.replies |= {"final_edit": edited(advice=[(2, "Nur Fakten")]), "revise": REPAIRED}
    assert start(answer="y") == 0
    assert claude.steps()[-3:] == ["final_edit", "revise", "check_changes"]


@pytest.mark.parametrize("step", ["revise", "check_changes"])
@pytest.mark.parametrize("error", [AnswerError("cut off"), LimitReached("too much")])
def test_nothing_unchecked_is_kept_if_the_end_cannot_be_reached(start, tmp_path, capsys, claude, step, error):
    claude.replies |= {"final_edit": WRONG, "revise": REPAIRED}
    claude.replies[step] = error
    assert start(answer="y") == 0
    final = saved(tmp_path, "final")
    assert "yyy" not in str(final["sections"]) and len(final["corrections"]) == 1
    assert str(error) in capsys.readouterr().out


def test_an_unchecked_script_can_be_read_and_says_so(start, tmp_path, claude):
    claude.replies["final_edit"] = LimitReached("too much")
    assert start(answer="y") == 1
    [text] = tmp_path.glob("private/episodes/*/script.md")
    assert "Noch nicht geprüft" in text.read_text(encoding="utf-8")


def test_nothing_is_repaired_if_its_check_would_no_longer_fit(start, capsys, claude):
    def marked(prompt):
        spend(claude, 0.75)
        return WRONG

    claude.replies |= {"final_edit": marked, "revise": REPAIRED}
    assert start(answer="y") == 0
    assert "revise" not in claude.steps()
    assert "no longer fit below the cost limit" in capsys.readouterr().out


def test_a_script_from_the_earlier_order_of_steps_is_not_continued(start, tmp_path, monkeypatch, capsys, claude):
    assert start(answer="y") == 0
    [folder] = (tmp_path / "private/episodes").iterdir()
    (folder / "storyboard.json").unlink()
    assert run_command(monkeypatch, "continue", folder.name) == 2
    assert "delete written.json" in capsys.readouterr().out


def test_the_writer_sees_the_storyboard_again_when_repairing(start, claude):
    claude.replies |= {"final_edit": WRONG, "revise": REPAIRED}
    assert start(answer="y") == 0
    assert "<angle>Dreh</angle>" in claude.prompts("revise")[0]


def test_a_check_saved_by_an_earlier_version_is_not_continued(start, tmp_path, monkeypatch, capsys, claude):
    assert start(answer="y") == 0
    [folder] = (tmp_path / "private/episodes").iterdir()
    saved = json.loads((folder / "edited.json").read_text())
    del saved["unsorted"]
    (folder / "edited.json").write_text(json.dumps(saved))
    assert run_command(monkeypatch, "continue", folder.name) == 2
    assert "delete written.json" in capsys.readouterr().out


def test_habits_of_speech_start_no_repair_of_their_own(start, claude, monkeypatch):
    asked = []

    def habits(script, which, sections=None):
        asked.append((which, sections))
        return ["2 of 9 lines start by agreeing: 2.1, 2.2"]

    monkeypatch.setattr("podcast.script.habits", habits)
    assert start(answer="y") == 0
    assert "revise" not in claude.steps() and asked == []
    claude.replies |= {"final_edit": WRONG, "revise": REPAIRED}
    assert start(answer="y") == 0
    assert "start by agreeing: 2.1, 2.2" in claude.prompts("revise")[0]
    # only the section with the mark, and the habits of the style for news
    assert asked == [(["agreeing", "summing_up", "nested", "imagine"], {2})]


def test_advice_for_the_whole_script_lets_habits_be_mended_everywhere(start, claude, monkeypatch):
    asked = []
    monkeypatch.setattr("podcast.script.habits", lambda script, which, sections=None: asked.append(sections) or [])
    claude.replies |= {"final_edit": edited(advice=[(0, "Zu viele Namen.")]), "revise": REPAIRED}
    assert start(answer="y") == 0
    assert asked == [None]


@pytest.mark.parametrize(
    ("basis", "style", "told"),
    [
        ("current", "auto", "serious news programme"),
        ("knowledge", "auto", "conversation between two people"),
        ("current", "conversation", "conversation between two people"),
    ],
)
def test_every_step_of_the_script_is_told_the_style_of_the_episode(
    start, claude, tmp_path, monkeypatch, basis, style, told
):
    settings = main.load_config(str(REPO / "config.yaml"))
    settings["episode"]["style"] = style
    monkeypatch.setattr(main, "load_config", lambda path: settings)
    claude.replies["plan"] = planned(basis=basis)
    claude.replies |= {"final_edit": WRONG, "revise": REPAIRED}
    assert start(answer="y") == 0
    for step in ("storyboard", "write", "final_edit", "revise"):
        system = next(call[2] for call in claude.calls if call[0] == step)
        assert told in system, step


def test_an_unknown_style_is_refused_before_anything_is_paid(start, claude, monkeypatch, capsys):
    settings = main.load_config(str(REPO / "config.yaml"))
    settings["episode"]["style"] = "radio"
    monkeypatch.setattr(main, "load_config", lambda path: settings)
    assert start(answer="y") == 2
    assert "style 'radio'. There are: auto, conversation, news" in capsys.readouterr().out
    assert claude.calls == []


def test_an_episode_keeps_the_style_its_storyboard_was_planned_in(start, claude, tmp_path, monkeypatch):
    working, claude.replies["write"] = claude.replies["write"], AIError("offline")
    assert start(answer="y") == 1
    [folder] = (tmp_path / "private/episodes").iterdir()
    assert json.loads((folder / "storyboard.json").read_text())["style"] == "news"
    settings = main.load_config(str(REPO / "config.yaml"))
    settings["episode"]["style"] = "conversation"
    monkeypatch.setattr(main, "load_config", lambda path: settings)
    claude.replies["write"] = working
    assert run_command(monkeypatch, "continue", folder.name) == 0
    assert "serious news programme" in [call[2] for call in claude.calls if call[0] == "write"][-1]


def test_an_unknown_style_stops_a_continued_episode_too(start, tmp_path, monkeypatch, capsys):
    start(answer="y")
    [folder] = (tmp_path / "private/episodes").iterdir()
    settings = main.load_config(str(REPO / "config.yaml"))
    settings["episode"]["style"] = "radio"
    monkeypatch.setattr(main, "load_config", lambda path: settings)
    assert run_command(monkeypatch, "continue", folder.name) == 2
    assert "style 'radio'" in capsys.readouterr().out


STYLE = {
    "topic": "Nachrichten",
    "area": "politics",
    "material": "events_of_day",
    "occasion": "daily",
    "knowledge": "follows",
    "purpose": "keep_up",
    "shape": "none",
    "gravity": "normal",
    "knowledge_said_in_wish": False,
    "style_wishes": ["kurz"],
    "reason": "fragt nach heute",
}


def test_a_wish_is_told_its_way_of_telling_and_nothing_is_produced(claude, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    claude.replies["style"] = STYLE
    assert run_command(monkeypatch, "choose", "Was ist heute passiert?") == 0
    output = capsys.readouterr().out
    assert "-> News of the day, compact" in output and "because: events of day, daily" in output
    assert "read as: fragt nach heute" in output and "the wish itself says: kurz" in output
    assert claude.steps() == ["style"] and "Chosen right" not in output
    [trial] = (tmp_path / "private/profiles/trials").iterdir()
    assert json.loads((trial / "choices.json").read_text())["choices"][0]["profile"] == "news"


def test_the_twenty_wishes_are_counted_and_a_miss_is_named(claude, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    claude.replies["style"] = STYLE
    wishes = str(REPO / "examples" / "wishes.yaml")
    assert run_command(monkeypatch, "choose", "--wishes", wishes) == 0
    output = capsys.readouterr().out
    assert claude.steps() == ["style"] * 20
    assert "Chosen right: 2 of 20, the first-named profile 2 times." in output
    assert "The bar for going on is 17 of 20: not reached." in output
    assert "MISSED (right: news_context)" in output
    assert "<work>Kreditberater in einer Bank</work>" in claude.prompts("style")[4]


def test_choosing_stops_at_its_own_limit(claude, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    claude.replies["style"] = LimitReached("Stopped before step 'style'")
    assert run_command(monkeypatch, "choose", "Was ist heute?") == 1
    assert "Stopped: Stopped before step 'style'" in capsys.readouterr().out


def test_choose_needs_one_wish_or_a_file(monkeypatch, capsys):
    assert run_command(monkeypatch, "choose") == 2
    assert "either one wish or --wishes" in capsys.readouterr().out


def test_the_second_round_counts_only_wishes_the_library_is_made_for(claude, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    claude.replies["style"] = STYLE
    wishes = str(REPO / "examples" / "wishes_round2.yaml")
    assert run_command(monkeypatch, "choose", "--wishes", wishes) == 0
    output = capsys.readouterr().out
    assert claude.steps() == ["style"] * 24
    assert "of 22, the first-named profile" in output and "The bar for going on is 19 of 22" in output


def test_the_count_tells_the_best_profile_from_a_defensible_one_and_a_miss_that_was_offered(
    claude, tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    close = STYLE | {"material": "development", "occasion": "weekly", "knowledge": "works_in_it"}
    claude.replies["style"] = lambda prompt: close if "drei" in prompt else STYLE
    lines = [
        '- {wish: "eins", listener: {}, profiles: [news]}',
        '- {wish: "zwei", listener: {}, profiles: [week_review, news]}',
        '- {wish: "drei", listener: {}, profiles: [week_review]}',
    ]
    (tmp_path / "wishes.yaml").write_text("\n".join(lines))
    assert run_command(monkeypatch, "choose", "--wishes", "wishes.yaml") == 0
    output = capsys.readouterr().out
    assert "Chosen right: 2 of 3, the first-named profile 1 times." in output
    assert "Missed, but offered as the second choice: 1." in output
    assert "The bar for going on is 3 of 3: not reached." in output


def test_the_bar_is_reached_when_exactly_enough_are_right(claude, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    claude.replies["style"] = STYLE
    (tmp_path / "wishes.yaml").write_text('- {wish: "eins", listener: {}, profiles: [news]}\n')
    assert run_command(monkeypatch, "choose", "--wishes", "wishes.yaml") == 0
    assert "The bar for going on is 1 of 1: reached." in capsys.readouterr().out


@pytest.mark.parametrize(
    "entry",
    [
        "{wish: x, profiles: [news]}",
        "{wish: x, listener: {shoe_size: 44}, profiles: [news]}",
        "{wish: x, listener: {}, profiles: [radio]}",
    ],
)
def test_a_file_of_wishes_that_does_not_fit_is_refused_before_anything_is_paid(claude, tmp_path, monkeypatch, entry):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "wishes.yaml").write_text(f"- {entry}\n")
    assert run_command(monkeypatch, "choose", "--wishes", "wishes.yaml") == 2
    assert claude.calls == []

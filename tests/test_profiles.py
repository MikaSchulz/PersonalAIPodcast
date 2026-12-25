from datetime import date

import pytest

from podcast import profiles, styles

TODAY = date(2026, 12, 25)


@pytest.fixture
def store(tmp_path):
    return profiles.FileProfiles(str(tmp_path / "private" / "profiles"))


def test_a_listener_who_skipped_everything_is_fine(store):
    assert store.listener() == profiles.new_listener()
    store.save_listener({"background": {"areas": ["economy"], "work": "Bank", "study": "", "age_group": "30 to 49"}})
    assert store.listener()["background"]["work"] == "Bank" and store.listener()["learning"] is True


@pytest.mark.parametrize(
    "listener",
    [
        {"background": {"areas": ["astrology"]}},
        {"background": {"age_group": "12"}},
        {"background": {"age_group": "under 18"}},
        {"knowledge": {"economy": {"level": "expert", "source": "set by user"}}},
        {"knowledge": {"economy": {"level": "follows", "source": "guess"}}},
        {"notes": [{"text": "x", "source": "topics heard", "date": "2026-12-25"}]},
        {"about": "x" * 1_001},
        {"topics": {"cycling": {"interest": True, "source": "set by user"}}},
        {"topics": {"sport/cycling/road/alps": {"interest": True, "source": "set by user"}}},
        {"topics": {"sport/cycling": {"interest": True, "knowledge": "expert", "source": "set by user"}}},
        {"topics": {"sport/cycling": {"interest": True}}},
    ],
)
def test_a_listener_with_something_we_do_not_keep_is_refused(store, listener):
    with pytest.raises(profiles.ProfileError):
        store.save_listener(listener)


def test_a_style_profile_keeps_every_version(store):
    first = {"from_library": "news", "values": {"explanation": {"value": 2, "source": "feedback"}}}
    assert store.save_style("morning", first) == 1
    second = first | {"rules": [{"text": "Tage als Wochentage", "source": "set by user"}]}
    assert store.save_style("morning", second) == 2
    assert store.versions("morning") == [1, 2] and store.styles() == ["morning"]
    assert store.style("morning")["rules"] and store.style("morning", 1)["rules"] == []
    assert store.style("morning", 3) is None and store.style("evening") is None


@pytest.mark.parametrize(
    "profile",
    [
        {"from_library": "radio"},
        {"from_library": "news", "scope": "universe"},
        {"from_library": "news", "values": {"loudness": {"value": 3, "source": "feedback"}}},
        {"from_library": "news", "values": {"pace": {"value": 9, "source": "feedback"}}},
        {"from_library": "news", "values": {"pace": {"value": 3, "source": "a hunch"}}},
        {"from_library": "news", "rules": [{"text": "", "source": "feedback"}]},
    ],
)
def test_a_style_profile_that_does_not_fit_is_refused(store, profile):
    with pytest.raises(profiles.ProfileError):
        store.save_style("x", profile)
    assert store.versions("x") == []


def test_a_listeners_profile_becomes_what_the_instructions_take(store):
    name = store.save_pair({"not_like_this": "a: steif", "because": "zu steif", "but_like_this": "a: locker"})
    profile = profiles.check_style(
        {
            "from_library": "news",
            "values": {"explanation": {"value": 3, "source": "feedback"}},
            "rules": [{"text": "Tage als Wochentage", "source": "set by user"}],
            "pairs": [name, "pair-gone"],
            "prompt": "nicht zu schnell",
        }
    )
    own = profiles.for_composing(profile, store.pairs())
    assert own["values"] == {"explanation": 3} and own["rules"] == ["Tage als Wochentage"]
    assert [pair["because"] for pair in own["pairs"]] == ["zu steif"]
    assert "zu steif" in styles.compose(styles.load("news"), own)["write"]


def test_a_pair_needs_all_three_parts(store):
    with pytest.raises(profiles.ProfileError, match="no because"):
        store.save_pair({"not_like_this": "a", "but_like_this": "b"})


def test_feedback_is_kept_in_order(store):
    store.save_feedback({"episode": "e1", "said": "too dense"})
    store.save_feedback({"episode": "e2", "said": "fits"})
    assert [entry["episode"] for entry in store.feedback()] == ["e1", "e2"]
    (store.root / "feedback" / "0001.yaml").unlink()
    store.save_feedback({"episode": "e3", "said": "fits"})  # a file deleted by hand leads to no overwrite
    assert [entry["episode"] for entry in store.feedback()] == ["e2", "e3"]


def test_one_event_is_no_taste_but_what_was_said_outright_counts_at_once():
    listener = profiles.note(profiles.new_listener(), "stops overviews early", "listening", TODAY)
    assert profiles.notes_that_count(listener) == []
    listener = profiles.note(listener, "stops overviews early", "listening", TODAY)
    assert profiles.notes_that_count(listener) == ["stops overviews early"]
    assert listener["notes"][0]["events"] == 2
    listener = profiles.note(listener, "works with databases", "wish", TODAY, said_outright=True)
    assert profiles.notes_that_count(listener) == ["stops overviews early", "works with databases"]
    profiles.check_listener(listener)


def test_with_learning_switched_off_nothing_is_noted():
    listener = profiles.new_listener() | {"learning": False}
    assert profiles.note(listener, "x", "wish", TODAY, said_outright=True)["notes"] == []


def test_a_listener_can_delete_everything(store):
    store.save_listener(profiles.new_listener())
    store.save_style("morning", {"from_library": "news"})
    store.save_pair({"not_like_this": "a", "because": "b", "but_like_this": "c"})
    store.save_feedback({"said": "fits"})
    store.delete_everything()
    assert not store.root.exists()
    assert store.listener() == profiles.new_listener() and store.styles() == [] and store.pairs() == {}


def test_a_profile_can_grow_as_wide_as_the_listener_likes_with_interest_and_knowledge_apart(store):
    topics = {
        "sport/cycling": {"interest": True, "knowledge": "follows", "source": "set by user"},
        "culture/film/documentaries": {"interest": True, "source": "set by user"},
        "economy": {"interest": False, "knowledge": "works_in_it", "source": "set by user"},
    }
    store.save_listener({"about": "Ich fahre viel Rad und arbeite in einer Bank.", "topics": topics})
    kept = store.listener()
    assert kept["topics"] == topics and kept["about"].startswith("Ich fahre")
    assert "knowledge" not in kept["topics"]["culture/film/documentaries"]

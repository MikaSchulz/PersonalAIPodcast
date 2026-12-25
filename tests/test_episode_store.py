from datetime import datetime

import pytest

from podcast.episode_store import EpisodeStore

NOW = datetime(2026, 12, 25, 12, 0)


@pytest.fixture
def store(tmp_path):
    return EpisodeStore(str(tmp_path / "private" / "episodes"))


def test_id_is_readable_and_unique(store):
    assert store.create("Wärmepumpen & Häuser?", NOW) == "2026-12-25-waermepumpen-haeuser"
    assert store.create("Wärmepumpen & Häuser?", NOW) == "2026-12-25-waermepumpen-haeuser-2"


@pytest.mark.parametrize("topic", ["../../etc", "日本", "/", "a" * 300])
def test_any_topic_gives_a_folder_inside_the_root(store, topic):
    episode_id = store.create(topic, NOW)

    assert store.path(episode_id).resolve().parent == store.root.resolve()


def test_saved_result_can_be_loaded(store):
    episode_id = store.create("x", NOW)
    store.save(episode_id, "order", {"topic": "Wärme"})

    assert store.load(episode_id, "order") == {"topic": "Wärme"}
    assert store.load(episode_id, "dossier") is None


def test_failed_save_keeps_the_earlier_result(store):
    episode_id = store.create("x", NOW)
    store.save(episode_id, "order", {"topic": "good"})

    with pytest.raises(TypeError):
        store.save(episode_id, "order", {"topic": object()})

    assert store.load(episode_id, "order") == {"topic": "good"}
    assert [p.name for p in store.path(episode_id).iterdir()] == ["order.json"]

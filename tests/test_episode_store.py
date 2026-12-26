from datetime import datetime

import pytest
from fakes import FakeGoogleStorage

from podcast.episode_store import AlreadyRunning, EpisodeStore
from podcast.google_cloud import Bucket
from podcast.storage import Folder

NOW = datetime(2026, 12, 25, 12, 0)


@pytest.fixture(params=["folder", "bucket"])
def files(request, tmp_path):
    return Folder(tmp_path) if request.param == "folder" else Bucket("b", FakeGoogleStorage())


@pytest.fixture
def store(files):
    return EpisodeStore("private/episodes", files)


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


def test_failed_save_keeps_the_earlier_result(store, files):
    episode_id = store.create("x", NOW)
    store.save(episode_id, "order", {"topic": "good"})

    with pytest.raises(TypeError):
        store.save(episode_id, "order", {"topic": object()})

    assert store.load(episode_id, "order") == {"topic": "good"}
    assert files.names(f"private/episodes/{episode_id}") == ["order.json"]


def test_a_second_run_of_the_same_episode_is_refused_until_the_first_ends(store):
    episode_id = store.create("x", NOW)
    with store.only_run(episode_id):
        with pytest.raises(AlreadyRunning, match="since 20"), store.only_run(episode_id):
            pass
        with pytest.raises(AlreadyRunning), store.only_run(episode_id):  # the refused run left the mark alone
            pass
    with pytest.raises(ZeroDivisionError), store.only_run(episode_id):
        raise ZeroDivisionError
    with store.only_run(episode_id):
        pass


def test_an_episode_whose_run_was_killed_can_be_taken_over(store, files):
    episode_id = store.create("x", NOW)
    files.create(f"private/episodes/{episode_id}/running.txt", "2026-12-25 12:00 UTC")
    with store.only_run(episode_id, take_over=True):
        pass

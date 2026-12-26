"""Folder and bucket must behave the same, so the same tests run against both."""

import pytest
from fakes import FakeGoogleStorage
from google.api_core.exceptions import Forbidden, NotFound

from podcast import storage
from podcast.google_cloud import Bucket
from podcast.storage import Folder, StorageError


@pytest.fixture(params=["folder", "bucket"])
def files(request, tmp_path):
    return Folder(tmp_path) if request.param == "folder" else Bucket("b", FakeGoogleStorage())


def test_a_file_comes_back_as_it_was_written(files):
    assert files.read("a/b.txt") is None
    files.write("a/b.txt", "Wärme")
    files.write("a/b.txt", "Wärmepumpe\r\nneu")
    assert files.read("a/b.txt").splitlines() == ["Wärmepumpe", "neu"]


def test_a_new_file_never_replaces_another(files):
    assert files.create("a/b.txt", "first")
    assert not files.create("a/b.txt", "second")
    assert files.read("a/b.txt") == "first"


def test_a_folder_can_be_claimed_once(files):
    assert files.claim_folder("a/b")
    assert not files.claim_folder("a/b")
    assert files.names("a/b") == []


def test_deleting_twice_is_fine(files):
    files.write("a.txt", "x")
    files.delete("a.txt")
    files.delete("a.txt")
    assert files.read("a.txt") is None


def test_only_the_files_of_this_folder_are_listed(files):
    for name in ("a/2.txt", "a/1.txt", "a/b/3.txt", "ab/4.txt"):
        files.write(name, "x")
    assert files.names("a") == ["1.txt", "2.txt"]
    assert files.names("missing") == []


def test_one_variable_decides_where_the_files_are(monkeypatch):
    assert isinstance(storage.files(), Folder) and not storage.in_cloud()
    monkeypatch.setattr(storage, "_bucket", lambda name: f"bucket {name}")
    monkeypatch.setenv("PODCAST_STORAGE", "gs://mine/")
    assert storage.files() == "bucket mine" and storage.in_cloud()
    monkeypatch.setenv("PODCAST_STORAGE", "mine")
    with pytest.raises(StorageError, match="gs://"):
        storage.files()


@pytest.mark.parametrize("error", [Forbidden("no"), NotFound("The specified bucket does not exist."), OSError("net")])
def test_a_bucket_that_cannot_be_used_is_not_taken_for_a_missing_file(monkeypatch, error):
    client = FakeGoogleStorage()

    def fail(*args, **kwargs):
        raise error

    monkeypatch.setattr("fakes.FakeBlob.download_as_bytes", fail)
    monkeypatch.setattr("fakes.FakeBlob.upload_from_string", fail)
    for action in (lambda f: f.read("a"), lambda f: f.write("a", "x"), lambda f: f.create("a", "x")):
        with pytest.raises(StorageError, match="'b'"):
            action(Bucket("b", client))

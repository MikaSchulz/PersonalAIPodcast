"""Google's storage and database. The only module that uses them. The sign-in is found automatically.

On Google Cloud it is the identity of the job. With Google's emulators no sign-in is needed.
"""

from google.api_core.exceptions import GoogleAPIError, NotFound, PreconditionFailed
from google.auth.exceptions import GoogleAuthError
from google.cloud import firestore, storage
from google.cloud.storage.retry import DEFAULT_RETRY
from requests.exceptions import RequestException

from podcast.storage import BUCKET, StorageError

NEW = 0  # as Google counts: only if there is no version of this file yet
PROBLEMS = (GoogleAPIError, GoogleAuthError, RequestException, OSError)
TEXT = "text/plain; charset=utf-8"


class Bucket:
    """Files in a private bucket. Google writes a file completely or not at all."""

    def __init__(self, name: str, client: storage.Client | None = None):
        self._name = name
        try:
            self._client = client or storage.Client()
        except PROBLEMS as exc:
            raise _problem(name, exc) from exc
        self._bucket = self._client.bucket(name)

    def read(self, name: str) -> str | None:
        try:
            return self._bucket.blob(name).download_as_bytes().decode("utf-8")
        except NotFound as exc:
            if "bucket does not exist" in str(exc):
                raise _problem(self._name, exc) from exc
            return None
        except PROBLEMS as exc:
            raise _problem(self._name, exc) from exc

    def write(self, name: str, text: str) -> None:
        try:
            # Writing the same text twice does no harm, so a lost connection is tried again.
            self._bucket.blob(name).upload_from_string(text.encode(), content_type=TEXT, retry=DEFAULT_RETRY)
        except PROBLEMS as exc:
            raise _problem(self._name, exc) from exc

    def create(self, name: str, text: str) -> bool:
        try:
            self._bucket.blob(name).upload_from_string(text.encode(), content_type=TEXT, if_generation_match=NEW)
        except PreconditionFailed:
            return False
        except PROBLEMS as exc:
            raise _problem(self._name, exc) from exc
        return True

    def delete(self, name: str) -> None:
        try:
            self._bucket.blob(name).delete(retry=DEFAULT_RETRY)
        except NotFound:
            pass
        except PROBLEMS as exc:
            raise _problem(self._name, exc) from exc

    def claim_folder(self, name: str) -> bool:
        return self.create(f"{name}/", "")  # a bucket has no folders, Google's own console marks them like this

    def names(self, folder: str) -> list[str]:
        prefix = f"{folder.strip('/')}/"
        try:
            found = [blob.name.removeprefix(prefix) for blob in self._client.list_blobs(self._bucket, prefix=prefix)]
        except PROBLEMS as exc:
            raise _problem(self._name, exc) from exc
        return sorted(name for name in found if name and "/" not in name)

    def address(self, name: str) -> str:
        return f"{BUCKET}{self._name}/{name}"


def document(collection: str, name: str) -> dict | None:
    """One entry of the database, or None if there is no such entry."""
    try:
        return firestore.Client().collection(collection).document(name).get().to_dict()
    except PROBLEMS as exc:
        raise StorageError(f"The database cannot be used: {exc}") from exc


def _problem(name: str, exc: Exception) -> StorageError:
    return StorageError(f"The bucket '{name}' cannot be used: {exc}")

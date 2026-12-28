# ABOUTME: The private bucket the lab's base is shared through: its settings, and files in and out.
# ABOUTME: It knows no table and no report: what goes in it, and where, is `share.py`'s to say.

from collections.abc import Callable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path
from typing import TYPE_CHECKING

import obstore
from obstore.exceptions import (
    BaseError,
    GenericError,
    PermissionDeniedError,
    UnauthenticatedError,
)
from obstore.store import ObjectStore, S3Store

from wowperf.lab.store import StoreError

if TYPE_CHECKING:
    # Told to the type checker alone: obstore 0.12.1 has no such name at run time.
    from obstore.store import S3Credential

ENDPOINT = "WOWPERF_R2_ENDPOINT"
BUCKET = "WOWPERF_R2_BUCKET"
KEY_ID = "WOWPERF_R2_ACCESS_KEY_ID"
SECRET = "WOWPERF_R2_SECRET_ACCESS_KEY"
SETTINGS = (ENDPOINT, BUCKET, KEY_ID, SECRET)

AT_ONCE = 8
"""How many files go or come at the same time: a night is some thirty, most of them small."""

RETRIES = 3
"""How many times a request the bucket does not answer is asked again."""


class BucketError(StoreError):
    """The bucket cannot be used as it is set up, or refused what was asked of it."""


class BucketUnreachable(BucketError):
    """The bucket did not answer, as with no connection. What was read of it before still holds."""


@contextmanager
def _asked(what: str) -> Iterator[None]:
    """Say a refusal of the bucket in the lab's words. Only the first line of the client's own is
    kept: the rest is its internals."""
    try:
        yield
    except (PermissionDeniedError, UnauthenticatedError) as error:
        raise BucketError(
            f"The bucket refused to {what}: its token may only read, be revoked, or be for "
            f"another bucket ({KEY_ID}, {SECRET}, {BUCKET})"
        ) from error
    except FileNotFoundError as error:
        raise BucketError(
            f"The bucket could not {what}: it is not there, or a file of it has just gone "
            f"({BUCKET}, {ENDPOINT})"
        ) from error
    except GenericError as error:
        said = str(error).partition("\n")[0]
        raise BucketUnreachable(f"The bucket did not answer, asked to {what}: {said}") from error
    except BaseError as error:
        said = str(error).partition("\n")[0]
        raise BucketError(f"The bucket could not {what}: {said}") from error


class Bucket:
    """Files under names, in a bucket or, in the tests, in a folder: the same calls reach both."""

    def __init__(self, store: ObjectStore) -> None:
        self._store = store

    def read(self, name: str) -> bytes | None:
        """One file's content, or None where the bucket holds none of that name."""
        with _asked(f"read {name}"):
            try:
                return bytes(obstore.get(self._store, name).bytes())
            except FileNotFoundError:
                return None

    def write(self, name: str, content: bytes) -> None:
        with _asked(f"write {name}"):
            obstore.put(self._store, name, content)

    def send(self, files: Mapping[str, Path]) -> None:
        """Write each local file under its name; the first refusal stops the lot."""

        def one(name: str) -> None:
            with _asked(f"write {name}"):
                obstore.put(self._store, name, files[name])

        self._each(one, list(files))

    def fetch(self, files: Mapping[str, Path]) -> None:
        """Write each named file of the bucket to its local path, whose folder exists."""

        def one(name: str) -> None:
            with _asked(f"read {name}"):
                content = bytes(obstore.get(self._store, name).bytes())
            files[name].write_bytes(content)

        self._each(one, list(files))

    @staticmethod
    def _each(one: Callable[[str], None], names: Sequence[str]) -> None:
        with ThreadPoolExecutor(AT_ONCE) as pool:
            for _ in pool.map(one, names):
                pass

    def names(self, folder: str) -> list[str]:
        """Every file under a folder, at any depth."""
        with _asked(f"list {folder}"):
            return [entry["path"] for page in obstore.list(self._store, folder) for entry in page]

    def folders(self) -> list[str]:
        """The folders at the top of the bucket."""
        with _asked("list its folders"):
            return sorted(obstore.list_with_delimiter(self._store)["common_prefixes"])

    def remove(self, names: Sequence[str]) -> None:
        with _asked("remove files"):
            if names:
                obstore.delete(self._store, names)


def open_bucket(environ: Mapping[str, str]) -> Bucket | None:
    """The bucket the settings name, None where none of them is set, or a `BucketError` naming
    those that are missing. No value is ever repeated in a message."""
    missing = [name for name in SETTINGS if not environ.get(name)]
    if len(missing) == len(SETTINGS):
        return None
    if missing:
        raise BucketError(f"The bucket's settings lack {', '.join(missing)}; see .env.example")

    # Given by a provider and not as arguments: the client would add to those an
    # AWS_SESSION_TOKEN found in the environment, another account's (obstore 0.12.1, 2026-12-28).
    def credentials() -> "S3Credential":
        return {
            "access_key_id": environ[KEY_ID],
            "secret_access_key": environ[SECRET],
            "token": None,
            "expires_at": None,
        }

    return Bucket(
        S3Store(
            environ[BUCKET],
            endpoint=environ[ENDPOINT],
            region="auto",
            credential_provider=credentials,
            retry_config={"max_retries": RETRIES, "retry_timeout": timedelta(seconds=30)},
        )
    )

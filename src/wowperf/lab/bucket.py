# ABOUTME: The private bucket the lab's base is shared through: its settings, and files in and out.
# ABOUTME: It knows no table and no report: what goes in it, and where, is `share.py`'s to say.

import hashlib
import re
from collections.abc import Callable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

import obstore
from obstore.exceptions import AlreadyExistsError, BaseError, PreconditionError
from obstore.store import ObjectStore, S3Store

from wowperf.lab.store import StoreError

if TYPE_CHECKING:
    # Told to the type checker alone: obstore 0.12.1 has no such names at run time.
    from obstore.store import ClientConfig, S3Credential

ENDPOINT = "WOWPERF_R2_ENDPOINT"
BUCKET = "WOWPERF_R2_BUCKET"
KEY_ID = "WOWPERF_R2_ACCESS_KEY_ID"
SECRET = "WOWPERF_R2_SECRET_ACCESS_KEY"
SETTINGS = (ENDPOINT, BUCKET, KEY_ID, SECRET)

AT_ONCE = 8
"""How many files go or come at the same time: a night is some thirty, most of them small."""

RETRIES = 3
"""How many times a request the bucket does not answer is asked again."""

CONNECTED_WITHIN = timedelta(seconds=5)
ANSWERED_WITHIN = timedelta(seconds=30)
FILE_WITHIN = timedelta(minutes=10)
"""How long a connection may take to be made, then a request to be whole, its body included: any
but a file's, and a file's. A client has one such limit for all it asks (obstore 0.12.1), and its
`read_timeout` is none for a file: it cuts a sending that lasts longer (tried 2026-12-28)."""

_HOST_ALONE = re.compile(r"(?i:https)://(?:[A-Za-z0-9._-]+|\[[0-9A-Fa-f:.]+\])(?::\d+)?/?")
# Cloudflare's rule for a bucket's name (its "Create new buckets" page, read 2026-12-28).
_BUCKET_NAME = re.compile(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]")
_PRINTABLE = re.compile(r"[!-~]+")


class BucketError(StoreError):
    """The bucket cannot be used as it is set up, or refused what was asked of it."""


class FileGone(BucketError):
    """The bucket is not there, or a file of it that was named has gone."""


class BucketUnreachable(BucketError):
    """The bucket did not answer, as with no connection. What was read of it before still holds."""


# obstore 0.12.1 puts no status on its errors, so it is read from their first line, where the
# client's account of a request comes before anything the server wrote: before its XML, which the
# match never crosses (2026-12-28). A file it would not delete may be told with the server's message
# as plain text, so that line is not read at all.
_OUTCOME = re.compile(
    r"^[^<]*?Error performing [A-Z]+ \S+ in [^<]*? - "
    r"(?:Server returned non-2xx status code: (\d{3})|HTTP error: error sending request$)"
)
_CUT = "HTTP error: request or response body error"
_KEPT = "Generic S3 error: DeleteObjects request failed for key"


def _answered(error: Exception) -> int | None:
    """The HTTP status of the bucket's answer, 0 where the request got none or only part of one,
    None where the error says neither."""
    line = str(error).partition("\n")[0]
    if line.startswith(_KEPT):
        return None
    found = _OUTCOME.search(line)
    if found:
        return int(found[1] or 0)
    return 0 if line.endswith(_CUT) else None


def _said(what: str, error: Exception) -> BucketError:
    """A failure in the lab's words. None of the client's own are repeated, since they hold the
    endpoint, the bucket's name and the server's; they stay on the error's cause."""
    status = _answered(error)
    http = f" (HTTP {status})" if status else ""
    if status is not None and (status in (0, 429) or (status >= 500 and status != 501)):
        return BucketUnreachable(
            f"The bucket did not answer, asked to {what}{http}; check the connection and {ENDPOINT}"
        )
    if status in (401, 403):
        return BucketError(
            f"The bucket refused to {what}{http}: its token may only read, be revoked, or be for "
            f"another bucket ({KEY_ID}, {SECRET}, {BUCKET})"
        )
    if status == 404 or isinstance(error, FileNotFoundError):
        return FileGone(
            f"The bucket could not {what}{http}: it is not there, or a file of it has just gone "
            f"({BUCKET}, {ENDPOINT})"
        )
    return BucketError(f"The bucket could not {what}{http}; check {ENDPOINT} and {BUCKET}")


@contextmanager
def _asked(what: str) -> Iterator[None]:
    """Say a failure of what was asked of the bucket as a `BucketError`."""
    try:
        yield
    except (BaseError, FileNotFoundError) as error:
        raise _said(what, error) from error


def _tag_of(content: bytes) -> str:
    """The tag of one file's content: the MD5 of its bytes, quoted as S3 and R2 quote the tag of a
    single put. The tag is judged on the content, never on a store's own tag alone."""
    return f'"{hashlib.md5(content, usedforsecurity=False).hexdigest()}"'


class Bucket:
    """Files under names, in a bucket or, in the tests, in a folder: the same calls reach both.
    `files` is the client `send` and `fetch` ask, where theirs is not the one of all the rest."""

    def __init__(self, store: ObjectStore, files: ObjectStore | None = None) -> None:
        self._store = store
        self._files = store if files is None else files

    def read(self, name: str) -> bytes | None:
        """One file's content, or None where the bucket holds none of that name. A bucket that is
        itself missing reads as None too: a listing tells the two apart."""
        with _asked(f"read {name}"):
            try:
                return bytes(obstore.get(self._store, name).bytes())
            except FileNotFoundError:
                return None

    def read_tagged(self, name: str) -> tuple[bytes, str] | None:
        """One file's content with the tag of that very content, None where there is none."""
        with _asked(f"read {name}"):
            try:
                content = bytes(obstore.get(self._store, name).bytes())
            except FileNotFoundError:
                return None
            return content, _tag_of(content)

    def write(self, name: str, content: bytes) -> None:
        with _asked(f"write {name}"):
            obstore.put(self._store, name, content)

    def write_over(self, name: str, content: bytes, tag: str | None) -> bool:
        """Write a file only over the version `tag` names, or only where there is none with no
        tag, and say whether it was written. The bucket judges it at the moment of the write. A
        write whose answer is lost is sent again by the client, and can so be refused because of
        itself: whoever is refused reads the file before believing it."""
        with _asked(f"write {name}"):
            try:
                self._put_over(name, content, tag)
            except (AlreadyExistsError, PreconditionError):
                return False
            except FileNotFoundError:
                # The version named has gone. With no tag, the bucket itself is missing.
                if tag is None:
                    raise
                return False
        return True

    def _put_over(self, name: str, content: bytes, tag: str | None) -> None:
        if tag is None:
            obstore.put(self._store, name, content, mode="create")
            return
        # The store's own tag holds the write to the version read at the moment of the write; the
        # content must also be the one `tag` names, since a store's own tag can be shared by two
        # writes of one size (a local folder's is its date and size).
        answer = obstore.get(self._store, name)
        if _tag_of(bytes(answer.bytes())) != tag:
            raise PreconditionError("it is another version")
        obstore.put(self._store, name, content, mode={"e_tag": answer.meta["e_tag"]})

    def send(self, files: Mapping[str, Path]) -> None:
        """Write each local file under its name; the first refusal stops the lot.

        A refusal of `send` or `fetch` names no file: a name holds its report's code, and
        another guild's report is never named."""

        def one(name: str) -> None:
            # Opened first, so that a local file that is missing is not blamed on the bucket.
            with files[name].open("rb") as content, _asked("write a file"):
                obstore.put(self._files, name, content)

        self._each(one, list(files))

    def fetch(self, files: Mapping[str, Path]) -> None:
        """Write each named file of the bucket to its local path, whose folder exists."""

        def one(name: str) -> None:
            with _asked("read a file"):
                content = bytes(obstore.get(self._files, name).bytes())
            files[name].write_bytes(content)

        self._each(one, list(files))

    @staticmethod
    def _each(one: Callable[[str], None], names: Sequence[str]) -> None:
        with ThreadPoolExecutor(AT_ONCE) as pool:
            for _ in pool.map(one, names):
                pass

    def names(self, folder: str) -> list[str]:
        """Every file under a folder, at any depth."""
        return list(self.dates(folder))

    def dates(self, folder: str) -> dict[str, datetime]:
        """Every file under a folder, at any depth, with when it was written, by the bucket's own
        clock."""
        with _asked(f"list {folder}"):
            return {
                entry["path"]: entry["last_modified"]
                for page in obstore.list(self._store, folder) for entry in page
            }

    def folders(self) -> list[str]:
        """The folders at the top of the bucket."""
        with _asked("list its folders"):
            return sorted(obstore.list_with_delimiter(self._store)["common_prefixes"])

    def remove(self, names: Sequence[str]) -> None:
        """Remove the named files. S3 ignores a name it does not hold, where a folder raises once
        it has removed the others."""
        with _asked("remove files"):
            if names:
                obstore.delete(self._store, names)


def _check(environ: Mapping[str, str]) -> None:
    """Refuse a setting that cannot be right, naming it and not its value. The client panics on an
    endpoint with no scheme or an odd host, on a name or a key it cannot put in a request, and a
    panic is no `Exception`, which nothing catches. A name such as `..` addresses something else."""
    endpoint = environ[ENDPOINT]
    if any(character.isspace() for character in endpoint):
        raise BucketError(f"{ENDPOINT} holds a space or a line break; see .env.example")
    try:
        # Reading the port is what refuses one out of range.
        urlsplit(endpoint).port  # noqa: B018
        wanted = _HOST_ALONE.fullmatch(endpoint) is not None
    except ValueError:
        wanted = False
    if not wanted:
        raise BucketError(f"{ENDPOINT} is not https://<host> and nothing more; see .env.example")
    if not _BUCKET_NAME.fullmatch(environ[BUCKET]):
        raise BucketError(
            f"{BUCKET} is no bucket's name: 3 to 63 lowercase letters, digits and hyphens, "
            "with no hyphen first or last"
        )
    for name in (KEY_ID, SECRET):
        if not _PRINTABLE.fullmatch(environ[name]):
            raise BucketError(f"{name} holds a space, a line break or a character no key has")


def _s3_store(environ: Mapping[str, str], client: "ClientConfig") -> S3Store:
    """The client of the settings' bucket, deaf to the `AWS_*` variables that would move, unsign or
    add to a request. It reads every one it is not told otherwise (obstore 0.12.1, 2026-12-28)."""

    # Given by a provider and not as arguments: the client would add to those an
    # AWS_SESSION_TOKEN found in the environment, another account's.
    def credentials() -> "S3Credential":
        return {
            "access_key_id": environ[KEY_ID],
            "secret_access_key": environ[SECRET],
            "token": None,
            "expires_at": None,
        }

    # AWS_CHECKSUM_ALGORITHM and AWS_SERVER_SIDE_ENCRYPTION have no value that turns them off, so
    # they cannot be told otherwise. Giving `client_options` at all sets aside those of AWS_*.
    return S3Store(
        environ[BUCKET],
        aws_endpoint_url_s3=environ[ENDPOINT],
        region="auto",
        skip_signature=False,
        virtual_hosted_style_request=False,
        s3_express=False,
        request_payer=False,
        unsigned_payload=False,
        disable_bulk_delete=False,
        credential_provider=credentials,
        client_options=client,
        retry_config={"max_retries": RETRIES, "retry_timeout": timedelta(seconds=30)},
    )


def _s3_bucket(environ: Mapping[str, str], *, allow_http: bool = False) -> Bucket:
    """The settings' bucket, with a file's longer limit for the files alone: a bucket that falls
    silent is said by whatever small is asked of it, which every command asks first."""

    def within(limit: timedelta) -> S3Store:
        return _s3_store(environ, {
            "allow_http": allow_http, "connect_timeout": CONNECTED_WITHIN, "timeout": limit,
        })

    return Bucket(within(ANSWERED_WITHIN), within(FILE_WITHIN))


def open_bucket(environ: Mapping[str, str]) -> Bucket | None:
    """The bucket the settings name, None where none of them is set, or a `BucketError` naming
    those that are missing or wrong. No value is ever repeated in a message."""
    missing = [name for name in SETTINGS if not environ.get(name)]
    if len(missing) == len(SETTINGS):
        return None
    if missing:
        raise BucketError(f"The bucket's settings lack {', '.join(missing)}; see .env.example")
    _check(environ)
    try:
        return _s3_bucket(environ)
    except (BaseError, ValueError) as error:
        raise BucketError(
            f"The bucket's client could not be made: check {ENDPOINT}, {BUCKET} and the AWS_ "
            "variables of the environment"
        ) from error

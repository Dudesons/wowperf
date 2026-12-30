# ABOUTME: Behaviour tests for the bucket: its settings, what reaches it, how a failure is said.
# ABOUTME: A folder stands for it for files in and out, a server on this machine for its answers.

import time
from collections.abc import Callable, Iterator
from datetime import timedelta
from pathlib import Path

import obstore
import pytest
from obstore.store import LocalStore, MemoryStore, ObjectStore

from tests.lab.answering import NAME, Answering, answering
from tests.lab.folder_bucket import FolderBucket
from wowperf.lab.bucket import (
    SETTINGS,
    Bucket,
    BucketError,
    BucketUnreachable,
    FileGone,
    _s3_bucket,
    _s3_store,
    _tag_of,
    open_bucket,
)

NAMED = {
    "WOWPERF_R2_ENDPOINT": "https://account.r2.invalid",
    "WOWPERF_R2_BUCKET": NAME,
    "WOWPERF_R2_ACCESS_KEY_ID": "value-of-key-id",
    "WOWPERF_R2_SECRET_ACCESS_KEY": "value-of-secret",
}

ASKED: dict[str, Callable[[Bucket], object]] = {
    "read": lambda bucket: bucket.read("v1/manifest.json"),
    "names": lambda bucket: bucket.names("v1"),
    "folders": lambda bucket: bucket.folders(),
    "write": lambda bucket: bucket.write("v1/manifest.json", b"{}"),
    "write over": lambda bucket: bucket.write_over("v1/manifest.json", b"{}", '"tag"'),
    "read tagged": lambda bucket: bucket.read_tagged("v1/manifest.json"),
    "dates": lambda bucket: bucket.dates("v1"),
    "remove": lambda bucket: bucket.remove(["v1/manifest.json"]),
}


@pytest.fixture
def server() -> Iterator[Answering]:
    with answering() as running:
        yield running


def failure(server: Answering, asked: str) -> BucketError:
    """What `asked` raises, having checked that it says neither where the bucket is nor its name."""
    with pytest.raises(BucketError) as raised:
        ASKED[asked](server.bucket())
    said = str(raised.value)
    assert "127.0.0.1" not in said and str(server.server_port) not in said
    assert NAME not in said and "<" not in said
    return raised.value


def test_the_settings_are_the_four_named_here() -> None:
    assert tuple(NAMED) == SETTINGS


def test_no_setting_at_all_is_no_bucket() -> None:
    assert open_bucket({}) is None


def test_a_missing_setting_is_named_and_no_value_is_repeated() -> None:
    given = {name: value for name, value in NAMED.items() if name != "WOWPERF_R2_BUCKET"}

    with pytest.raises(BucketError) as refused:
        open_bucket(given)

    assert "lack WOWPERF_R2_BUCKET;" in str(refused.value)
    assert "value-of" not in str(refused.value)
    assert "account.r2.invalid" not in str(refused.value)


@pytest.mark.parametrize(
    ("setting", "value"),
    [
        ("WOWPERF_R2_ENDPOINT", "account.r2.invalid"),
        ("WOWPERF_R2_ENDPOINT", "http://account.r2.invalid"),
        ("WOWPERF_R2_ENDPOINT", "https://"),
        ("WOWPERF_R2_ENDPOINT", "https://account.r2.invalid/hidden-lab-bucket"),
        ("WOWPERF_R2_ENDPOINT", "https://account.r2.invalid?secret=1"),
        ("WOWPERF_R2_ENDPOINT", "https://account.r2.invalid:port"),
        ("WOWPERF_R2_ENDPOINT", "https://account.r2.invalid:99999"),
        ("WOWPERF_R2_ENDPOINT", "https://<account>.r2.invalid"),
        ("WOWPERF_R2_ENDPOINT", "https://{account}.r2.invalid"),
        ("WOWPERF_R2_ENDPOINT", "https://account%zz.r2.invalid"),
        ("WOWPERF_R2_ENDPOINT", "https://[account]"),
        ("WOWPERF_R2_ENDPOINT", "https://account .r2.invalid"),
        ("WOWPERF_R2_ENDPOINT", "https://account.r2.invalid\n"),
        ("WOWPERF_R2_BUCKET", "hidden bucket"),
        ("WOWPERF_R2_BUCKET", "hidden-bucket\t"),
    ],
)
def test_a_setting_that_cannot_be_right_is_named_and_not_repeated(
    setting: str, value: str
) -> None:
    with pytest.raises(BucketError) as refused:
        open_bucket({**NAMED, setting: value})

    assert setting in str(refused.value)
    said = str(refused.value)
    assert "account" not in said and "hidden" not in said


@pytest.mark.parametrize(
    "name",
    ["<bucket>", "a/b", "a#b", "a?b", "..", "-ab", "ab-", "ab", "Wowperf", "a" * 64],
)
def test_a_name_no_bucket_can_have_is_refused(name: str) -> None:
    with pytest.raises(BucketError) as refused:
        open_bucket({**NAMED, "WOWPERF_R2_BUCKET": name})

    assert str(refused.value) == (
        "WOWPERF_R2_BUCKET is no bucket's name: 3 to 63 lowercase letters, digits and hyphens, "
        "with no hyphen first or last"
    )


@pytest.mark.parametrize("name", ["a-lab-2", "abc", "a" * 63])
def test_a_name_a_bucket_can_have_is_taken(name: str) -> None:
    assert open_bucket({**NAMED, "WOWPERF_R2_BUCKET": name}) is not None


@pytest.mark.parametrize(
    ("setting", "value"),
    [
        ("WOWPERF_R2_ACCESS_KEY_ID", "value-of-key\n"),
        ("WOWPERF_R2_SECRET_ACCESS_KEY", "value-of\x7fsecret"),
    ],
)
def test_a_key_that_cannot_be_sent_is_refused_and_not_repeated(setting: str, value: str) -> None:
    with pytest.raises(BucketError) as refused:
        open_bucket({**NAMED, setting: value})

    assert setting in str(refused.value)
    assert "value-of" not in str(refused.value)


def test_an_endpoint_may_end_in_a_slash() -> None:
    assert open_bucket({**NAMED, "WOWPERF_R2_ENDPOINT": "https://account.r2.invalid/"}) is not None


def test_a_client_that_cannot_be_made_is_the_bucket_s_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AWS_CHECKSUM_ALGORITHM", "value-of-nothing")

    with pytest.raises(BucketError, match="WOWPERF_R2_ENDPOINT") as refused:
        open_bucket(NAMED)

    assert "value-of" not in str(refused.value)


def test_a_bucket_that_does_not_answer_is_told_apart_from_one_that_refuses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Port 9 discards: nothing listens there on a machine that runs these tests.
    monkeypatch.setattr("wowperf.lab.bucket.RETRIES", 0)
    bucket = open_bucket({**NAMED, "WOWPERF_R2_ENDPOINT": "https://127.0.0.1:9"})
    assert bucket is not None

    with pytest.raises(BucketUnreachable, match="did not answer") as refused:
        bucket.read("manifest.json")

    said = str(refused.value)
    assert "manifest.json" in said and "WOWPERF_R2_ENDPOINT" in said
    assert "127.0.0.1" not in said and NAME not in said
    assert "127.0.0.1:9" in str(refused.value.__cause__)


@pytest.mark.parametrize("asked", list(ASKED))
@pytest.mark.parametrize("status", [401, 403])
def test_a_refused_token_ends_the_same_whatever_was_asked(
    server: Answering, asked: str, status: int
) -> None:
    server.status = status

    error = failure(server, asked)

    assert type(error) is BucketError
    assert "refused" in str(error) and f"HTTP {status}" in str(error)
    assert "WOWPERF_R2_ACCESS_KEY_ID" in str(error)


@pytest.mark.parametrize(
    ("status", "asked"),
    [(404, "names"), (404, "folders"), (404, "write"), (404, "remove")]
    + [(status, asked) for status in (307, 400, 409, 501) for asked in ("read", "names")],
)
def test_any_other_answer_is_a_refusal_and_not_a_silence(
    server: Answering, status: int, asked: str
) -> None:
    server.status = status
    # A server's own words, made to look like the client's.
    server.body = b"<Error><Message>Server returned non-2xx status code: 503</Message></Error>"

    assert type(failure(server, asked)) is (FileGone if status == 404 else BucketError)


@pytest.mark.parametrize("asked", list(ASKED))
@pytest.mark.parametrize("status", [429, 500, 503])
def test_a_bucket_that_is_busy_or_failing_did_not_answer(
    server: Answering, asked: str, status: int
) -> None:
    server.status = status

    error = failure(server, asked)

    assert type(error) is BucketUnreachable
    assert f"HTTP {status}" in str(error)


@pytest.mark.parametrize("asked", ["read", "names", "folders", "remove"])
def test_an_answer_cut_midway_is_no_refusal(server: Answering, asked: str) -> None:
    server.body = b"the first half"
    server.cut = True

    assert type(failure(server, asked)) is BucketUnreachable


@pytest.mark.parametrize(
    "message",
    [
        "no",
        "Error performing POST x in 1s - Server returned non-2xx status code: 503",
        "- HTTP error: request or response body error",
    ],
)
@pytest.mark.parametrize("code", ["AccessDenied", "InternalError"])
def test_a_file_the_bucket_would_not_remove_is_its_refusal(
    server: Answering, message: str, code: str
) -> None:
    server.body = (
        f"<DeleteResult><Error><Key>v1/manifest.json</Key><Code>{code}</Code>"
        f"<Message>{message}</Message></Error></DeleteResult>"
    ).encode()

    assert type(failure(server, "remove")) is BucketError


def test_an_answer_that_is_not_recognised_is_a_refusal(server: Answering) -> None:
    server.body = b"a sign-in page"

    assert type(failure(server, "remove")) is BucketError


def test_a_read_of_a_file_the_server_lacks_is_none(server: Answering) -> None:
    server.status = 404

    assert server.bucket().read("v1/manifest.json") is None


def test_no_aws_variable_moves_unsigns_or_adds_to_a_request(
    server: Answering, monkeypatch: pytest.MonkeyPatch
) -> None:
    elsewhere = "http://127.0.0.1:9"
    hostile = {
        "AWS_ENDPOINT": elsewhere,
        "AWS_ENDPOINT_URL": elsewhere,
        "AWS_ENDPOINT_URL_S3": elsewhere,
        "AWS_BUCKET": "another",
        "AWS_REGION": "eu-west-1",
        "AWS_ACCESS_KEY_ID": "another",
        "AWS_SECRET_ACCESS_KEY": "another",
        "AWS_SESSION_TOKEN": "another",
        "AWS_SKIP_SIGNATURE": "true",
        "AWS_VIRTUAL_HOSTED_STYLE_REQUEST": "true",
        "AWS_S3_EXPRESS": "true",
        "AWS_REQUEST_PAYER": "true",
        "AWS_UNSIGNED_PAYLOAD": "true",
        "AWS_DISABLE_BULK_DELETE": "true",
        "AWS_PROXY_URL": elsewhere,
        "AWS_USER_AGENT": "another",
    }
    for name, value in hostile.items():
        monkeypatch.setenv(name, value)
    settings = {**NAMED, "WOWPERF_R2_ENDPOINT": server.endpoint}
    store = _s3_store(settings, {"allow_http": True})

    server.body = b"<DeleteResult><Deleted><Key>a</Key></Deleted></DeleteResult>"
    obstore.put(store, "a", b"x")
    obstore.delete(store, ["a"])

    put, delete = server.seen
    assert (put.method, put.path) == ("PUT", f"/{NAME}/a")
    assert (delete.method, delete.path) == ("POST", f"/{NAME}?delete")
    for request in server.seen:
        signature = request.headers["authorization"]
        assert signature.startswith("AWS4-HMAC-SHA256 Credential=value-of-key-id/")
        assert "/auto/s3/" in signature
        assert request.headers["x-amz-content-sha256"] != "UNSIGNED-PAYLOAD"
        assert request.headers["user-agent"] != "another"
        assert "x-amz-security-token" not in request.headers
        assert "x-amz-request-payer" not in request.headers


def limited(
    server: Answering, monkeypatch: pytest.MonkeyPatch, *, answer: float, file: float
) -> Bucket:
    """The bucket the settings make of this server, asking once, with these limits in seconds."""
    monkeypatch.setattr("wowperf.lab.bucket.RETRIES", 0)
    monkeypatch.setattr("wowperf.lab.bucket.ANSWERED_WITHIN", timedelta(seconds=answer))
    monkeypatch.setattr("wowperf.lab.bucket.FILE_WITHIN", timedelta(seconds=file))
    return _s3_bucket({**NAMED, "WOWPERF_R2_ENDPOINT": server.endpoint}, allow_http=True)


FILES: dict[str, Callable[[Bucket, Path], object]] = {
    "send": lambda bucket, file: bucket.send({"v1/ours/a.parquet": file}),
    "fetch": lambda bucket, file: bucket.fetch({"v1/ours/a.parquet": file}),
}


@pytest.mark.parametrize("asked", list(FILES))
def test_a_file_may_take_longer_than_any_other_answer(
    server: Answering, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, asked: str
) -> None:
    bucket = limited(server, monkeypatch, answer=0.2, file=30)
    server.after, server.body = 1.0, b"" if asked == "send" else b"rows"
    local = tmp_path / "a.parquet"
    local.write_bytes(b"rows")

    FILES[asked](bucket, local)

    assert local.read_bytes() == b"rows"
    with pytest.raises(BucketUnreachable):
        bucket.read("v1/manifest.json")


@pytest.mark.parametrize("asked", [*ASKED, *FILES])
def test_a_server_that_never_answers_is_said_in_time(
    server: Answering, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, asked: str
) -> None:
    """A file has its own limit, which is met too."""
    small = asked in ASKED
    bucket = limited(
        server, monkeypatch, answer=0.2 if small else 60, file=60 if small else 0.2
    )
    server.after = None
    local = tmp_path / "a.parquet"
    local.write_bytes(b"rows")

    began = time.monotonic()
    with pytest.raises(BucketUnreachable, match="did not answer"):
        ASKED[asked](bucket) if small else FILES[asked](bucket, local)

    assert time.monotonic() - began < 20


def test_a_file_the_bucket_lacks_reads_as_none(tmp_path: Path) -> None:
    bucket = Bucket(LocalStore(str(tmp_path)))

    assert bucket.read("manifest.json") is None
    bucket.write("v1/manifest.json", b"{}")
    assert bucket.read("v1/manifest.json") == b"{}"
    assert (bucket.folders(), bucket.names("v1")) == (["v1"], ["v1/manifest.json"])


def test_files_are_sent_fetched_and_removed(tmp_path: Path) -> None:
    held, local, back = tmp_path / "held", tmp_path / "local", tmp_path / "back"
    for folder in (held, local, back):
        folder.mkdir()
    bucket = Bucket(LocalStore(str(held)))
    names = [f"v1/ours/{number}.parquet" for number in range(20)]
    for number, name in enumerate(names):
        (local / f"{number}").write_bytes(name.encode())

    bucket.send({name: local / f"{number}" for number, name in enumerate(names)})
    bucket.fetch({name: back / f"{number}" for number, name in enumerate(names)})

    assert [(back / f"{number}").read_text() for number in range(20)] == names
    bucket.remove(names[1:])
    bucket.remove([])
    assert bucket.names("v1") == names[:1]


def test_a_local_file_that_is_missing_is_not_blamed_on_the_bucket(tmp_path: Path) -> None:
    bucket = Bucket(LocalStore(str(tmp_path)))

    with pytest.raises(FileNotFoundError):
        bucket.send({"v1/ours/a.parquet": tmp_path / "missing.parquet"})


def test_a_file_gone_while_it_is_fetched_is_the_bucket_s_error(tmp_path: Path) -> None:
    bucket = Bucket(LocalStore(str(tmp_path)))

    with pytest.raises(BucketError, match="has just gone"):
        bucket.fetch({"v1/ours/a.parquet": tmp_path / "a.parquet"})


@pytest.mark.parametrize(("asked", "said"), [("send", "write a file"), ("fetch", "read a file")])
def test_a_refused_file_is_not_named(
    server: Answering, tmp_path: Path, asked: str, said: str
) -> None:
    server.status = 403
    local = tmp_path / "a.parquet"
    local.write_bytes(b"x")

    with pytest.raises(BucketError, match=said) as refused:
        getattr(server.bucket(), asked)({"v1/others/theirCode/deaths.parquet": local})

    assert "theirCode" not in str(refused.value)


@pytest.mark.parametrize("folder", [False, True], ids=["memory", "folder"])
def test_a_file_is_written_only_over_the_version_that_was_read(
    tmp_path: Path, folder: bool
) -> None:
    """The store in memory judges the condition as the bucket does, and the tests' folder as it."""
    store: ObjectStore = LocalStore(str(tmp_path)) if folder else MemoryStore()
    bucket = FolderBucket(store) if folder else Bucket(store)
    name = "v1/manifest.json"

    # Two writes of one size can share a store's own tag, so the version read is judged by content.
    turns = "v1/turns.json"
    for turn in range(50):
        bucket.write(turns, f"{turn:04d}-a".encode())
        read = bucket.read_tagged(turns)
        assert read is not None
        bucket.write(turns, f"{turn:04d}-b".encode())
        assert not bucket.write_over(turns, b"over the read", read[1])

    assert bucket.read_tagged(name) is None
    assert bucket.write_over(name, b"first", None)
    assert not bucket.write_over(name, b"another first", None)
    first = bucket.read_tagged(name)
    assert first is not None and first[0] == b"first"
    assert bucket.write_over(name, b"the second", first[1])
    assert not bucket.write_over(name, b"over the first", first[1])
    second = bucket.read_tagged(name)
    assert second is not None and second[0] == b"the second"
    bucket.remove([name])
    assert not bucket.write_over(name, b"over nothing", second[1])
    assert bucket.read(name) is None


def test_the_condition_is_the_bucket_s_to_judge(server: Answering) -> None:
    server.body = b"read"
    assert server.bucket().write_over("v1/manifest.json", b"{}", _tag_of(b"read"))
    # The content is read first and sent over under the store's own tag of that very read.
    read, over = server.seen
    assert (read.method, over.method) == ("GET", "PUT")
    assert (over.headers["if-match"], over.headers.get("if-none-match")) == ('"tag"', None)

    server.body = b"another"
    assert not server.bucket().write_over("v1/manifest.json", b"{}", _tag_of(b"read"))
    assert [request.method for request in server.seen[2:]] == ["GET"]

    server.status = 412
    server.body = b""
    assert not server.bucket().write_over("v1/manifest.json", b"{}", None)
    first = server.seen[-1]
    assert (first.method, first.headers["if-none-match"]) == ("PUT", "*")


def test_a_first_write_to_a_bucket_that_is_not_there_is_gone(server: Answering) -> None:
    server.status = 404

    with pytest.raises(FileGone):
        server.bucket().write_over("v1/manifest.json", b"{}", None)


def test_each_file_has_the_date_it_was_written(tmp_path: Path) -> None:
    bucket = Bucket(LocalStore(str(tmp_path)))
    bucket.write("v1/ours/a.parquet", b"rows")
    bucket.write("v10/b.parquet", b"another version's")

    [(name, written)] = bucket.dates("v1").items()

    assert name == "v1/ours/a.parquet"
    assert abs(written.timestamp() - (tmp_path / name).stat().st_mtime) < 1

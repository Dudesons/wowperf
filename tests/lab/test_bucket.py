# ABOUTME: Behaviour tests for the bucket: which settings name one, and how a refusal is said.
# ABOUTME: Its files in and out are held by the export's and the mirror's tests, over a folder.

from pathlib import Path

import pytest
from obstore.store import LocalStore

from wowperf.lab.bucket import SETTINGS, Bucket, BucketError, BucketUnreachable, open_bucket

NAMED = {name: f"value-of-{name}" for name in SETTINGS}


def test_no_setting_at_all_is_no_bucket() -> None:
    assert open_bucket({}) is None


def test_a_missing_setting_is_named_and_no_value_is_repeated() -> None:
    given = {name: value for name, value in NAMED.items() if name != "WOWPERF_R2_BUCKET"}

    with pytest.raises(BucketError) as refused:
        open_bucket(given)

    assert "lack WOWPERF_R2_BUCKET;" in str(refused.value)
    assert "value-of" not in str(refused.value)


def test_a_bucket_that_does_not_answer_is_told_apart_from_one_that_refuses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Port 9 discards: nothing listens there on a machine that runs these tests.
    monkeypatch.setattr("wowperf.lab.bucket.RETRIES", 0)
    settings = {**NAMED, "WOWPERF_R2_ENDPOINT": "https://127.0.0.1:9", "WOWPERF_R2_BUCKET": "lab"}
    bucket = open_bucket(settings)
    assert bucket is not None

    with pytest.raises(BucketUnreachable, match="did not answer") as refused:
        bucket.read("manifest.json")

    assert "value-of" not in str(refused.value)


def test_a_file_the_bucket_lacks_reads_as_none(tmp_path: Path) -> None:
    bucket = Bucket(LocalStore(str(tmp_path)))

    assert bucket.read("manifest.json") is None
    bucket.write("v1/manifest.json", b"{}")
    assert bucket.read("v1/manifest.json") == b"{}"
    assert (bucket.folders(), bucket.names("v1")) == (["v1"], ["v1/manifest.json"])


def test_a_file_gone_while_it_is_fetched_is_the_bucket_s_error(tmp_path: Path) -> None:
    bucket = Bucket(LocalStore(str(tmp_path)))

    with pytest.raises(BucketError, match="has just gone"):
        bucket.fetch({"v1/ours/a.parquet": tmp_path / "a.parquet"})

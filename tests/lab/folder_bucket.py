# ABOUTME: A folder that stands for the bucket, so that a test can look at its files and age them.
# ABOUTME: obstore's folder has no write on a condition: this one judges it as the bucket does.

import threading

import obstore
from obstore.exceptions import AlreadyExistsError, PreconditionError

from wowperf.lab.bucket import Bucket

_ONE_AT_A_TIME = threading.Lock()


class FolderBucket(Bucket):
    """The bucket's own calls over a folder, but for the write on a condition."""

    def _put_over(self, name: str, content: bytes, tag: str | None) -> None:
        with _ONE_AT_A_TIME:
            try:
                there = obstore.head(self._store, name)["e_tag"]
            except FileNotFoundError:
                there = None
            if tag is None and there is not None:
                raise AlreadyExistsError("there is one")
            if tag is not None and there is None:
                raise FileNotFoundError(name)
            if tag != there:
                raise PreconditionError("it is another version")
            obstore.put(self._store, name, content)

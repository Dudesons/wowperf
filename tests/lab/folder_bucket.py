# ABOUTME: A folder that stands for the bucket, so that a test can look at its files and age them.
# ABOUTME: obstore's folder has no write on a condition, and its own tag is no tag to judge by.

import hashlib
import threading

import obstore
from obstore.exceptions import AlreadyExistsError, PreconditionError

from wowperf.lab.bucket import Bucket

_ONE_AT_A_TIME = threading.Lock()


def _tag_of(content: bytes) -> str:
    """The tag of a file's content here: the MD5 of its bytes, quoted. A folder's own tag is its
    date and size, which two writes of one size can share, so it cannot be the tag a test judges."""
    return f'"{hashlib.md5(content, usedforsecurity=False).hexdigest()}"'


class FolderBucket(Bucket):
    """The bucket's own calls over a folder, but for the tag and the write on a condition. A
    folder's own tag is its date and size, which two writes of one size can share, so the tag read
    here is the MD5 of the content, and the write is judged on that same content."""

    def read_tagged(self, name: str) -> tuple[bytes, str] | None:
        content = self.read(name)
        return None if content is None else (content, _tag_of(content))

    def _put_over(self, name: str, content: bytes, tag: str | None) -> None:
        with _ONE_AT_A_TIME:
            try:
                there = bytes(obstore.get(self._store, name).bytes())
            except FileNotFoundError:
                there = None
            if there is None:
                if tag is not None:
                    raise FileNotFoundError(name)
            else:
                if tag is None:
                    raise AlreadyExistsError("there is one")
                if _tag_of(there) != tag:
                    raise PreconditionError("it is another version")
            obstore.put(self._store, name, content)

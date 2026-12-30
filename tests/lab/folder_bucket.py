# ABOUTME: A folder that stands for the bucket, so that a test can look at its files and age them.
# ABOUTME: obstore's folder has no write on a condition: this one judges the tag by the content.

import threading

import obstore
from obstore.exceptions import AlreadyExistsError, PreconditionError

from wowperf.lab.bucket import Bucket, _tag_of

_ONE_AT_A_TIME = threading.Lock()


class FolderBucket(Bucket):
    """The bucket's own calls over a folder, but for the write on a condition. A folder's own tag
    is its date and size, which two writes of one size can share, so the tag is the MD5 of the
    content, as the bucket's tag of a single put is."""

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

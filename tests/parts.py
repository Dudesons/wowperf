# ABOUTME: Cuts the suite into parts, so that the gate can run each on a machine of its own.
# ABOUTME: `pytest --part 2/3` runs the second of three; together they run every test once.

import hashlib
import re
from typing import NamedTuple


class Part(NamedTuple):
    number: int
    out_of: int

    def holds(self, node_id: str) -> bool:
        """Whether this part runs the test, told from its id alone: nothing is kept by hand, and
        every process of a run says the same. By test and not by file, since a few files hold
        most of the work."""
        digest = hashlib.sha256(node_id.encode("utf-8")).digest()
        return int.from_bytes(digest[:8]) % self.out_of == self.number - 1


def part(said: str) -> Part:
    """The part `said` names, such as `2/3`."""
    found = re.fullmatch(r"(\d+)/(\d+)", said)
    if found is None or not 1 <= int(found[1]) <= int(found[2]):
        raise ValueError(f"{said!r} is no part: 1/3 is the first of three")
    return Part(int(found[1]), int(found[2]))

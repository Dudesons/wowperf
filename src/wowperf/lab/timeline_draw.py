# ABOUTME: The damage timeline's shapes: stepped areas, the kills' line, the scale, the names' rows.
# ABOUTME: Pure geometry: seconds and damage in, SVG paths and percentages out.

from collections.abc import Sequence
from itertools import count
from typing import NamedTuple

UNIT = 1_000
"""An area is drawn in thousands of damage a second, whole: finer is under a pixel."""

STEPS = (10_000, 20_000, 25_000, 50_000)
"""What one line of the scale can be worth, times any power of ten."""

LINES = 4
"""How many lines the scale has at most, the ground apart."""

HEADROOM = 1.04
"""How far the drawing goes above its highest second."""

FINEST = 400
"""A second under this part of the drawing's height is left out: it is under a pixel tall."""

LANE_PIXELS = 850
"""How wide a row's band is on a desktop screen, the whole fight shown."""

LETTER_PIXELS = 6.8
"""How wide a letter of a name is there, at most."""

EDGE_PIXELS = 16
"""And what is left on either side of a name."""

NAME_HEIGHT = 18
"""How tall a row of names is, in pixels."""


def place(second: float, seconds: int) -> str:
    """A moment, in percent of the axis."""
    return f"{100 * second / seconds:.3f}"


def scale_of(top: float) -> tuple[float, tuple[int, ...]]:
    """The height of a drawing whose highest second is `top`, and the lines of its scale."""
    step = next(
        each * 10 ** power for power in count() for each in STEPS
        if top <= each * 10 ** power * LINES
    )
    height = max(top, 1.0) * HEADROOM
    return height, tuple(range(0, int(height) + 1, step))


def area(values: Sequence[float], base: Sequence[float], height: float) -> str:
    """The stepped area of one source, a second wide each step, standing on `base`."""
    least = height / FINEST
    path = []
    start = 0
    while start < len(values):
        if values[start] < least:
            start += 1
            continue
        end = start
        while end < len(values) and values[end] >= least:
            end += 1
        grounds = [round(each / UNIT) for each in base[start:end]]
        tops = [
            round((low + each) / UNIT)
            for low, each in zip(base[start:end], values[start:end], strict=True)
        ]
        up = "".join(f"V{top}H{start + at + 1}" for at, top in enumerate(tops))
        down = "".join(f"V{grounds[at]}H{start + at}" for at in reversed(range(end - start)))
        path.append(f"M{start} {grounds[0]}{up}{down}z")
        start = end
    return "".join(path)


def flat(values: Sequence[float], height: float) -> str:
    """The stepped area of a series alone, standing on the ground, written shorter for it."""
    least = height / FINEST
    path = []
    is_down = True
    for second, value in enumerate(values):
        if value < least:
            if not is_down:
                path.append("V0z")
            is_down = True
            continue
        if is_down:
            path.append(f"M{second} 0")
        path.append(f"V{round(value / UNIT)}H{second + 1}")
        is_down = False
    return "".join(path) + ("" if is_down else "V0z")


def line(values: Sequence[float], pulls: Sequence[int]) -> str:
    """The stepped line of a mean, as far as enough pulls make one."""
    path = []
    for second, (value, there) in enumerate(zip(values, pulls, strict=True)):
        if not there:
            break
        path.append(f"{'L' if second else 'M'}{second} {round(value / UNIT)}H{second + 1}")
    return "".join(path)


class Placed(NamedTuple):
    """Where a name goes: its side of the moment, and its row."""

    is_flipped: bool
    row: int


def stack(moments: Sequence[tuple[float, str]], seconds: int) -> list[Placed]:
    """The row of each name, in the order given, which is time's: the first where it fits after
    those before it. A name with no room on the right of its moment goes on its left."""
    ends: list[float] = []
    found = []
    for at, name in moments:
        wide = (len(name) * LETTER_PIXELS + EDGE_PIXELS) * seconds / LANE_PIXELS
        is_flipped = at + wide > seconds
        low = at - wide if is_flipped else at
        row = next((index for index, end in enumerate(ends) if end <= low), len(ends))
        ends[row:row + 1] = [low + wide]
        found.append(Placed(is_flipped, row))
    return found


def rows_height(placed: Sequence[Placed]) -> int:
    return NAME_HEIGHT * (max((each.row for each in placed), default=0) + 1)

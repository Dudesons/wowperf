# ABOUTME: How well a colour of the common base reads on a ground, in the light theme or the dark.
# ABOUTME: Shared by the tests of the core's sheet and of the lab's, which draw on one palette.

import re

READS_AT = 4.5
"""The contrast small text needs, to 1, as WCAG 2 sets it."""


def luminance(colour: str) -> float:
    """The relative luminance of a colour, as WCAG 2 defines it."""
    parts = [int(colour[at:at + 2], 16) / 255 for at in (1, 3, 5)]
    red, green, blue = (
        part / 12.92 if part <= 0.03928 else ((part + 0.055) / 1.055) ** 2.4 for part in parts
    )
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(ink: str, ground: str) -> float:
    levels = sorted((luminance(ink), luminance(ground)), reverse=True)
    return (levels[0] + 0.05) / (levels[1] + 0.05)


def drawn(value: str, sheet: str, theme_index: int) -> str:
    """The colour a value draws in one theme, 0 the light and 1 the dark, a variable read from
    where the sheet declares it."""
    pair = re.fullmatch(r"light-dark\((.+),\s*(.+)\)", value)
    if pair is not None:
        return drawn(pair.group(theme_index + 1), sheet, theme_index)
    name = re.fullmatch(r"var\((--[\w-]+)\)", value)
    if name is None:
        return value
    declared = re.search(rf"{name.group(1)}:\s*([^;}}]+)", sheet)
    assert declared is not None, name.group(1)
    return drawn(declared.group(1), sheet, theme_index)

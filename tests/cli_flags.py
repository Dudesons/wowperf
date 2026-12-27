# ABOUTME: Reads the flags and the commands the CLI really offers, from its own --help and its
# ABOUTME: command tree, for the tests that hold a document's flags to the code.
import re

import typer
from typer.testing import CliRunner

from tests.test_cli import plain
from wowperf.cli import app

FLAG = re.compile(r"--[a-z][a-z-]+")


def offered_flags(command: str) -> set[str]:
    """Real options only, from the command's own Options block.

    Typer renders a command's docstring above its Options block, and a
    docstring can talk *about* a flag while explaining the command does not
    have it -- `progression --help` names `--player` in exactly that sentence.
    Scanning the whole rendered help would count that mention as an offer;
    the Options block never does, so it is the only part read here.
    """
    help_text = plain(CliRunner().invoke(app, [*command.split(), "--help"]).output)
    _, _, options_block = help_text.partition("Options")
    assert options_block, f"{command} --help printed no Options block"
    return set(FLAG.findall(options_block)) - {"--help"}


def offered_commands() -> set[str]:
    """Every command a person can type after `wowperf`, a group's own spelled `lab night`."""

    def walk(command: object, prefix: str) -> set[str]:
        # A group is told by the commands it holds, not by its class: Typer carries its own
        # copy of Click, so no class of ours to test against is the one it builds.
        children = getattr(command, "commands", None)
        if children is None:
            return {prefix.strip()}
        names: set[str] = set()
        for name, child in children.items():
            names |= walk(child, f"{prefix} {name}")
        return names

    return walk(typer.main.get_command(app), "")

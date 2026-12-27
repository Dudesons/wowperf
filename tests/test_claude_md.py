# ABOUTME: Holds the tables of commands in CLAUDE.md and in the lab's rule to the CLI: every
# ABOUTME: command has a row, and a row names the flags its command offers, no more and no fewer.
import re
from pathlib import Path

import pytest

from tests.cli_flags import FLAG, offered_commands, offered_flags

REPO_ROOT = Path(__file__).resolve().parents[1]
CLAUDE_MD = REPO_ROOT / "CLAUDE.md"
LAB_RULE = REPO_ROOT / ".claude" / "rules" / "lab.md"
LAB_FOLDERS = ("src/wowperf/lab", "tests/lab", "data/lab")

# A row of a table of commands: `uv run wowperf <command> ...` in its first cell.
ROW = re.compile(r"^\| `uv run wowperf (?P<usage>[^`]+)` \| (?P<role>.+) \|$")


def command_rows(document: Path) -> dict[str, list[tuple[str, str]]]:
    """Each command's rows in a document's table, as (usage, role); `lab load` has two."""
    rows: dict[str, list[tuple[str, str]]] = {}
    commands = offered_commands()
    for line in document.read_text(encoding="utf-8").splitlines():
        match = ROW.match(line)
        if not match:
            continue
        usage = match.group("usage")
        words = usage.split(" ")
        name = " ".join(words[:2]) if " ".join(words[:2]) in commands else words[0]
        rows.setdefault(name, []).append((usage, match.group("role")))
    return rows


def flags_of(cells: list[str]) -> set[str]:
    return {flag for cell in cells for flag in FLAG.findall(cell)}


def test_the_cli_has_commands_at_two_levels() -> None:
    # Guards the walk itself: a tree this test cannot read would make the next one pass on nothing.
    commands = offered_commands()
    assert {"analyze", "lab night"} <= commands
    assert "lab" not in commands


def test_every_command_of_the_cli_has_a_row_and_every_row_a_command() -> None:
    assert set(command_rows(CLAUDE_MD)) == offered_commands()


@pytest.mark.parametrize("command", sorted(offered_commands()))
def test_a_row_s_usage_names_the_flags_its_command_offers(command: str) -> None:
    offered = offered_flags(command)
    assert offered, f"{command}'s help names no flags at all, so this test proves nothing"
    usages = [usage for usage, _ in command_rows(CLAUDE_MD)[command]]
    assert flags_of(usages) == offered


@pytest.mark.parametrize("command", sorted(offered_commands()))
def test_a_row_s_sentence_names_no_flag_its_command_lacks(command: str) -> None:
    roles = [role for _, role in command_rows(CLAUDE_MD)[command]]
    assert flags_of(roles) <= offered_flags(command)


def test_the_lab_s_rule_has_a_row_for_every_command_of_the_lab_and_no_other() -> None:
    lab = {command for command in offered_commands() if command.startswith("lab ")}
    assert lab
    assert set(command_rows(LAB_RULE)) == lab


@pytest.mark.parametrize(
    "command", sorted(command for command in offered_commands() if command.startswith("lab "))
)
def test_the_lab_s_rule_names_the_flags_its_command_offers(command: str) -> None:
    rows = command_rows(LAB_RULE)[command]
    offered = offered_flags(command)
    assert flags_of([usage for usage, _ in rows]) == offered
    assert flags_of([role for _, role in rows]) <= offered


def test_the_lab_s_rule_is_scoped_to_the_lab_s_three_folders() -> None:
    # Without its `paths`, Claude Code loads a rule at launch, with CLAUDE.md, and the lab's
    # detail is back in every session. A folder that is gone would scope it to nothing.
    text = LAB_RULE.read_text(encoding="utf-8")
    assert text.startswith("---\n")
    head = text.split("---\n")[1]
    assert head.splitlines() == ["paths:", *(f'  - "{folder}/**/*"' for folder in LAB_FOLDERS)]
    assert all((REPO_ROOT / folder).is_dir() for folder in LAB_FOLDERS)


def test_claude_md_names_the_lab_s_rule() -> None:
    assert "`.claude/rules/lab.md`" in CLAUDE_MD.read_text(encoding="utf-8")

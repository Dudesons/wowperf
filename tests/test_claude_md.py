# ABOUTME: Holds the tables of commands in CLAUDE.md and in the lab's rule to the CLI, each rule
# ABOUTME: to the files it is read with, and CLAUDE.md to its byte budget and to naming each rule.
import re
from pathlib import Path

import pytest

from tests.cli_flags import FLAG, offered_commands, offered_flags

REPO_ROOT = Path(__file__).resolve().parents[1]
CLAUDE_MD = REPO_ROOT / "CLAUDE.md"
RULES = REPO_ROOT / ".claude" / "rules"
LAB_RULE = RULES / "lab.md"

# Every session loads CLAUDE.md whole. A passage only some of them need goes in a rule or a skill.
CLAUDE_MD_BUDGET = 24_000

# The files each rule is read with: Claude Code loads it when one of them is opened.
RULE_PATHS = {
    "ci.md": (".github/workflows/*", "tests/parts.py", "tests/conftest.py"),
    "code.md": ("src/**/*", "tests/**/*"),
    "core.md": (
        "src/wowperf/cli.py", "src/wowperf/domain/**/*", "src/wowperf/adapters/**/*",
        "tests/domain/**/*", "tests/adapters/**/*", "data/*.toml",
    ),
    "keys.md": (
        "src/wowperf/keys/**/*", "src/wowperf/storage/**/*", "tests/keys/**/*",
        "tests/storage/**/*",
    ),
    "lab.md": (
        "src/wowperf/lab/**/*", "src/wowperf/storage/**/*", "tests/lab/**/*", "data/lab/**/*",
    ),
}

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


def test_the_rules_are_those_this_file_knows() -> None:
    assert {path.name for path in RULES.glob("*.md")} == set(RULE_PATHS)


@pytest.mark.parametrize("name", sorted(RULE_PATHS))
def test_a_rule_is_scoped_to_files_that_exist(name: str) -> None:
    # Without its `paths`, Claude Code loads a rule at launch, with CLAUDE.md, and its detail is
    # back in every session. A path that is gone would scope it to nothing.
    text = (RULES / name).read_text(encoding="utf-8")
    assert text.startswith("---\n")
    head = text.split("---\n")[1]
    assert head.splitlines() == ["paths:", *(f'  - "{path}"' for path in RULE_PATHS[name])]
    assert [path for path in RULE_PATHS[name] if not any(REPO_ROOT.glob(path))] == []


@pytest.mark.parametrize("name", sorted(RULE_PATHS))
def test_claude_md_names_each_rule(name: str) -> None:
    # Whether a subagent loads a rule by itself is not documented: the root file has to name it.
    assert f"`.claude/rules/{name}`" in CLAUDE_MD.read_text(encoding="utf-8")


def test_claude_md_stays_within_its_budget() -> None:
    assert len(CLAUDE_MD.read_text(encoding="utf-8").encode("utf-8")) < CLAUDE_MD_BUDGET

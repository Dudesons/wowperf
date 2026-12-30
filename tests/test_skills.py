# ABOUTME: The skills make mechanical claims about the code; these keep the two in step.
# ABOUTME: A reference that has quietly drifted from the code is worse than no reference.

import json
import re
from pathlib import Path

import pytest

from tests.cli_flags import FLAG, offered_commands, offered_flags
from tests.lab.contact_nights import rich_contacts
from tests.lab.life_nights import hurt, steady
from tests.lab.rows import ENCOUNTER
from tests.lab.test_night_measures import NIGHTS, our_nights, their_kills
from tests.lab.test_player_moves import a_full_page
from wowperf.cli import DEFAULT_LAB_DIR
from wowperf.domain.findings import Finding
from wowperf.domain.report.character_figures import CharacterFigure
from wowperf.domain.report.character_opening import parse_character_note
from wowperf.domain.report.figures import Figure
from wowperf.domain.report.model import ReferenceRecord
from wowperf.domain.report.opening import parse_run_note
from wowperf.lab.base_measures import death_key
from wowperf.lab.boss_rules import NO_BOSS_RULES, BossRules, load_boss_rules
from wowperf.lab.contacts_model import build_contacts
from wowperf.lab.cooldown_moments import covered_key
from wowperf.lab.cooldown_plan import PLANS, plan_path
from wowperf.lab.measures import MeasuredAbility, NightMeasures
from wowperf.lab.night import NOTES
from wowperf.lab.night_measures import as_json, read_night_measures
from wowperf.lab.notes import NoteStatus, check_figures, note_path, read_note
from wowperf.lab.peaks import peak_key
from wowperf.lab.plan_lines import plan_key
from wowperf.lab.player_measures import Footing
from wowperf.lab.player_model import as_json as player_json
from wowperf.lab.player_moves import read_moves
from wowperf.lab.player_notes import GRAMMAR as PLAYER_GRAMMAR
from wowperf.lab.player_notes import check_figures as check_player_figures
from wowperf.lab.player_notes import player_note_path
from wowperf.lab.store import connect

REPO_ROOT = Path(__file__).resolve().parents[1]
WCL_API_SKILL = REPO_ROOT / ".claude" / "skills" / "wcl-api" / "SKILL.md"
WCL_API_REFERENCES = WCL_API_SKILL.parent / "references"
QUERIES = REPO_ROOT / "src" / "wowperf" / "adapters" / "wcl" / "queries.py"
ANALYZING_SKILL = REPO_ROOT / ".claude" / "skills" / "analyzing-a-run" / "SKILL.md"
MPLUS_SKILL = REPO_ROOT / ".claude" / "skills" / "mplus-analysis" / "SKILL.md"
NOTE_SKILL = REPO_ROOT / ".claude" / "skills" / "drafting-a-lab-note" / "SKILL.md"
COACHING_SKILL = REPO_ROOT / ".claude" / "skills" / "coaching-staff" / "SKILL.md"
LAB_PAGES = REPO_ROOT / "src" / "wowperf" / "lab" / "pages"
PLAYER_NOTE_SKILL = REPO_ROOT / ".claude" / "skills" / "drafting-a-player-note" / "SKILL.md"

FIELD_ROW = re.compile(
    r"^\|\s*`(?P<field>[^`]+)`\s*\|[^|]*\|\s*(?P<verified>\d{4}-\d{2}-\d{2})\s*\|"
    r"\s*(?P<used>yes|no)\s*\|"
)

# A row of the API skill's index: a section's title, then the reference file that holds it.
INDEX_ROW = re.compile(r"^\| (?P<title>.+) \| `references/(?P<file>[a-z-]+\.md)` \|$")

# The skill documents five commands, one section each. Checking the
# whole file against one command's `--help` only ever worked for `analyze`
# by coincidence -- `raid`'s flags happen to be a subset of `analyze`'s -- and
# stopped working the moment `progression` added flags (`--boss`,
# `--difficulty`) that are not. Each command's own section is checked against
# its own `--help` instead, so a further command means one more entry here
# rather than a moved boundary.
COMMANDS = ("analyze", "raid", "progression", "night", "character")

# Flags a section names while talking about a sibling command rather than its
# own -- "the same shapes `analyze` offers, minus `--note`", or the
# `wowperf raid --fight N` that `progression` sends a reader to for one
# attempt's anatomy. A regex can't tell either from an offer, so these are
# carved out of "does this flag exist" and checked the other way in the same
# test: that the command's own Options block really doesn't have them.
EXPLICITLY_UNSUPPORTED: dict[str, frozenset[str]] = {
    "raid": frozenset({"--throughput-ceiling", "--note"}),
    "progression": frozenset({
        "--player", "--all-players", "--no-compare", "--note", "--fight",
    }),
    "night": frozenset({
        "--player", "--all-players", "--note", "--fight",
    }),
    "character": frozenset({
        "--player", "--all-players", "--no-compare", "--fight", "--throughput-ceiling",
    }),
}


def _section_text(command: str) -> str:
    """The paragraph(s) of `ANALYZING_SKILL` that document one command's flags.

    `analyze`'s own text is everything before its younger siblings' first
    heading, plus "When it goes wrong" -- which sits after all of them in the
    file but is about a Mythic+ run that never completed, `analyze`'s own
    failure mode, not any sibling's.
    """
    text = ANALYZING_SKILL.read_text(encoding="utf-8")
    if command == "analyze":
        head = text.split("## The `raid` command")[0]
        trouble = "## When it goes wrong" + text.split("## When it goes wrong")[1]
        return head + trouble
    if command == "raid":
        return text.split("## The `raid` command")[1].split("## The `progression` command")[0]
    if command == "progression":
        return text.split("## The `progression` command")[1].split("## The `night` command")[0]
    if command == "night":
        return text.split("## The `night` command")[1].split("## The `character` command")[0]
    if command == "character":
        return text.split("## The `character` command")[1].split("## When it goes wrong")[0]
    raise ValueError(f"no section known for {command!r}")


def field_rows() -> list[tuple[str, str]]:
    """(field name, "yes" or "no") for every row of the skill's field table."""
    rows = []
    for line in WCL_API_SKILL.read_text(encoding="utf-8").splitlines():
        match = FIELD_ROW.match(line.strip())
        if match:
            rows.append((match.group("field"), match.group("used")))
    return rows


def test_the_field_table_is_not_empty() -> None:
    # Guards the parser itself: a table this test cannot read would make every
    # assertion below pass vacuously.
    assert len(field_rows()) >= 20


def test_every_field_the_table_says_we_query_is_in_the_queries() -> None:
    queries = QUERIES.read_text(encoding="utf-8")
    missing = [field for field, used in field_rows() if used == "yes" and field not in queries]
    assert missing == [], f"documented as queried but absent from queries.py: {missing}"


def test_every_field_the_table_says_we_do_not_query_is_absent() -> None:
    queries = QUERIES.read_text(encoding="utf-8")
    present = [field for field, used in field_rows() if used == "no" and field in queries]
    assert present == [], f"documented as unused but present in queries.py: {present}"


def test_the_index_names_every_section_of_the_reference_files_and_no_other() -> None:
    # A comment in the code cites the skill and a section's title. The index is what leads
    # from there to the file that holds it, so a title it lacks is a citation to nowhere.
    indexed = {
        (match.group("file"), match.group("title"))
        for line in WCL_API_SKILL.read_text(encoding="utf-8").splitlines()
        if (match := INDEX_ROW.match(line))
    }
    held = {
        (path.name, line.removeprefix("## "))
        for path in sorted(WCL_API_REFERENCES.glob("*.md"))
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith("## ")
    }
    assert held, "the skill has no reference section, so this proves nothing"
    assert sorted(held - indexed) == []
    assert sorted(indexed - held) == []


def test_the_api_skill_stays_short_enough_to_be_read_whole() -> None:
    # The skills' standard advises under 500 lines; a measurement goes in a reference file.
    assert len(WCL_API_SKILL.read_text(encoding="utf-8").splitlines()) < 500


@pytest.mark.parametrize("command", COMMANDS)
def test_every_flag_the_workflow_tells_you_to_type_exists(command: str) -> None:
    # Asserted against the command's own help rather than against cli.py's text:
    # typer infers `--player` and `--note` from their parameter names, so
    # neither string appears in the source at all.
    offered = offered_flags(command)
    unsupported = EXPLICITLY_UNSUPPORTED.get(command, frozenset())

    # The flip side of the carve-out below: a flag the skill says this command
    # does *not* offer must actually be missing from its Options block, or
    # that sentence is the one that has drifted.
    wrongly_offered = sorted(unsupported & offered)
    assert wrongly_offered == [], (
        f"the skill says {command} does not offer {wrongly_offered}, but it does"
    )

    flags = set(FLAG.findall(_section_text(command))) - unsupported
    assert flags, f"{command}'s section names no flags at all, so this test proves nothing"
    missing = sorted(flag for flag in flags if flag not in offered)
    assert missing == [], f"named in the skill but absent from {command}: {missing}"


@pytest.mark.parametrize("command", COMMANDS)
def test_every_flag_the_command_offers_is_named_in_the_workflow(command: str) -> None:
    # The reverse of the test above. A flag the command has and the workflow never
    # mentions is a feature nobody following the workflow can reach.
    offered = offered_flags(command)
    assert offered, f"{command}'s help names no flags at all, so this test proves nothing"
    named = set(FLAG.findall(_section_text(command)))
    missing = sorted(offered - named)
    assert missing == [], f"offered by {command} but never named in the skill: {missing}"


def test_the_template_the_workflow_tells_you_to_copy_is_one_the_repository_ships() -> None:
    # The workflow opens by sending a reader to copy a template into place. A
    # rename that misses the skill sends them to a file that is not there, and
    # the failure surfaces as "no credentials" rather than as a missing file.
    workflow = ANALYZING_SKILL.read_text(encoding="utf-8")
    templates = set(re.findall(r"`([\w.-]+\.example)`", workflow))
    assert templates, "the workflow names no template to copy, so setup is undocumented"
    missing = sorted(name for name in templates if not (REPO_ROOT / name).is_file())
    assert missing == [], f"named in the workflow but not shipped: {missing}"


def paragraph_naming(marker: str) -> str:
    """The one paragraph of the interpretation skill that contains `marker`.

    Scoped to a paragraph rather than searched over the whole file: the skill
    names `player_slug` in two unrelated places, so "the string appears
    somewhere" would pass without either enumeration mentioning it.
    """
    blocks = [
        block for block in MPLUS_SKILL.read_text(encoding="utf-8").split("\n\n") if marker in block
    ]
    assert len(blocks) == 1, f"{marker!r} appears in {len(blocks)} paragraphs, not one"
    return blocks[0]


def test_every_field_a_finding_carries_is_enumerated_by_the_interpretation_skill() -> None:
    # "Reading the file" enumerates a finding's fields for a reader who will never
    # open the model. A field the findings JSON emits and that enumeration never
    # names is one the note's writer cannot know is there to be read.
    enumeration = paragraph_naming("the findings themselves")
    missing = [name for name in Finding.model_fields if f"`{name}`" not in enumeration]
    assert missing == [], f"carried by every finding but never enumerated: {missing}"


def test_every_field_a_reference_carries_is_enumerated_by_the_interpretation_skill() -> None:
    # The same guard over `comparison.references`, whose emitted keys
    # `tests/test_cli.py` holds equal to `ReferenceRecord.model_fields`.
    enumeration = paragraph_naming("`comparison.references` lists")
    missing = [name for name in ReferenceRecord.model_fields if f"`{name}`" not in enumeration]
    assert missing == [], f"carried by every reference but never enumerated: {missing}"


def the_run_note_s_section() -> str:
    """What the workflow says of a run's note, from its heading to the next command's."""
    return _section_text("analyze").split("\n## The note\n")[1].split("\n## ")[0]


def test_the_note_the_workflow_gives_as_an_example_is_one_analyze_takes() -> None:
    [example] = re.findall(r"```toml\n(.*?)```", the_run_note_s_section(), re.S)

    note = parse_run_note("example.toml", example)

    assert note.status is NoteStatus.DRAFT
    assert [point.measure is None for point in note.work] == [False, True]


def test_every_figure_the_example_names_is_of_a_family_the_workflow_lists() -> None:
    section = the_run_note_s_section()
    [example] = re.findall(r"```toml\n(.*?)```", section, re.S)
    listed = {
        re.escape(key).replace(re.escape("<ability id>"), r"\d+").replace(
            re.escape("<finding id>"), r"[a-z0-9_.]+"
        )
        for row in re.findall(r"^\| (`[^|]+) \|", section, re.M)
        for key in re.findall(r"`([^`]+)`", row)
    }
    named = set(re.findall(r"\{([a-z0-9_.]+)(?::median)?\}", example)) | set(
        re.findall(r'^measure = "([^"]+)"$', example, re.M)
    )

    assert len(listed) == 9
    assert named, "the example names no figure, so this proves nothing"
    assert sorted(
        key for key in named if not any(re.fullmatch(family, key) for family in listed)
    ) == []


def test_every_field_a_figure_carries_is_named_where_the_workflow_describes_one() -> None:
    [paragraph] = [
        block
        for block in the_run_note_s_section().split("\n\n")
        if "**What a note may name**" in block
    ]
    # What a figure's dump leaves out is the page's and never reaches the findings
    # file, so the workflow has nothing to say of it.
    written = [name for name, field in Figure.model_fields.items() if not field.exclude]
    assert "ours" in written and "strip" not in written
    missing = [name for name in written if f"`{name}`" not in paragraph]
    assert missing == [], f"carried by every figure but never named: {missing}"


def test_the_note_the_workflow_gives_for_a_character_is_one_character_takes() -> None:
    [example] = re.findall(r"```toml\n(.*?)```", _section_text("character"), re.S)

    note = parse_character_note("example.toml", example)

    assert note.status is NoteStatus.DRAFT
    assert [point.measure is None for point in note.work] == [False, True]


def test_every_figure_the_character_s_example_names_is_of_a_family_the_workflow_lists() -> None:
    section = _section_text("character")
    [example] = re.findall(r"```toml\n(.*?)```", section, re.S)
    listed = {
        re.escape(key).replace(re.escape("<ability id>"), r"\d+")
        for row in re.findall(r"^\| (`[^|]+) \|", section, re.M)
        for key in re.findall(r"`([^`]+)`", row)
    }
    named = set(re.findall(r"\{([a-z0-9_.]+)(?::gap)?\}", example)) | set(
        re.findall(r'^measure = "([^"]+)"$', example, re.M)
    )

    assert len(listed) == 7
    assert named, "the example names no figure, so this proves nothing"
    assert sorted(
        key for key in named if not any(re.fullmatch(family, key) for family in listed)
    ) == []


def test_every_field_a_character_s_figure_carries_is_named_where_the_workflow_describes_one(
) -> None:
    [paragraph] = [
        block
        for block in _section_text("character").split("\n\n")
        if "**What a character's note may name**" in block
    ]
    missing = [name for name in CharacterFigure.model_fields if f"`{name}`" not in paragraph]
    assert missing == [], f"carried by every figure but never named: {missing}"


def night_measures(
    tmp_path: Path, asked: tuple[str, ...] = (), rules: BossRules = NO_BOSS_RULES
) -> NightMeasures:
    """A lab night's measures, with two nights before it and kills near it, on a boss hurt as
    much as its health says: it is at 50 % on the first night, and one lower on each."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        our_nights(con)
        for index, code in enumerate(NIGHTS):
            for fight_id in (1, 2):
                hurt(con, fight_id, steady(50 + index), code)
        their_kills(con)
        return read_night_measures(con, "n4", ENCOUNTER, "Ula'tek", 5, asked, rules)
    finally:
        con.close()


def test_the_note_the_skill_gives_as_an_example_is_one_the_lab_takes(tmp_path: Path) -> None:
    [example] = re.findall(r"```toml\n(.*?)```", NOTE_SKILL.read_text(encoding="utf-8"), re.S)
    path = tmp_path / "example.toml"
    path.write_text(example, encoding="utf-8")

    note = read_note(path)

    assert note is not None and note.status is NoteStatus.DRAFT
    assert [point.measure is None for point in note.work] == [False, True]
    readings = {reading.key: reading for reading in night_measures(tmp_path).readings}
    check_figures(path, note, readings)


def test_the_note_skill_names_every_field_of_the_measures_file(tmp_path: Path) -> None:
    text = NOTE_SKILL.read_text(encoding="utf-8")
    # The shipped rules have a mechanic read these pulls, and none of them was loaded by it.
    lines = build_contacts(rich_contacts()).rows
    written = json.loads(as_json(night_measures(tmp_path, rules=load_boss_rules()), lines))

    assert written["unread"]
    fields = {
        *written,
        *(field for measure in written["measures"] for field in measure),
        *(field for entry in written["unread"] for field in entry),
    }
    assert sorted(field for field in fields if f"`{field}`" not in text) == []
    # A contact's fields share names with others: its own section must explain each.
    section = text.split("\n## Hit too often, or not surviving the hit\n")[1].split("\n## ")[0]
    befores = [entry["before"] for entry in written["contacts"] if entry["before"]]
    contact_fields = {
        *(field for entry in written["contacts"] for field in entry),
        *(field for before in befores for field in before),
        *(field for before in befores for each in before["abilities"] for field in each),
    }
    assert sorted(field for field in contact_fields if f"`{field}`" not in section) == []


def test_the_note_skill_names_every_measure_any_boss_has(tmp_path: Path) -> None:
    text = NOTE_SKILL.read_text(encoding="utf-8")
    # No death is frequent enough here to be measured on its own, so one is asked for.
    measures = night_measures(tmp_path, asked=("death.2.900",))
    keys = {reading.key for reading in measures.readings}
    # A boss that names no phase keys a death by its ability alone.
    # A peak's key is its deaths', with `ready` for `death`.
    unphased = MeasuredAbility(
        key=death_key(None, 900), ability_id=900, name=None, phase_id=None, phase=None
    )
    keys |= {unphased.key, *(peak_key(each) for each in (*measures.abilities, unphased))}
    # Nobody here has a raid cooldown to press.
    keys |= {covered_key(2), covered_key(None)}
    # Nor a plan to follow. A line's own measure is named by who wrote the plan.
    keys |= {plan_key(2), plan_key(None), plan_key("<name>")}
    keys = {re.sub(r"\.2\b", ".N", key).replace("900", "<ability id>") for key in keys}

    assert len(keys) == 16
    assert sorted(key for key in keys if f"| `{key}` |" not in text) == []


def test_the_note_skill_s_command_and_paths_are_the_lab_s() -> None:
    text = NOTE_SKILL.read_text(encoding="utf-8")

    assert "uv run wowperf lab night <url>" in text
    assert set(FLAG.findall(text)) == {"--boss", "--source"} <= offered_flags("lab night")
    note = note_path(DEFAULT_LAB_DIR / NOTES, "<code>", 0).as_posix()
    assert f"`{note.replace('-0.', '-<encounter>.')}`" in text
    assert "uv run wowperf lab plan <url>" in text
    assert "--boss" in offered_flags("lab plan")
    plan = plan_path(DEFAULT_LAB_DIR / PLANS, "<code>", 0).as_posix()
    assert f"`{plan.replace('-0.', '-<encounter>.')}`" in text
    planning = text.split("## The plan of raid cooldowns")[1].split("\n## ")[0]
    said = " ".join(planning.split())
    assert "`--boss ID`" in said
    assert 'Set `status = "draft"` in the copy before you change anything in it' in said


def test_the_note_the_player_skill_gives_as_an_example_is_one_the_lab_takes(
    tmp_path: Path,
) -> None:
    text = PLAYER_NOTE_SKILL.read_text(encoding="utf-8")
    [example] = re.findall(r"```toml\n(.*?)```", text, re.S)
    path = tmp_path / "example.toml"
    path.write_text(example, encoding="utf-8")

    note = read_note(path, PLAYER_GRAMMAR)

    assert note is not None and note.status is NoteStatus.DRAFT
    assert [point.measure is None for point in note.work] == [False, True]
    check_player_figures(path, note, read_moves(a_full_page()).figures)


def test_the_player_note_skill_names_every_field_of_the_measures_file() -> None:
    text = PLAYER_NOTE_SKILL.read_text(encoding="utf-8")
    page = a_full_page()
    written = json.loads(player_json(page, read_moves(page).figures))
    sides = [
        each[side] for each in written["measures"]
        for side in ("peers", "raid", "kills") if each.get(side)
    ]

    assert {frozenset(side) for side in sides} >= {
        frozenset({"text", "count"}), frozenset({"median", "low_half", "high_half", "count"})
    }
    fields = {
        *written, *written["peers"], *(field for night in written["nights"] for field in night),
        *(field for each in written["measures"] for field in each),
        *(field for side in sides for field in side),
    }
    assert sorted(field for field in fields if f"`{field}`" not in text) == []
    assert [value.value for value in Footing if f"`{value.value}`" not in text] == []
    assert [side for side in PLAYER_GRAMMAR.sides if f":{side}}}`" not in text] == []


def test_the_player_note_skill_names_every_measure_a_page_has() -> None:
    text = PLAYER_NOTE_SKILL.read_text(encoding="utf-8")
    listed = {
        re.escape(key).replace(r"\.N", r"\.\d").replace("<spell\\ id>", r"\d+")
        .replace("<enemy\\ id>", r"(\d+|rest)").replace("<ability\\ id>", r"\d+")
        for key in re.findall(r"^\| `([^`]+)` \|", text, re.M)
    }
    keys = set(read_moves(a_full_page()).figures)

    assert len(listed) == 19
    assert sorted(
        key for key in keys if not any(re.fullmatch(family, key) for family in listed)
    ) == []
    assert sorted(
        family for family in listed if not any(re.fullmatch(family, key) for key in keys)
    ) == []


def test_the_player_note_skill_s_command_and_paths_are_the_lab_s() -> None:
    text = PLAYER_NOTE_SKILL.read_text(encoding="utf-8")

    assert "uv run wowperf lab player <name>" in text
    assert set(FLAG.findall(text)) == {"--boss", "--night"} <= offered_flags("lab player")
    path = player_note_path(DEFAULT_LAB_DIR / NOTES, "<name>", "<code>", 0).as_posix()
    assert f"`{path.replace('-0.', '-<encounter>.')}`" in text


def test_the_coaching_skill_sends_to_files_and_skills_that_are_there() -> None:
    text = COACHING_SKILL.read_text(encoding="utf-8")

    named = set(re.findall(r"`((?:analyzing|drafting|mplus)-[a-z-]+)`", text))
    assert named == {
        "analyzing-a-run", "drafting-a-lab-note", "drafting-a-player-note", "mplus-analysis"
    }
    skills = COACHING_SKILL.parents[1]
    assert sorted(name for name in named if not (skills / name / "SKILL.md").is_file()) == []
    commands = set(re.findall(r"`(lab [a-z]+)`", text))
    assert commands == {"lab night", "lab player"} <= offered_commands()
    for folder in (NOTES, PLANS):
        assert f"`{(DEFAULT_LAB_DIR / folder).as_posix()}/`" in text
    players = player_note_path(DEFAULT_LAB_DIR / NOTES, "<name>", "<code>", 0).parent.as_posix()
    assert f"`{players}/`" in text


def test_the_coaching_skill_names_blocks_the_lab_s_pages_have() -> None:
    # The skill sends the raid leader to a block by its title, since the page is never parsed.
    text = COACHING_SKILL.read_text(encoding="utf-8")
    rows = [line for line in text.splitlines() if line.startswith("| ") and "«" in line]
    named = {title for row in rows for title in re.findall("« ([^»]+) »", row)}
    pages = "".join(path.read_text(encoding="utf-8") for path in LAB_PAGES.glob("*.html.j2"))
    titles = {title.strip() for title in re.findall(r"<h2>([^<{]+)", pages)}

    assert len(named) == 7
    assert sorted(named - titles) == []


def test_the_file_of_the_raid_s_choices_is_one_git_ignores() -> None:
    # The file that holds the raid's own choices is about real people: git must not follow it.
    text = COACHING_SKILL.read_text(encoding="utf-8")
    ignored = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()

    assert f"`{DEFAULT_LAB_DIR.as_posix()}/raid.md`" in text
    assert f"/{DEFAULT_LAB_DIR.as_posix()}/" in ignored

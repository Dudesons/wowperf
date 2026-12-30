# ABOUTME: Writing a night's draft plan beside the lab's database, and every reason not to.
# ABOUTME: A file there is never touched, and a night held to a plan is not drafted again.

from pathlib import Path

import pytest

from tests.lab.rows import ENCOUNTER, put, reference
from tests.lab.test_cooldown_rows import PRIEST, casts, pull
from wowperf.lab.cooldown_moments import Stage
from wowperf.lab.cooldown_plan import Plan, PlanLine, read_plan
from wowperf.lab.notes import NoteStatus
from wowperf.lab.plan import PlanDraft, write_plan_draft
from wowperf.lab.store import connect
from wowperf.storage.opening import StoreError

HYMN = 64843
"""Divine Hymn, which the core lists for a Holy Priest."""

OTHER_BOSS = 3429


@pytest.fixture
def lab(tmp_path: Path) -> Path:
    """Two nights of six pulls. On the second our priest presses a hymn 50 s into each, as the
    kills do, who press another 20 s into Stage Two."""
    con = connect(tmp_path / "lab.duckdb")
    try:
        for day, code in enumerate(("n1", "n2"), start=1):
            for n in range(1, 7):
                pull(con, code, n, "Emberkin", "Stonewake", day=day)
                if code == "n2":
                    casts(con, code, n, PRIEST, HYMN, 50_000)
        for index, code in enumerate(("k1", "k2", "k3"), start=1):
            pull(con, code, 1, "Кириллица", side="others", kill=True, reach_ms=240_000)
            put(con, "reference_kills", reference(1, report_code=code, guild_id=index))
            casts(con, code, 1, PRIEST, HYMN, 50_000, 120_000)
    finally:
        con.close()
    return tmp_path


def draft(lab: Path, night: str = "n2", boss: int | None = None) -> PlanDraft:
    return write_plan_draft(lab / "lab.duckdb", night, boss)


def plan_at(lab: Path, night: str) -> Path:
    return lab / "plans" / f"{night}-{ENCOUNTER}.toml"


def test_the_draft_holds_the_night_s_habits_and_where_the_kills_press_and_we_do_not(
    lab: Path,
) -> None:
    written = draft(lab)

    assert written == PlanDraft(path=plan_at(lab, "n2"), lines=1, left_out=0)
    assert read_plan(lab / "plans", "n2", ENCOUNTER, frozenset({"Divine Hymn"})) == Plan(
        night="n2", status=NoteStatus.DRAFT,
        lines=(PlanLine(stage=Stage(1), at_ms=50_000, player="Emberkin", cooldown="Divine Hymn"),),
    )
    text = written.path.read_bytes().decode("utf-8")
    assert "[[line]]  # P1, à l'heure dans 6 pulls sur 6" in text
    assert "# P2, 0:15 à 0:25 : 100 % des kills, 0 de nos 6 pulls" in text
    assert "Кириллица" not in text and "\r" not in text


@pytest.mark.parametrize("text", ['status = "draft"', 'status = "validated"', "status = nonsense"])
def test_a_file_already_there_is_never_written_over(lab: Path, text: str) -> None:
    draft(lab)
    path = plan_at(lab, "n2")
    path.write_text(text, encoding="utf-8")

    with pytest.raises(ValueError) as refused:
        draft(lab)

    # A plan already agreed to that is changed as it stands would be asked of the raid.
    assert str(refused.value) == (
        f'There is a plan at {path} already: change that one, with status = "draft" until it is '
        "agreed to"
    )
    assert path.read_text(encoding="utf-8") == text


def test_a_night_held_to_a_plan_is_told_which_one_to_copy(lab: Path) -> None:
    held = plan_at(lab, "n1")
    held.parent.mkdir()
    held.write_text('status = "draft"\n', encoding="utf-8")
    # A draft asks nothing of the night after it.
    assert draft(lab).path.exists()
    plan_at(lab, "n2").rename(lab / "aside.toml")
    held.write_text('status = "validated"\n', encoding="utf-8")

    with pytest.raises(ValueError, match="was held to the plan at") as refused:
        draft(lab)

    assert str(held) in str(refused.value) and str(plan_at(lab, "n2")) in str(refused.value)
    # The plan to copy says validated, and nobody has agreed to what the copy will become.
    assert 'set status = "draft" in the copy' in str(refused.value)
    assert not plan_at(lab, "n2").exists()


def test_a_night_where_nobody_pressed_one_gives_the_kills_moments_alone(lab: Path) -> None:
    written = draft(lab, "n1")

    assert (written.lines, written.left_out) == (0, 0)
    text = written.path.read_text(encoding="utf-8")
    assert "\n[[line]]" not in text
    assert "# P1, 0:45 à 0:55 : 100 % des kills, 0 de nos 6 pulls" in text


def test_a_report_of_several_bosses_asks_which(lab: Path) -> None:
    con = connect(lab / "lab.duckdb")
    try:
        pull(con, "n2", 9, "Emberkin", day=2, encounter_id=OTHER_BOSS, boss_name="The Coiled Altar")
    finally:
        con.close()

    with pytest.raises(ValueError, match="--boss"):
        draft(lab)

    assert draft(lab, boss=OTHER_BOSS).path.name == f"n2-{OTHER_BOSS}.toml"


def test_a_report_or_a_database_that_is_not_there_is_said(lab: Path, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Report zz is not in the lab database"):
        draft(lab, "zz")
    with pytest.raises(ValueError, match="There is no lab database at"):
        draft(tmp_path / "elsewhere")
    assert not (tmp_path / "elsewhere").exists()
    broken = tmp_path / "broken"
    broken.mkdir()
    (broken / "lab.duckdb").write_text("not a database", encoding="utf-8")
    with pytest.raises(StoreError, match="could not be opened"):
        draft(broken)
    assert not (lab / "plans").exists()

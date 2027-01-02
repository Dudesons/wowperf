# ABOUTME: A guest removed, or samples: their keys, but for those somebody else needs.
# ABOUTME: Finished by the same command when it stopped, and no guest removal takes one's own keys.

from contextlib import nullcontext
from datetime import date
from pathlib import Path

import pytest

from tests.keys.fixture import (
    CODE,
    FIRST,
    SECOND,
    WHEN,
    KeysApi,
    a_sample,
    files_under,
    no_wait,
)
from tests.lab.holding import held
from wowperf.keys import load, purge
from wowperf.keys.fetch import fetch_keys, refresh_fight_list
from wowperf.keys.load import load_keys
from wowperf.keys.people import KeyId, Person, read_people, write_people
from wowperf.keys.purge import Leaving, dropping, leaving, references_leaving, remove
from wowperf.keys.samples import Sample, read_samples, write_samples
from wowperf.keys.tables import SCHEMA_VERSION, open_base, open_question
from wowperf.storage.database import Connection
from wowperf.storage.files import RawFiles
from wowperf.storage.opening import DatabaseUnavailable, SchemaOutdated, StoreError
from wowperf.urls import CharacterRef

ONE, TWO = KeyId(CODE, FIRST), KeyId(CODE, SECOND)
DAY = date(2026, 12, 30)
OURS = Person("eu", "argent-dawn", "Emberkin", "mine", DAY, {47: (ONE,)})
GUEST = Person("eu", "hyjal", "Stonewake", "guest", DAY, {47: (ONE, TWO)})
THEM = CharacterRef("eu", "hyjal", "stonewake", None)


def test_a_key_kept_for_somebody_else_too_stays() -> None:
    assert leaving([OURS, GUEST], (), THEM) == (
        "Stonewake", (TWO,), (ONE,), (OURS,), (), 0
    )


def test_one_s_own_character_is_not_removed() -> None:
    with pytest.raises(ValueError, match="kept as yours"):
        leaving([OURS], (), CharacterRef("eu", "argent-dawn", "Emberkin", None))


def test_nobody_of_that_name_is_said() -> None:
    with pytest.raises(ValueError, match="No key is kept for stonewake"):
        leaving([OURS], (), THEM)


def test_somebody_of_that_name_kept_elsewhere_is_named_with_where() -> None:
    with pytest.raises(ValueError, match="one of that name is kept at eu, argent-dawn"):
        leaving([OURS], (), CharacterRef("eu", "hyjal", "emberkin", None))


def kept(tmp_path: Path, people: tuple[Person, ...]) -> tuple[RawFiles, Path, Path]:
    """The raw store, the file of people and the base, holding everybody's keys."""
    files, path, base = files_under(tmp_path), tmp_path / "people.toml", tmp_path / "keys.duckdb"
    keys = sorted({key for one in people for key in one.held})
    fetch_keys(KeysApi().client(), files, keys, sleep=no_wait, now=lambda: WHEN)
    write_people(path, people)
    load_keys(base, files, people, ())
    return files, path, base


def asked(base: Path, sql: str) -> list[tuple[object, ...]]:
    con = open_question(base)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def take_out(path: Path, base: Path, files: RawFiles, gone: Leaving) -> None:
    remove(path, path.with_name("samples.json"), base, files, gone)


def stop(*_: object) -> None:
    raise OSError("the disk is full")


def assert_gone(files: RawFiles, path: Path, base: Path) -> None:
    assert read_people(path) == (OURS,)
    assert files.fight_ids(CODE) == (FIRST,)
    assert asked(base, "SELECT fight_id FROM keys") == [(FIRST,)]
    assert asked(base, "SELECT name FROM people") == [("Emberkin",)]
    assert sorted(one.name for one in base.parent.iterdir()) == [
        "keys.duckdb", "people.toml", "raw",
    ]


def test_a_stop_in_the_base_leaves_everything_and_the_same_removal_finishes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The base goes first: nothing else is removed while it still holds the guest."""
    people = (OURS, GUEST)
    files, path, base = kept(tmp_path, people)
    before = base.read_bytes()

    with monkeypatch.context() as broken:
        broken.setattr(purge, "forget_keys", stop)
        with pytest.raises(StoreError, match="full"):
            take_out(path, base, files, leaving(people, (), THEM))
    assert files.fight_ids(CODE) == (FIRST, SECOND)
    assert read_people(path) == people
    assert base.read_bytes() == before
    assert sorted(one.name for one in tmp_path.iterdir()) == ["keys.duckdb", "people.toml", "raw"]

    take_out(path, base, files, leaving(read_people(path), (), THEM))

    assert_gone(files, path, base)


def test_an_error_inside_the_change_names_the_base_and_says_it_was_left(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    people = (OURS, GUEST)
    files, path, base = kept(tmp_path, people)
    before = base.read_bytes()

    def fail(con: Connection, *_: object) -> None:
        con.execute("SELECT * FROM nothing_here")

    monkeypatch.setattr(load, "_forget", fail)

    with pytest.raises(StoreError) as refused:
        take_out(path, base, files, leaving(people, (), THEM))

    said = str(refused.value)
    assert str(base) in said
    assert "left as it was" in said
    assert "nothing_here" in said
    assert "purging" not in said
    assert base.read_bytes() == before
    assert files.fight_ids(CODE) == (FIRST, SECOND)
    assert read_people(path) == people


@pytest.mark.parametrize("stopped", ["the raw answers", "the file of people"])
def test_a_stop_after_the_base_is_finished_by_the_same_removal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stopped: str
) -> None:
    people = (OURS, GUEST)
    files, path, base = kept(tmp_path, people)

    with monkeypatch.context() as broken:
        if stopped == "the raw answers":
            broken.setattr(files, "remove_fight", stop)
        else:
            broken.setattr(purge, "write_people", stop)
        with pytest.raises(OSError, match="full"):
            take_out(path, base, files, leaving(people, (), THEM))
    assert read_people(path) == people
    assert asked(base, "SELECT fight_id FROM keys") == [(FIRST,)]

    take_out(path, base, files, leaving(read_people(path), (), THEM))

    assert_gone(files, path, base)


def test_a_guest_s_notes_go_before_their_name_and_nobody_else_s(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    people = (OURS, GUEST)
    files, path, base = kept(tmp_path, people)
    theirs, ours = tmp_path / "notes" / "theirs", tmp_path / "notes" / "ours"
    for folder in (theirs, ours):
        folder.mkdir(parents=True)
        (folder / "47-blood-2027-01-02.toml").write_text("", encoding="utf-8")
        (folder / "badly named.toml").write_text("", encoding="utf-8")

    def go() -> None:
        remove(
            path, path.with_name("samples.json"), base, files,
            leaving(read_people(path), (), THEM), theirs,
        )

    with monkeypatch.context() as broken:
        broken.setattr(purge, "write_people", stop)
        with pytest.raises(OSError, match="full"):
            go()
    assert not theirs.exists()
    go()

    assert read_people(path) == (OURS,)
    assert len(list(ours.iterdir())) == 2


def test_what_is_no_note_in_a_guest_s_folder_stays(tmp_path: Path) -> None:
    files, path, base = kept(tmp_path, (OURS, GUEST))
    folder = tmp_path / "notes"
    folder.mkdir()
    for name in ("47-blood-2027-01-02.toml", "kept.txt"):
        (folder / name).write_text("", encoding="utf-8")

    remove(
        path, path.with_name("samples.json"), base, files, leaving((OURS, GUEST), (), THEM), folder
    )

    assert [one.name for one in folder.iterdir()] == ["kept.txt"]


@pytest.mark.parametrize("refusal", ["another version", "held elsewhere"])
def test_a_base_that_is_refused_is_said_by_its_path_and_nothing_is_removed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, refusal: str
) -> None:
    people = (OURS, GUEST)
    files, path, base = kept(tmp_path, people)
    if refusal == "another version":
        con = open_base(base)
        con.execute("UPDATE keys_schema SET version = ?", [SCHEMA_VERSION + 1])
        con.close()
    monkeypatch.setattr("wowperf.storage.opening.WAIT_SECONDS", 0.3)
    before = base.read_bytes()

    refused_as, meanwhile = (
        (SchemaOutdated, nullcontext()) if refusal == "another version"
        else (DatabaseUnavailable, held(base, "reading", 60))
    )
    with meanwhile, pytest.raises(refused_as) as refused:
        take_out(path, base, files, leaving(people, (), THEM))

    assert str(base) in str(refused.value)
    assert ".purging" not in str(refused.value)
    assert files.fight_ids(CODE) == (FIRST, SECOND)
    assert read_people(path) == people
    assert base.read_bytes() == before


def test_nothing_of_a_guest_is_left_in_the_base_s_file(tmp_path: Path) -> None:
    """Deleting a row leaves its bytes in the file. The guest here is in no party, so only
    what is theirs could hold their name."""
    theirs = "zzTheirReport"
    guest = Person(
        "eu", "ysondre", "Кириллица", "guest", DAY,
        {47: (KeyId(theirs, FIRST), KeyId(theirs, SECOND))},
    )
    people = (OURS, guest)
    files, path, base = kept(tmp_path, people)
    traces = [one.encode("utf-8") for one in (guest.name, guest.realm, theirs)]
    held_before = base.read_bytes()
    assert all(trace in held_before for trace in traces)
    others = (
        "SELECT * FROM runs ORDER BY ALL",
        "SELECT * FROM casts WHERE report_code = 'abc123' ORDER BY ALL",
        "SELECT * FROM findings WHERE report_code = 'abc123' ORDER BY ALL",
    )
    answered = [asked(base, sql) for sql in others[1:]]
    mine = asked(base, "SELECT * FROM runs WHERE character = 'Emberkin' ORDER BY ALL")

    take_out(path, base, files, leaving(people, (), CharacterRef(
        "eu", "ysondre", "Кириллица", None
    )))

    held_after = base.read_bytes()
    assert [trace for trace in traces if trace in held_after] == []
    assert asked(base, others[0]) == mine
    assert [asked(base, sql) for sql in others[1:]] == answered
    assert sorted(one.name for one in tmp_path.iterdir()) == ["keys.duckdb", "people.toml", "raw"]


def test_a_key_that_was_never_fetched_leaves_nothing_of_its_report(tmp_path: Path) -> None:
    """As under a ceiling: the report's own answers came, and none of the key's."""
    api, files = KeysApi(), files_under(tmp_path)
    refresh_fight_list(api.client(), files, CODE, lambda: WHEN)
    assert files.directory(CODE, None).is_dir()

    take_out(
        tmp_path / "people.toml", tmp_path / "keys.duckdb", files, leaving([GUEST], (), THEM)
    )

    assert not files.directory(CODE, None).exists()


def test_a_guest_s_last_key_takes_its_report_s_folder_with_it(tmp_path: Path) -> None:
    files = files_under(tmp_path)
    fetch_keys(KeysApi().client(), files, [ONE, TWO], sleep=no_wait, now=lambda: WHEN)

    take_out(
        tmp_path / "people.toml", tmp_path / "keys.duckdb", files, leaving([GUEST], (), THEM)
    )

    assert files.reports() == ()
    assert not (tmp_path / "keys.duckdb").exists()


US = CharacterRef("eu", "argent-dawn", "Emberkin", None)
GUEST_SAMPLE = a_sample(TWO, region="eu", realm="hyjal", name="Stonewake")


def test_a_guest_s_samples_go_with_them_and_a_key_of_another_sample_stays() -> None:
    ours = a_sample(TWO)

    gone = leaving([OURS, GUEST], [ours, GUEST_SAMPLE], THEM)

    # The first is one of our keys, the second one of our references.
    assert (gone.keys, gone.shared) == ((), (ONE, TWO))
    assert (gone.people, gone.samples, gone.samples_gone) == ((OURS,), (ours,), 1)


def test_the_samples_go_without_the_keys_somebody_followed_holds() -> None:
    gone = references_leaving([OURS], [a_sample(ONE, TWO)])

    assert gone == ("every sample", (TWO,), (ONE,), (OURS,), (), 1)


def test_the_samples_of_one_character_or_of_one_season_go_alone() -> None:
    ours, best = a_sample(ONE), a_sample(TWO, kind="best", zone_id=46)
    samples = (ours, best, GUEST_SAMPLE)

    assert references_leaving([OURS, GUEST], samples, US).samples == (GUEST_SAMPLE,)
    assert references_leaving([OURS, GUEST], samples, None, 46).samples == (ours, GUEST_SAMPLE)
    named = references_leaving([OURS, GUEST], samples, US)
    assert (named.who, named.people) == ("the samples of Emberkin", (OURS, GUEST))
    assert named.samples_gone == 2
    assert references_leaving([OURS, GUEST], samples, None, 46).who == "every sample of zone 46"
    assert references_leaving([OURS, GUEST], samples, US, 46).who == (
        "the samples of Emberkin in zone 46"
    )


@pytest.mark.parametrize(
    ("samples", "ref", "zone_id", "said"),
    [
        ((), None, None, "No sample is kept"),
        ((), None, 46, "No sample of zone 46 is kept"),
        ((GUEST_SAMPLE,), US, None, "No sample is kept for Emberkin"),
        ((GUEST_SAMPLE,), US, 46, "No sample of zone 46 is kept for Emberkin"),
        (
            (a_sample(ONE), GUEST_SAMPLE), THEM, 46,
            "No sample of zone 46 is kept for Stonewake: those kept for them are of zone 47",
        ),
        (
            (a_sample(ONE, zone_id=46), GUEST_SAMPLE), None, 99,
            "No sample of zone 99 is kept: those kept are of zones 46, 47",
        ),
    ],
)
def test_a_choice_that_holds_no_sample_is_refused_with_the_zones_that_hold_some(
    samples: tuple[Sample, ...], ref: CharacterRef | None, zone_id: int | None, said: str
) -> None:
    with pytest.raises(ValueError) as refused:
        references_leaving([OURS, GUEST], samples, ref, zone_id)

    assert str(refused.value) == said


def test_the_samples_of_somebody_no_longer_followed_are_found_by_their_address() -> None:
    ours = a_sample(ONE)

    gone = references_leaving([OURS], [ours, GUEST_SAMPLE], THEM)

    assert gone == ("the samples of Stonewake", (TWO,), (), (OURS,), (ours,), 1)


@pytest.mark.parametrize(
    "ref",
    [
        CharacterRef("us", "hyjal", "Stonewake", None),
        CharacterRef("eu", "ysondre", "Stonewake", None),
        CharacterRef("eu", "hyjal", "Bríala", None),
    ],
)
def test_somebody_neither_file_knows_is_refused(ref: CharacterRef) -> None:
    with pytest.raises(ValueError, match="No key is kept for"):
        references_leaving([OURS], [GUEST_SAMPLE], ref)


def test_samples_to_draw_again_leave_the_keys_another_sample_holds() -> None:
    ours, best = a_sample(ONE, TWO), a_sample(TWO, kind="best")

    gone = dropping([], [ours, best], OURS, [ours])

    assert (gone.keys, gone.shared, gone.samples) == ((ONE,), (TWO,), (best,))
    assert gone.samples_gone == 1


def test_a_removal_of_nothing_writes_no_file(tmp_path: Path) -> None:
    take_out(
        tmp_path / "people.toml", tmp_path / "keys.duckdb", files_under(tmp_path),
        dropping([], [], OURS, []),
    )

    assert list(tmp_path.iterdir()) == []


def test_a_reference_leaves_nothing_behind_it(tmp_path: Path) -> None:
    files, path, base = kept(tmp_path, (OURS,))
    fetch_keys(KeysApi().client(), files, [TWO], sleep=no_wait, now=lambda: WHEN)
    samples = tmp_path / "samples.json"
    write_samples(samples, [a_sample(TWO)])
    load_keys(base, files, [OURS], read_samples(samples))
    assert asked(base, "SELECT player_name FROM reference_runs") == [("Stonewake",)]

    remove(path, samples, base, files, references_leaving([OURS], read_samples(samples)))

    assert read_samples(samples) == ()
    assert files.fight_ids(CODE) == (FIRST,)
    assert asked(base, "SELECT fight_id FROM keys") == [(FIRST,)]
    assert asked(base, "SELECT * FROM reference_keys") == asked(base, "SELECT * FROM samples") == []
    assert read_people(path) == (OURS,)


def test_a_sample_that_stays_still_says_how_many_of_its_keys_are_loaded(tmp_path: Path) -> None:
    files, path, base = kept(tmp_path, (OURS,))
    fetch_keys(KeysApi().client(), files, [TWO], sleep=no_wait, now=lambda: WHEN)
    samples = tmp_path / "samples.json"
    stays, goes = a_sample(ONE, KeyId(CODE, 999)), a_sample(TWO, kind="best")
    write_samples(samples, [stays, goes])
    load_keys(base, files, [OURS], [stays, goes])

    remove(path, samples, base, files, dropping([OURS], [stays, goes], OURS, [goes]))

    assert asked(base, "SELECT kind, held, loaded FROM samples") == [("level", 2, 1)]


@pytest.mark.parametrize(
    "stopped", ["the base", "the raw answers", "the file of samples", "the file of people"]
)
def test_a_guest_with_a_sample_is_removed_by_the_same_command_wherever_it_stopped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stopped: str
) -> None:
    """The guest's second key is held by their sample alone: were the sample forgotten before
    the key is gone, nothing would say any longer that it has to go."""
    guest = Person("eu", "hyjal", "Stonewake", "guest", DAY, {})
    files, path, base = kept(tmp_path, (OURS,))
    fetch_keys(KeysApi().client(), files, [TWO], sleep=no_wait, now=lambda: WHEN)
    ours, theirs = a_sample(ONE), a_sample(TWO, realm="hyjal", name="Stonewake")
    samples = tmp_path / "samples.json"
    write_samples(samples, [ours, theirs])
    write_people(path, (OURS, guest))
    load_keys(base, files, (OURS, guest), (ours, theirs))

    def again() -> None:
        gone = leaving(read_people(path), read_samples(samples), THEM)
        remove(path, samples, base, files, gone)

    with monkeypatch.context() as broken:
        if stopped == "the raw answers":
            broken.setattr(files, "remove_fight", stop)
        else:
            broken.setattr(purge, {
                "the base": "forget_keys",
                "the file of samples": "write_samples",
                "the file of people": "write_people",
            }[stopped], stop)
        with pytest.raises((OSError, StoreError), match="full"):
            again()

    again()

    assert read_people(path) == (OURS,)
    assert read_samples(samples) == (ours,)
    assert files.fight_ids(CODE) == (FIRST,)
    assert asked(base, "SELECT fight_id FROM keys") == [(FIRST,)]
    assert asked(base, "SELECT name FROM samples") == [("Emberkin",)]


@pytest.mark.parametrize("stopped", ["the base", "the raw answers", "the file of samples"])
def test_a_removal_of_samples_is_finished_by_the_same_command_wherever_it_stopped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stopped: str
) -> None:
    """A choice that holds no sample is refused: they are forgotten last, so it still holds."""
    files, path, base = kept(tmp_path, (OURS,))
    fetch_keys(KeysApi().client(), files, [TWO], sleep=no_wait, now=lambda: WHEN)
    samples = tmp_path / "samples.json"
    write_samples(samples, [a_sample(TWO)])
    load_keys(base, files, [OURS], read_samples(samples))

    def again() -> None:
        gone = references_leaving(read_people(path), read_samples(samples), US, 47)
        remove(path, samples, base, files, gone)

    with monkeypatch.context() as broken:
        if stopped == "the raw answers":
            broken.setattr(files, "remove_fight", stop)
        else:
            broken.setattr(purge, {
                "the base": "forget_keys", "the file of samples": "write_samples",
            }[stopped], stop)
        with pytest.raises((OSError, StoreError), match="full"):
            again()

    again()

    assert read_samples(samples) == ()
    assert files.fight_ids(CODE) == (FIRST,)
    assert asked(base, "SELECT fight_id FROM keys") == [(FIRST,)]
    assert asked(base, "SELECT * FROM samples") == []

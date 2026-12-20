# ABOUTME: The lab's boss knowledge of the wipe call: the shipped file, its entries and refusals.
# ABOUTME: Each refusal names the file and the entry, so that the owner finds what to fix.

from pathlib import Path

import pytest

from wowperf.lab.wipe_calls import (
    Suicide,
    WipeCallRule,
    WipeCalls,
    WipeCallsError,
    load_wipe_calls,
)

ENTRY = {
    "encounter_id": "3429",
    "suicide": '"fall"',
    "lead_seconds": "15",
    "verified": '"2026-12-20"',
}


def entry(**changes: str | None) -> str:
    """One [[boss]] table as TOML source. A field set to None is left out."""
    fields = {**ENTRY, **changes}
    lines = [f"{name} = {value}" for name, value in fields.items() if value is not None]
    return "[[boss]]\n" + "\n".join(lines) + "\n"


def written(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "wipe_calls.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_the_shipped_file_reads_falls_at_the_coiled_altar_and_nothing_at_ula_tek() -> None:
    calls = load_wipe_calls()

    assert calls.rule_for(3429) == WipeCallRule(
        encounter_id=3429, suicide=Suicide.FALL, lead_ms=15_000
    )
    assert calls.rule_for(3492) is None


def test_an_entry_s_lead_is_read_in_milliseconds_and_may_be_a_decimal(tmp_path: Path) -> None:
    calls = load_wipe_calls(written(tmp_path, entry(lead_seconds="12.5")))

    assert calls.rules == (
        WipeCallRule(encounter_id=3429, suicide=Suicide.FALL, lead_ms=12_500),
    )


def test_a_file_with_no_entry_holds_no_rule(tmp_path: Path) -> None:
    assert load_wipe_calls(written(tmp_path, "# no boss yet\n")) == WipeCalls(rules=())


def test_a_missing_file_is_named(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="No data file at"):
        load_wipe_calls(tmp_path / "absent.toml")


def test_a_refusal_is_a_value_error_which_the_commands_report() -> None:
    assert issubclass(WipeCallsError, ValueError)


@pytest.mark.parametrize(
    ("text", "said"),
    [
        (entry(suicide='"jump"'), "suicide 'jump' is not one of: fall"),
        (entry(encounter_id=None), "entry 1 has no encounter_id"),
        (entry(suicide=None), "has no suicide"),
        (entry(lead_seconds=None), "has no lead_seconds"),
        (entry(verified=None), "has no verified"),
        (entry(lead_seconds="0"), "lead_seconds must be a positive number of seconds, not 0"),
        (entry(lead_seconds="-3"), "lead_seconds must be a positive number of seconds, not -3"),
        (entry(lead_seconds='"15"'), "lead_seconds must be a positive number of seconds, not '15'"),
        (entry(lead_seconds="true"), "lead_seconds must be a positive number of seconds, not True"),
        (entry(lead_seconds="inf"), "lead_seconds must be a positive number of seconds, not inf"),
        (entry(lead_seconds="nan"), "lead_seconds must be a positive number of seconds, not nan"),
        (
            entry(lead_seconds="0.0004"),
            "lead_seconds must be a positive number of seconds, not 0.0004",
        ),
        (entry(encounter_id='"3429"'), "encounter_id must be a whole number"),
        (entry(verified='"yesterday"'), 'verified must be a date written "YYYY-MM-DD"'),
        (entry() + entry(lead_seconds="10"), "entry 2 (encounter 3429) repeats encounter 3429"),
        ("boss = 3\n", "`boss` must be a list of [[boss]] tables"),
        ("[[boss]\n", "is not valid TOML"),
    ],
    ids=[
        "unknown suicide", "no encounter_id", "no suicide", "no lead_seconds", "no verified",
        "zero lead", "negative lead", "lead as text", "lead as a boolean", "infinite lead",
        "lead not a number", "lead under half a millisecond", "encounter as text",
        "verified not a date", "one boss twice", "boss not tables", "not TOML",
    ],
)
def test_what_the_lab_cannot_apply_is_refused_naming_the_file(
    tmp_path: Path, text: str, said: str
) -> None:
    path = written(tmp_path, text)

    with pytest.raises(WipeCallsError) as refused:
        load_wipe_calls(path)

    assert str(path) in str(refused.value)
    assert said in str(refused.value)


def test_a_refusal_names_the_entry_and_its_boss(tmp_path: Path) -> None:
    text = entry() + entry(encounter_id="3492", suicide='"jump"')

    with pytest.raises(WipeCallsError, match=r"entry 2 \(encounter 3492\): suicide 'jump'"):
        load_wipe_calls(written(tmp_path, text))

# ABOUTME: The wipe call a boss file's [wipe_call] holds: its suicide, its lead, and its refusals.
# ABOUTME: Each refusal says where the table is, so that the owner finds what to fix.

import tomllib

import pytest

from wowperf.lab.boss_data import BossDataError
from wowperf.lab.wipe_calls import Suicide, WipeCallRule, wipe_call_rule

WHERE = "boss.toml, [wipe_call]"
TABLE = {"suicide": '"fall"', "lead_seconds": "15", "verified": '"2026-12-20"'}


def rule(**changes: str | None) -> WipeCallRule:
    """The rule of one table, valid unless a field is given otherwise; None leaves it out."""
    fields = {**TABLE, **changes}
    text = "\n".join(f"{name} = {value}" for name, value in fields.items() if value is not None)
    return wipe_call_rule(WHERE, tomllib.loads(text))


def test_a_table_reads_the_suicide_and_its_lead_in_milliseconds() -> None:
    assert rule() == WipeCallRule(suicide=Suicide.FALL, lead_ms=15_000)


def test_the_lead_may_be_a_decimal() -> None:
    assert rule(lead_seconds="12.5").lead_ms == 12_500


@pytest.mark.parametrize(
    ("changes", "said"),
    [
        ({"suicide": '"jump"'}, "suicide 'jump' is not one of: fall"),
        ({"suicide": None}, "has no suicide"),
        ({"lead_seconds": None}, "has no lead_seconds"),
        ({"verified": None}, "has no verified"),
        ({"lead_seconds": "0"}, "lead_seconds must be a positive number of seconds, not 0"),
        ({"lead_seconds": "-3"}, "lead_seconds must be a positive number of seconds, not -3"),
        ({"lead_seconds": '"15"'}, "lead_seconds must be a positive number of seconds, not '15'"),
        ({"lead_seconds": "true"}, "lead_seconds must be a positive number of seconds, not True"),
        ({"lead_seconds": "inf"}, "lead_seconds must be a positive number of seconds, not inf"),
        ({"lead_seconds": "nan"}, "lead_seconds must be a positive number of seconds, not nan"),
        (
            {"lead_seconds": "0.0004"},
            "lead_seconds must be a positive number of seconds, not 0.0004",
        ),
        ({"verified": '"yesterday"'}, 'verified must be a date written "YYYY-MM-DD"'),
    ],
    ids=[
        "unknown suicide", "no suicide", "no lead_seconds", "no verified", "zero lead",
        "negative lead", "lead as text", "lead as a boolean", "infinite lead",
        "lead not a number", "lead under half a millisecond", "verified not a date",
    ],
)
def test_what_the_lab_cannot_apply_is_refused_naming_the_table(
    changes: dict[str, str | None], said: str
) -> None:
    with pytest.raises(BossDataError) as refused:
        rule(**changes)

    assert str(refused.value).startswith(WHERE)
    assert said in str(refused.value)

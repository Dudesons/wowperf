# ABOUTME: The findings of one fight as rows of a base: the table's columns, and one row each.
# ABOUTME: The same for a raid boss's pull and for a Mythic+ key, since the core returns both.

import json
from collections.abc import Sequence

from wowperf.domain.findings import Finding
from wowperf.storage.database import FIGHT_KEY, Column, Row

FINDINGS: tuple[Column, ...] = (
    *FIGHT_KEY,
    ("seq", "INTEGER"),
    ("finding_id", "VARCHAR"),
    ("title", "VARCHAR"),
    ("detail", "VARCHAR"),
    ("confidence", "VARCHAR"),
    ("seconds_lost", "DOUBLE"),
    ("evidence", "VARCHAR"),
    ("facts", "VARCHAR"),
    ("pull_index", "INTEGER"),
    ("ability_id", "BIGINT"),
    ("ability_name", "VARCHAR"),
    ("quantifier", "VARCHAR"),
    ("player_slug", "VARCHAR"),
)
"""One row per finding the core returns for the fight, in its order. Evidence and facts are kept
as JSON text: SQL reads them with `CAST(evidence AS JSON)`."""


def finding_rows(findings: Sequence[Finding], key: Row) -> list[Row]:
    """One row per finding, in the order the core returned them.

    The core writes "" for a finding about no ability, no aggregate or no one
    player; absent is stored NULL, as everywhere in a base, so it never reads
    as a value.
    """
    rows: list[Row] = []
    for seq, finding in enumerate(findings):
        dumped = finding.model_dump(mode="json")
        rows.append(
            {
                **key,
                "seq": seq,
                "finding_id": finding.id,
                "title": finding.title,
                "detail": finding.detail,
                "confidence": finding.confidence.value,
                "seconds_lost": finding.seconds_lost,
                "evidence": json.dumps(dumped["evidence"]),
                "facts": json.dumps(dumped["facts"]),
                "pull_index": finding.pull_index,
                "ability_id": finding.ability_id,
                "ability_name": finding.ability_name or None,
                "quantifier": finding.quantifier or None,
                "player_slug": finding.player_slug or None,
            }
        )
    return rows

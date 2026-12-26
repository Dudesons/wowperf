# ABOUTME: What the Doomscale eggs add to a night's measures: those taken, and those delivered.
# ABOUTME: Pure, over the pulls not yet lost when the eggs hatch, each out of its own eggs.

from wowperf.lab.figures import Badge
from wowperf.lab.measures import Better, Measure, Part, Unit
from wowperf.lab.mechanics.doomscale.facts import DoomscaleRows


def doomscale_measures(facts: DoomscaleRows) -> tuple[Measure, ...]:
    """Both measures, over the pulls of both sides that saw the hatch; none where no pull of
    ours did, on any of the nights compared."""
    counted = [pull for pull in facts.pulls if facts.saw_the_hatch(pull)]
    if not any(pull.is_ours for pull in counted):
        return ()
    found = (
        ("doomscale.taken", "Œufs Doomscale ramassés",
         {pull.key: Part(pull.taken, len(pull.eggs)) for pull in counted}),
        ("doomscale.delivered", "Œufs Doomscale livrés avant la perte",
         {pull.key: Part(pull.delivered, len(pull.eggs)) for pull in counted}),
    )
    return tuple(
        Measure(
            key=key, label=label, unit=Unit.PERCENT, better=Better.HIGHER, badge=Badge.DERIVED,
            parts=parts, against_kills=True,
        )
        for key, label, parts in found
    )

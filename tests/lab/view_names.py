# ABOUTME: Every view the lab makes in its base, by name, for the tests that hold the whole list.
# ABOUTME: The base's own, those a raid's strategies ask, and each mechanic's.

from wowperf.lab import mechanics
from wowperf.lab.questions import QUESTION_VIEWS
from wowperf.lab.views import VIEWS

BASE_VIEWS = ("positions", *VIEWS, "listed_cooldowns", *QUESTION_VIEWS)
LAB_VIEWS = (*BASE_VIEWS, *(view for mechanic in mechanics.MECHANICS for view in mechanic.views))

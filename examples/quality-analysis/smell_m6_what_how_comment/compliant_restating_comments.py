"""SMELL-M6 compliant counterpart: one comment, and it says why.

Applies T15 (comment content clarification): the restating comments are
deleted, and the comment that remains records the business decision
behind the two constants, which the code cannot state.
"""

BONUS_RATE = 1.5
SCORE_CAP = 100.0


def loyalty_bonus(score: float) -> float:
    # Marketing grants retained users a 50% bonus. The scoring system
    # stores no value above 100, so the cap belongs here.
    return min(score * BONUS_RATE, SCORE_CAP)

"""SMELL-M6 violation: each comment repeats the line below it.

A reader learns nothing from the comments that the code does not already
say, and nothing about why the bonus is 50% or the cap is 100. See
`compliant_restating_comments.py` for the one comment worth keeping
(T15).
"""

BONUS_RATE = 1.5
SCORE_CAP = 100.0


def loyalty_bonus(score: float) -> float:
    # multiply the score by the bonus rate
    bonus_score = score * BONUS_RATE
    # return the smaller of the bonus score and the cap
    return min(bonus_score, SCORE_CAP)

"""SMELL-M1 compliant counterpart: names a reader need not decode.

Names that live across statements are spelled out. `index` and `score`
are bound and used inside one comprehension, so the exception for a
single expression would also allow shorter names there.
"""


def indices_above_mean(scores: list[float]) -> list[int]:
    mean_score = sum(scores) / len(scores)
    return [index for index, score in enumerate(scores) if score > mean_score]

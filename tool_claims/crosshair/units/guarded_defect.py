"""A defect behind a four-condition guard, for the budget claims.

The shape is fixed by experiment B in issue #653: width 8, depth 4, an
``and`` guard. It needs a far larger budget than the same guard written
as nested ``if`` statements, which is why the shape is kept exactly.
"""


def guarded_defect(
    x: int,
    g0: int,
    g1: int,
    g2: int,
    g3: int,
    b0: int,
    b1: int,
    b2: int,
    b3: int,
    b4: int,
    b5: int,
    b6: int,
    b7: int,
) -> int:
    """
    post: __return__ >= 0
    """
    if g0 > 0 and g1 > 1 and g2 > 2 and g3 > 3 and x == 918273:
        return -1
    score = 0
    if b0 > 0:
        score += 1
    if b1 > 1:
        score += 1
    if b2 > 2:
        score += 1
    if b3 > 3:
        score += 1
    if b4 > 4:
        score += 1
    if b5 > 5:
        score += 1
    if b6 > 6:
        score += 1
    if b7 > 7:
        score += 1
    return score

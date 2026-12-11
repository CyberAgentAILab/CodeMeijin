"""SMELL-M1 violation: abbreviated names a reader has to decode.

`vals`, `avg`, `idx`, `i` and `val` live across several statements, so
each one costs the reader a guess at what it holds. See
`compliant_loop_variables.py` for the spelled-out names.
"""


def indices_above_mean(vals: list[float]) -> list[int]:
    avg = sum(vals) / len(vals)
    idx = []
    for i, val in enumerate(vals):
        if val > avg:
            idx.append(i)
    return idx

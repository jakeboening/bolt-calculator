"""Separation, total fastener load, and margin bookkeeping.

NASA-STD-5020-flavored: margins are capacity/(applied) - 1 with factors
already inside the applied load.  MS naming matches boltcalc_contracts.solve.Margins.
"""

from __future__ import annotations


def separation_load(preload_n: float, joint_factor_c: float) -> float:
    """External load at which the joint separates.

    P0*(1 + 1/(1/C - 1)) == P0/(1-C): with bolt taking C of the external
    load, the members unload by (1-C)*Pext; separation when that reaches
    the preload.
    """
    return preload_n * (1.0 + 1.0 / (1.0 / joint_factor_c - 1.0))


def total_fastener_load(preload_n: float, joint_factor_c: float,
                        external_n: float, fos: float,
                        prying_factor: float = 1.0) -> float:
    """Bolt load at `fos` times the external load.

    Below separation the bolt sees preload plus its share of the (factored,
    pried) external load; past separation it carries the whole factored
    load.
    """
    if external_n <= separation_load(preload_n, joint_factor_c):
        return preload_n + fos * joint_factor_c * external_n * prying_factor
    return external_n * fos * prying_factor


def margin(capacity: float, applied: float) -> float:
    """MS = capacity/applied - 1 (factors belong in `applied`)."""
    if applied <= 0.0:
        return float("inf")
    return capacity / applied - 1.0

"""boltcalc — bolted-joint physics, sampling, and surrogate training.

Scientific stack lives here (numpy/scipy/scikit-fem/numba; torch optional).
Schemas shared with the NX layer live in boltcalc_contracts.
"""

from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"

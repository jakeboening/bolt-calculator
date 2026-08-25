"""boltcalc_contracts — versioned, stdlib-only schemas shared by every layer.

This package is imported by both the scientific stack (boltcalc) and the NX
journal layer (nx/bj_nx), including NX's embedded Python.  It must therefore
depend on NOTHING outside the standard library.
"""

from boltcalc_contracts.jointspec import (
    GasketSpec,
    JointGeometry,
    JointSpec,
    LoadSet,
    MaterialRef,
    PreloadSpec,
    SafetyFactors,
    ThreadRef,
    WasherSpec,
)
from boltcalc_contracts.measurements import (
    MEASUREMENT_CATALOG,
    MeasurementDef,
    MeasurementSet,
    MissingInputs,
)
from boltcalc_contracts.solve import Margins, SolveRequest, SolveResult
from boltcalc_contracts.training import ModelCard, TrainingSample
from boltcalc_contracts.serial import from_json_dict, to_json_dict

SCHEMA_VERSION = 1

__all__ = [
    "SCHEMA_VERSION",
    "ThreadRef", "MaterialRef", "WasherSpec", "GasketSpec", "JointGeometry",
    "PreloadSpec", "LoadSet", "SafetyFactors", "JointSpec",
    "MeasurementDef", "MeasurementSet", "MEASUREMENT_CATALOG", "MissingInputs",
    "SolveRequest", "SolveResult", "Margins",
    "TrainingSample", "ModelCard",
    "to_json_dict", "from_json_dict",
]

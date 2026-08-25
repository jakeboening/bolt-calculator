"""CSV-backed CatalogView — stdlib-only so the NX journal can use it too.

Reads the versioned data tables under boltcalc/data: threads_v1.csv,
materials_v1.csv, friction_v1.csv.  Column layouts are asserted on load so
a schema drift fails loudly at startup, not mid-solve.
"""

from __future__ import annotations

import csv
from pathlib import Path

from boltcalc_contracts.jointspec import MaterialRef, ThreadRef
from boltcalc_contracts.measurements import CatalogView

THREAD_COLUMNS = (
    "designation", "series", "fit", "d_nom_mm", "pitch_mm", "tpi",
    "At_mm2", "D2_mm", "d3_mm", "D1_mm",
    "Dsmin_mm", "Esmin_mm", "Knmax_mm", "Enmax_mm",
    "close_fit_hole_mm", "free_fit_hole_mm",
    "data_quality", "source_row",
)
MATERIAL_COLUMNS = (
    "name", "E_mpa", "nu", "Fty_mpa", "Ftu_mpa", "Fsy_mpa", "Fsu_mpa",
    "alpha_per_k", "source", "spec",
)
FRICTION_COLUMNS = (
    "friction_class", "mu_min", "mu_max", "mu_mean", "variance", "source",
)


def _read(path: Path, expected: tuple[str, ...]) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        if tuple(reader.fieldnames or ()) != expected:
            raise ValueError(
                f"{path.name}: columns {reader.fieldnames} != expected {expected}")
        return list(reader)


def _f(row: dict[str, str], key: str) -> float | None:
    s = row.get(key, "").strip()
    return float(s) if s else None


class CsvCatalogs(CatalogView):
    def __init__(self, data_dir: str | Path):
        d = Path(data_dir)
        self._threads = {r["designation"]: r
                         for r in _read(d / "threads_v1.csv", THREAD_COLUMNS)}
        self._materials = {r["name"].strip().lower(): r
                           for r in _read(d / "materials_v1.csv", MATERIAL_COLUMNS)}
        self._friction = {r["friction_class"]: r
                          for r in _read(d / "friction_v1.csv", FRICTION_COLUMNS)}

    # -- CatalogView -----------------------------------------------------
    def thread(self, designation: str) -> ThreadRef:
        row = self._threads.get(designation)
        if row is None:
            raise KeyError(
                f"unknown thread {designation!r}; known e.g. "
                f"{list(self._threads)[:3]}")
        return ThreadRef(
            designation=designation,
            series=row["series"],
            fit=row["fit"],
            d_nom_mm=float(row["d_nom_mm"]),
            pitch_mm=float(row["pitch_mm"]),
        )

    def material(self, name: str) -> MaterialRef:
        row = self._materials.get(name.strip().lower())
        if row is None:
            raise KeyError(f"unknown material {name!r}")
        return MaterialRef(
            name=row["name"],
            E_mpa=float(row["E_mpa"]),
            nu=float(row["nu"]),
            Fty_mpa=float(row["Fty_mpa"]),
            Ftu_mpa=float(row["Ftu_mpa"]),
            Fsy_mpa=_f(row, "Fsy_mpa"),
            Fsu_mpa=_f(row, "Fsu_mpa"),
            alpha_per_k=_f(row, "alpha_per_k"),
        )

    def friction(self, friction_class: str) -> tuple[float, float]:
        row = self._friction.get(friction_class)
        if row is None:
            raise KeyError(f"unknown friction class {friction_class!r}")
        return float(row["mu_min"]), float(row["mu_max"])

    # -- extras ----------------------------------------------------------
    def thread_row(self, designation: str) -> dict[str, str]:
        """Full CSV row (all geometry columns) for the analytical layer."""
        return dict(self._threads[designation])

    def thread_names(self, *, good_only: bool = True) -> list[str]:
        return [k for k, r in self._threads.items()
                if not good_only or r["data_quality"] == "ok"]

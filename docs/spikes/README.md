# M0 spike results

## (a) NX embedded Python — `probe_nx_capabilities.py` → `nx_probe_report.txt` (2026-07-26)

- NX 2412 batch journal Python: **3.11.9, 64-bit**. Full stdlib (json/csv/hashlib/dataclasses/typing/pathlib/sqlite3/ctypes/multiprocessing all import).
- **numpy/scipy NOT present** → the `nx/` stdlib-only import contract is mandatory, not optional.
- `__file__` and cwd were correct for a `run_journal.exe` launch; keep the `BOLTCALC_HOME` bootstrap anyway for GUI-played journals.
- `boltcalc_contracts` + `CsvCatalogs` import and execute inside NX unmodified.
- String part attributes round-trip at least **132,000 chars** → store `BJ_INPUT_JSON`/`BJ_RESULT_JSON` as single attributes; keep the chunked reader as a fallback path only.
- `Expressions.CreateNumberExpression("bj_probe_len=12.5", MilliMeter)` + read-back works in batch.

## (c) Simcenter licensing / batch CAE — same probe

- `LicenseManager.Reserve(feature, None)` OK for: `nx_adv_sim_nu`, `nx_design_sim`, `nastran`, `gfem_nastran`, `nx_nastran_export`. (`simcenter_token`, `adv_sim`, `sc3d` are not reservable features.)
- **`FileNew` with `ApplicationName="CaeFemTemplate"` (blank template) creates a `CAE.FemPart` in batch** → headless Simcenter validation (M4) is viable on this machine.
- `FileNew.GetTemplatePresentations` does not exist on NX 2412 — enumerate templates another way if needed.

## (b) ZLUDA on 6900XT — deferred to M6 (surrogate)

CPU torch installed for development. The ZLUDA chain (AMD HIP SDK — requires an **admin GUI installer** — plus lshqqytiger ZLUDA release + a cu118-compatible torch) will be attempted when training starts; `device.py` is designed to fall back DirectML → CPU, and this model trains in minutes on CPU, so GPU is a convenience only. gfx1030 is a supported ZLUDA target per the lshqqytiger fork and community gfx1030 setup guides.

## Catalog notes

- `#3-48 UNC` minor diameter is flagged `data_quality=suspect_minor_dia`.
- Friction row "Titanium, Moly. Grease" μ_min was corrected from a 0.8 typo to 0.08.
- Duplicate "Steel, Zinc Plated, Dry" row dropped.
- Metric tensile area uses the Unified-thread inch formula on converted values (−1.3 % vs ISO 898-1).
- One published engagement-length formula divided by Dsmin (a diameter) instead of
  internal shear area per length; boltcalc uses the corrected form and the
  regression test documents the deviation.

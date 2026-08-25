# Reference data tables (v1)

Catalogs used by the analytical solver and NX add-in. Units are mm / MPa.
Basis: Machinery's Handbook 24th ed. pp. 1324–1325 and MIL-HDBK-60.

- `threads_v1.csv` — 105 sizes (UNC/UNF/UNEF/UN 2A/2B + metric 6g), mm-authoritative.
  Metric tensile area uses the Unified-thread inch formula on converted
  millimetre values (−1.3 % vs ISO 898-1 for M12×1.75; kept for catalog
  consistency).
  `data_quality != "ok"` rows (e.g. `#3-48 UNC` suspect minor dia) are excluded
  from catalogs/sampling by default.
- `friction_v1.csv` — 13 finish combinations (μ min/max/mean).
  Titanium/Moly-Grease μ_min is 0.08 (a 0.8 typo was corrected). Duplicate
  zinc-plated row dropped.
- `materials_v1.csv` — 34 materials. `nu` is assigned by material family;
  `alpha_per_k` is left empty pending a CTE source.

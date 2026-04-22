Analyse – Ingest & Features (B1/B2)
===================================

Ziele
- ProductSpec laden und prüfen (Schema)
- PartSpecs extrahieren → DataPoints erzeugen (Einheiten geprüft)
- Materials-Lookup (Dichte, Reibung) für abgeleitete Größen

CLI
- Ausführen: `python3 scripts/fabanal run examples/product_A/spec.json -o out/analysis/`
- Materialien-DB überschreiben: `--materials path/to/materials.db.json`

Outputs
- `out/analysis/features.json`: Liste von DataPoints `{name,value,unit,sigma,source,applies_to}`
- `out/analysis/report.json`: Meta (Anzahl, Warnings, Units)

Feature-Umfang v1
- Dimensions: `length_m`, `width_m`, `height_m`
- Derived: `volume_m3`, `base_area_m2`
- Mass: `mass_kg` (gegeben oder `density*volume`)
- Friction: `friction_coefficient` (Materials-DB)
- COM: `com_x_m`, `com_y_m`, `com_z_m` (gegeben oder bbox/2)
- Toleranz: `tolerance_rank` (low=0, med=1, high=2)

Quellen & Unsicherheit (sigma)
- `product_spec` → 0.0
- `materials.db` → 0.05 (Reibung) / 0.1 (Masse aus Dichte)
- `derived` → 0.1

Materialdaten
- Default-DB: `data/materials.db.json` (ABS, steel, pu)

---

Critical Limitations & Reliability Warning
==========================================

**Current Analytical Status: Theoretical & Unverified**

The current analytical outputs (DataPoints) and the derived stability/optimization metrics are based on fixed, unverified assumptions. 

Key Technical Risks:
1. **Speculative Material Properties:** Reibwerte (friction), Dichte (density) and E-Modul are currently static values in the Material DB. Without empirical calibration (e.g., from real sensor logs or material science datasheets), the downstream simulation (fabsim) and layout optimization (fabopt) operate in a "black box" environment.
2. **Absence of Ground-Truth:** There is no mechanism to compare the calculated `sigma` (uncertainty) against actual physical measurements. The analytical error is unknown and currently untestable.
3. **Research Dead-End:** Without high-fidelity telemetry from real production lines (PLC data, machine performance logs), the current analytical framework cannot be used for scientific research or industrial applications.

**Conclusion:** This project phase is concluded as a *conceptual framework*. Future development must prioritize the ingestion of real-world data to bridge the gap between mathematical theory and industrial reality.


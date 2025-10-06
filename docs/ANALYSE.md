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


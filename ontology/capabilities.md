Capabilities-Katalog (C1)
=========================

Ziel
- Einheitliche Taxonomie von Fähigkeiten (Operations) + Parameter-Definitionen
- Maschinenkatalog mit Constraints/Leistungsdaten
- Linter zur Konsistenzprüfung

Begriffe
- Capability: benannte Operation (z. B. `transport.surface`, `cut`, `drill`, `assemble`).
- ParamSpec: Parametertyp/Einheit/Global-Range pro Capability-Parameter.
- Machine: Ressource mit einem oder mehreren Capability-Constraints (Parameterbereiche, Materialien, Durchsatz).

Dateien
- Definitionen: `configs/plan/capabilities.json` (Schema: `schemas/plan/capabilities.schema.json`)
- Maschinen: `configs/machines/machine_catalog.json` (Schema: `schemas/plan/machine_catalog.schema.json`)
- Linter/CLI: `scripts/fabplan` (`capabilities`, `lint`)

Capabilities (v1)
- `transport.surface` – Params: `length_m` (m), `width_m` (m), `speed_mps` (m/s)
- `cut` – Params: `thickness_m` (m), `tolerance_mm` (mm)
- `drill` – Params: `diameter_m` (m), `tolerance_mm` (mm)
- `assemble` – Params: `cycle_time_s` (s)

Validierung (Lint)
- Maschinen-IDs eindeutig
- Jede Maschinen-Fähigkeit referenziert eine bekannte Capability
- Parameter-Namen sind Teil der Capability-Definition
- Parameterbereiche sind gültig (`min <= max`) und innerhalb der globalen Ranges
- Materiallisten bei material-sensitiven Ops (`cut`, `drill`) nicht leer
- Durchsatz ist nicht negativ

CLI Beispiele
- Übersicht: `python3 scripts/fabplan capabilities`
- Lint: `python3 scripts/fabplan lint`

Erweiterungen (nächste Schritte)
- Weitere Ops (z. B. `pick_place`, `inspect`), Param-Einheiten harmonisieren
- Material-Property-Constraints (z. B. Härte, E‑Modul) als zusätzliche Filter
- Mapping von DataPoints → OperationCandidates (C2)


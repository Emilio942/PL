Validation (F1/F2)
==================

Ziele
- Akzeptanzkriterien prüfen (Grenzwerte + Sicherheitsregeln)
- Report erzeugen (PASS/FAIL) mit Metriken und Verstößen
- Einfache Regressionsbasis (deterministische Events/Metriken)

CLI
- `python3 scripts/fabval check --sim out/sim --scene out/scene/scene.json --criteria examples/validation/criteria.json -o out/validation/`
- Output: `out/validation/report.json`

Kriterienformat
- Schema: `schemas/validation/validation_criteria.schema.json`
- Felder:
  - `limits`: z. B. `cycle_time_s.max`, `drop_rate_pct.max`, `service_clearance_mm.min`
  - `safety_rules`: Ausdrücke über Metriken (z. B. `no_go_zone_violation==0`, `emergency_access==true`)

Metriken (aktuell)
- `cycle_time_s`: aus Events (`enter_cell` → `complete`) oder `metrics.sim_time_s`
- `drop_rate_pct`: aus Events (`drop` vs. `complete`)
- `service_clearance_mm`: minimaler Abstand (XY) zwischen Work‑Cells bzw. zu Workspace‑Wänden
- `no_go_zone_violation`: Anzahl Route‑Schnittpunkte mit No‑Go‑Zonen‑Polygonen (0 wenn keine Routen/Zonen)
- `emergency_access`: Heuristik `service_clearance_mm >= 600`

Report
- Struktur: `{ pass, metrics, violations:[{name,value,relation,threshold}], limits, safety_rules }`
- Exit‑Code: 0 bei PASS, 1 bei FAIL

Erweiterungen
- Szenario‑Sets + Gold‑Metriken (`fabval run`) für Regressionen
- Regel‑DSL statt Python‑Expressions (kein `eval`), vordefinierte Prädikate
- Detaillierte Geometrieprüfungen (Gänge, Fluchtwege, Korridore)


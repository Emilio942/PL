E2E Pipeline (I2)
=================

Ziel
- Ein „ein Knopf“-Skript, das die gesamte Pipeline fährt und einen Audit‑Report erzeugt.

Skript
- `scripts/run_e2e.sh [configs/mvp.yaml]`
  - Erzeugt Run‑Verzeichnis `runs/run_YYYYmmdd_HHMMSSZ/`
  - Schritte:
    1. Analyse → `analysis/{features.json,report.json,loss.jsonl}`
    2. Prozess → `process/{candidates.json,graph.json,schedule.json,loss.jsonl}`
    3. Layout → `scene/{scene.json,routes.json,placed.json,collisions.json,loss.jsonl}`
    4. Synth (optional) → `assets/{synth.request.json,synth.response.json}`
    5. Simulation → `sim/{events.jsonl,metrics.json,trace.csv,loss.jsonl}`
    6. Validation → `validation/{report.json,loss.jsonl}`
    7. Loss‑Aggregation → `opt/loss_report.json`
    8. Audit‑Manifest → `audit.json` (Pfad/Hashes/Key‑Metriken)

Konfiguration
- Default: `configs/mvp.yaml`
- Felder: `product_spec`, `capabilities`, `catalog`, `validation_criteria`, `loss_config`, `run_name`

Beispiel
- `./scripts/run_e2e.sh`
- Ergebnis: `runs/run_*/audit.json` mit `cycle_time_s`, `validation_pass`, `global_loss`.


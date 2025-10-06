Loss-Plumbing (G1–G4)
=====================

Ziele
- Einheitliche Loss-Pakete aus allen Stufen (Analyse, Prozess, Layout, Sim, Valid)
- Konfigurierbare Gewichte (by scope/name) → globaler Score
- Aggregation + Report

API
- Paket: `LossPacket {scope, name, value, weight=1.0, context_ref?, meta?}`
- JSONL-Sink pro Stufe: `loss.jsonl` (eine Zeile pro Packet)

Konfiguration
- Datei: `configs/loss/global.yaml` (oder JSON) mit Schema:
  - `weights.<scope>.<name>` – Gewicht pro Loss‑Name im Scope
  - `weights.<scope>.*` – Default‑Gewicht pro Scope

Emission (lokale Losses)
- Analyse (`fabanal`): `unknown_values`, `warnings`
- Prozess (`fabplan build`): `makespan_s`
- Layout (`fabscene layout`): `collisions_count`, `total_route_length_m`
- Simulation (`fabsim run`): `cycle_time_s` (fallback `sim_time_s`), `drop_rate_pct` (fallback 0)
- Validierung (`fabval check`): `violation_count`

Aggregation
- CLI: `python3 scripts/fabopt report -o out/opt --config configs/loss/global.yaml \
    out/analysis/loss.jsonl out/process/loss.jsonl out/scene/loss.jsonl out/sim/loss.jsonl out/validation/loss.jsonl`
- Output: `out/opt/loss_report.json` – `per_scope`, `per_name`, `total`

Erweiterungen
- Cross‑Losses (z. B. Layout→Sim Stau): zusätzliche Pakete mit `scope: cross`
- Sensitivitätsanalyse: Variation der Gewichte (`sweep`) und Pareto‑Fronten
- SLA‑Konfiguration: Ziel‑Zyklenzeit, Max‑Fläche etc. als Normalisierer


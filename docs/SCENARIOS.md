Szenario-Generator & Sweeps (E4/E5)
===================================

Ziele
- Domain‑Randomization für robuste Bewertung: viele Varianten mit leichten Perturbationen
- Kennzahlen ableiten (z. B. Zykluszeit‑Mittel, Jam‑Rate, Pass‑Rate)

Konzept
- Graph‑Params variieren (z. B. `speed_mps` skaliert, `width_m` ± Noise)
- Layout‑Abstand (Gap) variieren und Zellen entlang X verschieben
- Simulation deterministisch ablaufen lassen; Jam‑Event bei >1.5× erwarteter Taktzeit

CLI
- `python3 scripts/fabsim sweep <scene.json> <graph.json> -o out/sim_sweep --count 50 --speed-scale 0.8,1.2 --width-noise -0.05,0.05 --gap 0.3,1.0 [--criteria examples/validation/criteria.json] [--engine stub|pyb]`
- Outputs:
  - pro Fall: `case_XXX/{scene.json,graph.json,metrics.json,events.jsonl,trace.csv[,validation/report.json]}`
  - Aggregiert: `out/sim_sweep/results.json`, `out/sim_sweep/summary.json`

Metriken (E5)
- `avg_cycle_time_s`: Durchschnitt über Fälle (Fallback `sim_time_s`)
- `jam_rate`: Anteil Fälle mit mindestens einem `jam`‑Event
- `pass_rate_pct`: optional, wenn `--criteria` gesetzt (Validierungs‑PASS‑Quote)

Erweiterungen
- Parameter‑Sampler aus YAML (Ranges/Verteilungen) statt CLI‑Ranges
- Mehrfach‑Parts/Throughput pro Stunde, Staumodelle, Drop‑Events
- Verknüpfung mit Loss‑Plumbing (z. B. globaler Erwartungswert über Distribution)


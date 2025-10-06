ProcessGraph & Scheduling (C3/C4)
=================================

Ziele
- Aus Features + Katalog OperationCandidates generieren
- ProcessGraph bauen (Knoten=Operation, Kanten=Präzedenz)
- Greedy-Scheduling mit Ressourcen (Maschinen) → Start/Ende je Operation

CLI
- Build: `python3 scripts/fabplan build out/analysis/features.json -o out/process/`
  - schreibt: `candidates.json`, `graph.json`, `graph.dot`, `schedule.json`

Annahmen v1
- Kandidaten werden für `transport.surface` erzeugt (pro Teil, pro Conveyor‑Maschine)
- Dauer = `length_m / speed_mps`; Standardlänge 2.0 m; Breite = `width_m(part)+0.1`, alles innerhalb Maschinen‑Ranges geclamped
- Graph v1 ohne Präzedenzkanten (einzelne Operation je Part)
- Scheduler: Kahn‑Topo + frühester Maschinen‑Slot (Greedy)

Dateiformate
- `candidates.json`: `{ candidates: [ {op_id, part_id, capability, machine_id, params, duration_s, cost, risk}, ... ] }`
- `graph.json`: `{ nodes: [ {id, part_id, capability, machine_id, duration_s, params}, ... ], edges: [ {src, dst}, ... ] }`
- `schedule.json`: `{ ops: [ {op_id, machine_id, start_s, end_s}, ... ], makespan_s }`

Erweiterungen
- C2: Mehr Kandidaten (cut/drill/assemble) aus Regeln + Features
- Präzedenz: BOM/Operationen (z. B. cut → drill → assemble → transport)
- Batching + Pufferspeicher, Maschinen‑Setupzeiten, Prioritäten


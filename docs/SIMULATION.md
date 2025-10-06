Simulation (E1–E3)
==================

Ziele
- Importer v1: Szene/Graph → interne Welt (Conveyor‑Segmente aus Work‑Cells/Params)
- Runner v1: diskrete Schritte, Fluss eines Parts entlang der Route
- Events: Lichtschranken (`in`/`out`), `enter_cell`/`exit_cell`, `complete`

CLI
- `python3 scripts/fabsim run out/scene/scene.json out/process/graph.json -o out/sim/ --steps 1000 --dt 0.02 [--engine stub|pyb]`
- Outputs: `events.jsonl` (JSON‑Lines), `metrics.json` (sim_time, steps, completed), `trace.csv`

Importer (v1)
- Quelle: `SceneLayout` (`scene.json`) + `process/graph.json`
- Für jede Work‑Cell mit Capability `transport.surface` wird ein Conveyor gebaut
- Parametrisierung: `speed_mps`, `width_m` aus Graph‑Node‑Params; `in`/`out` aus IO‑Ports
- Route: Sortiert nach `in.x` → lineare Kette

Runner (v1)
- Engine: `stub` (standard) oder `pyb` (PyBullet, optional; fällt auf stub zurück, wenn nicht verfügbar)
- Spawnt 1 Part an der ersten Zelle; Position = `in`
- Pro Schritt: `progress += speed*dt`; Events bei `in`/`out`; am Ende `complete`
- Jam‑Heuristik: `jam`‑Event bei `t > 1.5 * expected_cycle_time`
- Deterministisch; `dt` und Schritte konfigurierbar

Events (v1)
- `sensor`: Lichtschranken an Ports (`<cell>.in`, `<cell>.out`)
- `enter_cell`/`exit_cell`: Betreten/Verlassen einer Zelle
- `jam`: Timeout über erwarteter Taktzeit
- `complete`: Part hat letzte Zelle verlassen

Erweiterungen
- PyBullet‑Importer + Kollisionsformen aus GLTF, Mehrfach‑Parts, Queues/Staus, Kontakt‑/Drop‑Events
- Szenario‑Generator (Seeds, Parameter‑Jitter), Video/MP4 Export via ffmpeg/Matplotlib

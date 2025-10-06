Layout & IO-Routing (D2/D3)
===========================

Ziele
- Platzierung von Work-Cells aus dem ProcessGraph (Heuristik v1)
- IO-Routing zwischen Zellen (einfach: gerade Verbindungen)
- AABB-Kollisionstest (harte Kollisionen vermeiden)

CLI
- `python3 scripts/fabscene layout out/process/graph.json -o out/scene/`
  - Schreibt: `scene.json`, `placed.json`, `routes.json`, `collisions.json` und optional `preview.png`

Heuristik v1
- Sequenzielle Anordnung entlang X (0.5 m Gap, konfigurierbar via `--gap`)
- Größenabschätzung je Capability:
  - `transport.surface`: `size_m = [length_m, width_m, 1.2]`
- IO-Ports:
  - `transport.surface`: `in` am Min‑X, `out` am Max‑X

Routing v1
- Sortiert Zellen nach X und verbindet `out`→`in` der Nachbarn (2D Polyline, min_radius=0.5 als Metadatum)
- Wenn nur eine Zelle vorhanden ist, entstehen keine Routen

Kollisionstest
- Paarweiser AABB‑Check der Work‑Cells; bei Detektion wird die nachfolgende Zelle nach vorn geschoben bis Gap erfüllt
- Report: `collisions.json` (sollte leer sein)

Erweiterungen
- Gitter-/Zonen‑Placement, Serviceabstände, Orientierung (Yaw) optimieren
- Router mit Hindernis‑Vermeidung und Krümmungsgrenzen (z. B. Dubins/Pure‑Pursuit)
- Kollisionstest auch für Routen (Puffer um Linien) und No‑Go‑Zonen berücksichtigen


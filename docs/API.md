HTTP API (I3)
=============

Ziel
- Orchestrierung per REST: Analyse, Synth, Plan, Layout, Simulation, Validation, Loss‑Report.

Server
- App: `api/server.py` (FastAPI)
- Start: `python3 scripts/api_server.py` (erfordert `pip install fastapi uvicorn`)
- Docs/Swagger: `http://127.0.0.1:8000/docs`

Endpoints
- `GET /health` → `{status:'ok', time}`
- `POST /analyse` → Body `{product_spec, materials_db_path?}` ⇒ `{features, summary}`
- `POST /synth` → Body `{request}` (SynthesisRequest) ⇒ SynthesisResponse
- `POST /plan` → Body `{features, capabilities_path?, catalog_path?}` ⇒ `{candidates, graph, schedule}`
- `POST /layout` → Body `{graph, gap_m?}` ⇒ `{scene, placed, collisions, routes}`
- `POST /simulate` → Body `{scene, graph, steps?, dt?, engine?}` ⇒ `{metrics}`
- `POST /validate` → Body `{sim_metrics, scene?, criteria_path?}` ⇒ Validation‑Report
- `POST /loss/report` → Body `{inputs:[loss.jsonl...], config_path?}` ⇒ Loss‑Report

Hinweise
- Einige Endpunkte schreiben temporär nach `/tmp` um bestehende Datei‑APIs zu verwenden.
- `engine` unterstützt `stub` (default) und `pyb` (PyBullet, optional installiert).


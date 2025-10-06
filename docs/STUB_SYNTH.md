Stub Synth (parametrische Primitive) + CAS Cache
================================================

Ziele
- Parametrische Primitive (zuerst: conveyor) offline erzeugen
- Content Addressed Storage (CAS) für deterministische Caches
- CLI (`scripts/fabgen`) und minimaler HTTP-Server (`scripts/synth_server.py`)

Verzeichnisse
- CAS Root: `data/cache/mesh/<hash>/`
- Schemas: `schemas/synth/*.json`
- OpenAPI: `docs/openapi/synth.yaml`

CLI Nutzung
- Anfrage als Gesamt-Request:
  - `python3 scripts/fabgen synth --request examples/api/synth.request.conveyor.json`
- Anfrage zusammensetzen (Type + Params + Materials):
  - `python3 scripts/fabgen synth --type conveyor --params examples/api/conveyor.params.json --materials examples/api/materials.conveyor.json`
- Fähigkeiten anschauen:
  - `python3 scripts/fabgen capabilities`
- CAS-Pfad für eine Request-Datei:
  - `python3 scripts/fabgen hash examples/api/synth.request.conveyor.json`
  - `python3 scripts/fabgen cas-path <hash>`

HTTP Server
- Start: `python3 scripts/synth_server.py --host 127.0.0.1 --port 8080`
- Endpunkte: `/health`, `/version`, `/capabilities`, `/synth`

Ausgabe
- Mesh: glTF 2.0 (`conveyor.gltf` + `conveyor.bin`) mit Rechteckprisma
- Semantik: `io_ports` (Eingang/Ausgang), `mount_points` (zwei Motorpunkte)
- Response: `mesh_uri: cas://mesh/<hash>/conveyor.gltf`

Validierung
- `pip install jsonschema`
- `python3 scripts/validate_examples.py`


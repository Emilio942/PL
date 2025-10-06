Alles klar. Ich baue dir jetzt eine **sehr detaillierte, ausführliche Aufgabenliste** – mit **Annahmen (klar markiert)**, **Artefakten**, **Done-Kriterien**, **Abhängigkeiten** und **CLI-Schnittstellen**. Wir gehen **von einem externen Synth-System** für die Objekterzeugung aus (Generator als Service). Fokus: **Analyse** vorne stark, **Validierung** als eigener Block, **Loss-Plumbing** sauber.

---

# Annahmen (damit wir präzise sind)

* **Ich vermute:** Du willst *jetzt* kein eigenes 3D-Generationsmodell trainieren, sondern **ein bestehendes Tool/Service** anbinden (Synth-Service).
* **Ich vermute:** Simulation startet pragmatisch mit **PyBullet** (später austauschbar).
* **Ich vermute:** Eingangsdaten sind **CAD/Spec + BOM** *oder* ein vereinfachtes **ProductSpec JSON**.

---

# Gesamt-Pipeline (kurz)

Analyse → (Synth-Service) → Layout/Verwalter → Prozess-Planung → Simulation → **Validierung** → Loss-Plumbing (lokal/cross/global) → Daten/Curriculum → Orchestrierung → Evaluation/Audit.

---

# Phase A — **Contract-First** für den externen Synth-Service

**Ziel:** Stabile, prüfbare Schnittstelle zum Generator.

**A1. OpenAPI / JSON-Schemas definieren**

* `SynthesisRequest`: part/material, constraints, semantic\_tags\_needed, seed
* `SynthesisResponse`: mesh\_uri, gltf\_extras (io\_ports, mount\_points), qc\_flags
  **Artefakte:** `docs/openapi/synth.yaml`, `schemas/synth/*.json`
  **Done:** Schema-Validator schlägt an bei Fehlern; Beispiel-Roundtrip grün.

**A2. Health/Version/Capabilities**

* Endpunkte: `/health`, `/version`, `/capabilities` (welche Objekttypen, Parameter-Ranges)
  **Done:** CLI `fabgen ping` zeigt Status „ok“, Version, unterstützte Typen.

**A3. Idempotenz & Caching (CAS)**

* Content-Hash aus Request; lokaler Cache (`/data/cache/mesh/<hash>.glb`)
  **Done:** Doppelanfragen → Cache-Hit ≤ 50 ms.

**A4. Fehlertoleranz & Timeouts**

* Retries mit Backoff, Circuit-Breaker, Fallback („stub component“)
  **Done:** Service-Ausfall → Pipeline bricht *kontrolliert* mit Fehlermeldung ab.

**A5. Sandbox-Stub**

* Lokaler **Fake-Synth** (parametrische Primitive) für Offline-Tests
  **Done:** `fabgen synth --stub conveyor ...` liefert gültige GLB + Semantik.

---

# Phase B — **Analyse** (Produkt/Material → DataPoints)

**Ziel:** Aus Spezifikation belastbare **Datenpunkte** erzeugen, die **Planer** und **Layout** steuern.

**B1. Ingest**

* CAD (STEP/GLTF) + BOM oder `ProductSpec.json` laden
  **Artefakte:** `libs/ingest/`, `examples/product_A/*`
  **Done:** Parser liefert `PartSpec[]`.

**B2. Feature-Extract**

* Maße, Toleranzen, Massenschwerpunkt, Auflageflächen, Greifkanten
  **Done:** `analysis/features.json` mit geprüften Einheiten.

**B3. Materialdaten**

* Datenbank (Kunststoff/Metall): Dichte, E-Modul, Reibung, Temp-Fenster, Schmelz/Erweichung
  **Done:** `materials.db.json` + Lookup-Tests.

**B4. Herstellbarkeit/Join-Methoden**

* Regeln: „Material X → Verfahren {Spritzen, Schneiden, Kleben…}“
  **Done:** `manufacturability_report.json` mit **Confidence** je Methode.

**B5. Unsicherheit/Qualität**

* Jeder DataPoint mit `value, unit, sigma, source`
  **Done:** OOD-Check (außerhalb Datenbankbereich → Warnung).

**B6. Analyse-Loss (L\_ANALYSE)**

* Unvollständige Daten, zu hohe Unsicherheit, Regelkonflikte
  **Done:** Metriken im Report; Schwellwerte konfigurierbar.

---

# Phase C — **Prozess-Planer** (Aufteiler)

**Ziel:** Von DataPoints/Parts → **ProcessGraph** (Operationen, Reihenfolgen).

**C1. Capabilities-Katalog**

* Maschinen-Fähigkeiten als einfache Regeln (cut, drill, transport…)
  **Artefakte:** `ontology/capabilities.md`, `machine_catalog.json`
  **Done:** Linter prüft Regelkonsistenz.

**C2. OperationCandidates**

* Für jeden Part Kandidatschritte mit Kosten/Time/Fehler-Risiko
  **Done:** `process/candidates.json`.

**C3. Graph-Synthese**

* Knoten=Operation, Kanten=Präzedenz; topologisch sortierbar
  **Done:** `process/graph.json` + DOT.

**C4. Scheduling v1**

* Greedy/critical-path; Batching; einfache Puffer
  **Done:** `schedule.json` mit Start/Ende je Operation.

**C5. Planer-Loss (L\_PROCESS)**

* Capability-Verletzung, Deadlocks, Pufferüberlauf, SLA-Miss
  **Done:** Metrikreport + Gegenbeispiele.

---

# Phase D — **Verwalter / Layout**

**Ziel:** Komponenten platzieren, IO-Ports routen, Regeln einhalten.

**D1. Hallenmodell & Zonen**

* `SceneLayout`: work\_cells, no\_go\_zones, Wege
  **Done:** JSON + Visual-Dump (PNG).

**D2. Platzierung Heuristik v1**

* Eingänge→Ausgänge, Serviceabstand, Flussrichtung
  **Done:** `layout/placed.json` kollisionsfrei (AABB-Check).

**D3. IO-Routing**

* Förderband-Trassen mit min. Krümmung, min. Radius
  **Done:** `layout/routes.json`; 0 harte Kollisionen.

**D4. Layout-Loss (L\_LAYOUT)**

* Gesamtweg, Kurven, Serviceabstand, Durchgänge blockiert
  **Done:** Report mit Schwellen-Vergleich.

---

# Phase E — **Simulation**

**Ziel:** Physik prüfen (fallen, stauen, greifen), Takt ermitteln.

**E1. Importer**

* GLTF + Semantik → Kollisionsformen, Joints, Antriebe
  **Done:** 3 Beispiel-Komponenten laden ohne Warnungen.

**E2. Szenen-Runner**

* Lädt `SceneLayout` + `ProcessGraph`, treibt Aktoren
  **Done:** `fabsim run …` erzeugt Log & MP4.

**E3. Sensoren & Events**

* Lichtschranke, Greif-Kontakt, Stau-Detektor, Drop-Event
  **Done:** Event-Bus + Topics.

**E4. Szenario-Generator**

* Zufällige Toleranz-/Friction-Variationen (Domain-Randomization)
  **Done:** 50 Seeds generieren.

**E5. Sim-Loss (L\_SIM)**

* Drop-Rate, Stau-Zeit, Fehlgriff-Quote, Zykluszeit-Overrun
  **Done:** Report mit Pass/Fail.

---

# Phase F — **Validierung (QA/Safety)** — *eigener Block*

**Ziel:** Harte Akzeptanzkriterien & Regressionen.

**F1. Akzeptanzkatalog**

* z. B. Drop-Rate < 1 %, Takt ≤ X s, Serviceabstand ≥ Y, Sicherheitszonen ok
  **Artefakte:** `validation/criteria.yaml`
  **Done:** Parser + strikte Prüfung.

**F2. Regressionssuite**

* Fixierte Seeds/Layouts/Produkte → Gold-Metriken
  **Done:** `fabval run` vergleicht gegen Gold.

**F3. Sicherheitsregeln**

* Max. Greifer-Kraft an Personenzone, Not-Stopp-Zonen, Fluchtwege
  **Done:** Verletzung → sofort FAIL.

**F4. Property-/Metamorphe Tests**

* „Skaliere Produkt um 5 % → Verhalten robust?“
  **Done:** 10 vordefinierte metamorphe Checks.

**F5. Validierungs-Loss (L\_VALID)**

* Anzahl/Ausmaß Regelverletzungen
  **Done:** Report + Root-Cause-Links.

---

# Phase G — **Loss-Plumbing** (lokal/cross/global)

**Ziel:** Einheitliche Sammlung, Cross-Bezüge, **Über-Loss**.

**G1. Loss-API**

* `LossPacket {scope, name, value, weight, context_ref}`
  **Done:** Alle Module liefern Packets.

**G2. Lokale Losses**

* L\_ANALYSE, L\_PROCESS, L\_LAYOUT, L\_SIM, L\_VALID
  **Done:** Standard-Namen/Einheiten.

**G3. Cross-Losses**

* z. B. Layout→Sim (Stau), Planer→Sim (unrealistischer Durchsatz)
  **Done:** Ursache-Kette im Report.

**G4. Globaler Loss (L\_GLOBAL)**

* gewichtete Summe: Kosten, Zeit, Sicherheit, Fläche, Robustheit
  **Artefakte:** `configs/loss/global.yaml`
  **Done:** Sensitivitäts-Test über Gewichte.

---

# Phase H — **Daten & Curriculum**

**Ziel:** Korpus, Versionierung, selbstgesteuerte Schwierigkeits-Stufen.

**H1. Synth-Korpus**

* Alle erzeugten Komponenten/Szenen versioniert (DVC/Git-LFS)
  **Done:** `dvc.yaml` + Remotes.

**H2. Curriculum Levels**

* L1: Linie; L2: Kurven; L3: Gabelungen; L4: Greifer-Timing
  **Done:** `configs/curriculum.yaml`.

**H3. Self-Paced**

* Nachziehen schwerer Beispiele (hohes L\_SIM/L\_VALID)
  **Done:** Selektor-Script.

**H4. Data Cards**

* Für jeden Split: Herkunft, Annahmen, Grenzen
  **Done:** `reports/datacard_*.md`.

---

# Phase I — **Orchestrierung**

**Ziel:** Alles per CLI/API reproduzierbar.

**I1. CLI-Kommandos**

* `fabanal`, `fabgen`, `fabplan`, `fabscene`, `fabsim`, `fabval`, `fabopt`
  **Done:** `--help` + Beispiele.

**I2. Pipelines (YAML)**

* E2E: ProductSpec → Reports
  **Done:** `scripts/run_e2e.sh configs/mvp.yaml`.

**I3. API (FastAPI)**

* `/analyse`, `/synth`, `/plan`, `/layout`, `/simulate`, `/validate`, `/report`
  **Done:** OpenAPI + 3 E2E-Tests.

**I4. Repro/Container**

* Dockerfile, feste Seeds, Config-Hash im Report
  **Done:** Build + Run dokumentiert.

---

# Phase J — **Evaluation & Audit**

**Ziel:** KPIs, Vergleich gegen Baselines, Auditierbarkeit.

**J1. KPI-Set**

* Zykluszeit, WIP, Energie grob, Fläche, Fehlgriffe, Stau
  **Done:** `docs/metrics.md` + Plot-Exports.

**J2. Baselines**

* Hand-Layouts/-Prozesse klein → Sollwerte
  **Done:** Vergleichstabellen.

**J3. Stress-Szenarien**

* Ausfälle, Spitzenlast, Produkt-Varianz
  **Done:** `tests/stress/*.yaml` alle grün.

---

## Wichtige **Artefakte & Schemas** (minimal, damit es sofort klar ist)

**ProductSpec (vereinfacht)**

```json
{
  "id": "prod_A",
  "bom": [{"part_id":"p1","qty":1}],
  "parts": [
    {"id":"p1","material":"ABS","dims_mm":[120,60,30],"tolerance":"med"}
  ],
  "demand_per_hour": 40
}
```

**DataPoint (Analyse)**

```json
{
  "name":"friction_coefficient",
  "value":0.45,
  "unit":"-",
  "sigma":0.05,
  "source":"materials.db",
  "applies_to":"p1"
}
```

**ValidationCriteria**

```json
{
  "limits":{
    "drop_rate_pct":{"max":1.0},
    "cycle_time_s":{"max":8.0},
    "service_clearance_mm":{"min":600}
  },
  "safety_rules":["no_go_zone_violation==0","emergency_access==true"]
}
```

**SynthesisRequest / Response (an externen Service)**

```json
{
  "type":"conveyor",
  "params":{"length_m":2.0,"width_m":0.6,"speed_mps":0.8},
  "semantic_tags":["transport.surface","io.in","io.out"],
  "materials":{"frame":"steel","belt":"pu"},
  "seed":1337
}
```

```json
{
  "mesh_uri":"cas://mesh/6f9a.../conveyor.glb",
  "meta":{
    "io_ports":[{"name":"in","pose":[0,0,0]},{"name":"out","pose":[2.0,0,0]}],
    "mount_points":[{"name":"motor_left","pose":[0.1,0.2,0.0]}]
  },
  "qc_flags":{"self_intersection":false,"thin_walls":false}
}
```

---

## CLI-Skeleton (damit du sofort „knöpfeln“ kannst)

* `fabanal run examples/product_A/spec.json -o out/analysis/`
* `fabgen synth --type conveyor --params configs/conveyor.yaml --out out/assets/`
* `fabplan build out/analysis/features.json -o out/process/`
* `fabscene layout out/process/graph.json -o out/scene/`
* `fabsim run out/scene/scene.json out/process/graph.json -o out/sim/`
* `fabval check out/sim/report.json configs/validation/criteria.yaml -o out/validation/`
* `fabopt sweep configs/loss/global.yaml -o out/opt/`
* `fabreport make out/** -o reports/run_001.html`

---

## Sofort-Start: **Top-10 To-Dos (heute)**

1. **OpenAPI + JSON-Schemas** für Synth, ProductSpec, SceneLayout, ValidationCriteria.
2. **Stub-Synth** implementieren (parametrische Primitive) + **CAS-Cache**.
3. **Analyse-Ingest/Features** (B1/B2) – inkl. Materials-Lookup.
4. **Capabilities-Katalog** & Regel-Eval (C1).
5. **ProcessGraph** Builder + Greedy-Scheduler (C3/C4).
6. **Layout** Heuristik + IO-Routing (D2/D3) mit AABB-Kollisionstest.
7. **PyBullet-Importer** (E1) + **Runner** (E2) + **Events** (E3).
8. **Validation** Kriterien/Runner (F1/F2) – harte Gates.
9. **Loss-API** integrieren (G1–G4) – Log + globaler Score.
10. **E2E-Script** `scripts/run_e2e.sh` (I2) → erzeugt Report & Audit-Manifest.

---

### Warum diese Struktur „nicht verkackt“:

* **Analyse vorn**: Alles downstream hängt an guten DataPoints.
* **Validierung getrennt**: harte Gates, eigene Sicht, Rückkanten zu Generator/Layout/Planer.
* **Contract-first** zum externen Synth: stabil, testbar, austauschbar.
* **Loss-Plumbing**: lokal → cross → global, mit Root-Cause-Trace.
* **Repro/Orchestrierung**: ein Knopf, gleicher Run, auditierbar.

Wenn du willst, liefere ich dir im nächsten Schritt die **konkreten JSON-Schemas** (mit `required`, Typen, Enums) und die **Dateibaum-Vorlage** (Ordner & leere Dateien), sodass du es 1:1 in dein Repo kopieren kannst.

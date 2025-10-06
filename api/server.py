from __future__ import annotations
import json

import time
from pathlib import Path
from typing import Any, Dict, Optional

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from libs.ingest.product_spec import product_spec_from_dict
from libs.analysis.features import load_material_db, compute_features
from libs.planner.candidates import compute_candidates
from libs.planner.process_graph import build_graph_from_candidates
from libs.planner.scheduler import greedy_schedule
from libs.layout.placer import place_from_process
from libs.layout.router import build_routes
from fabgen_stub import synthesize
from libs.sim.runner import run as sim_run
from libs.validation.criteria import load_criteria
from libs.validation.runner import evaluate as val_evaluate
from libs.loss.aggregate import aggregate_losses
from libs.orchestrate.pipeline import run_pipeline, PipelineConfig


app = FastAPI(title="Fabrication Orchestrator API", version="0.1.0")


class AnalyseRequest(BaseModel):
    product_spec: Dict[str, Any]
    materials_db_path: Optional[str] = Field(default="data/materials.db.json")


class AnalyseResponse(BaseModel):
    features: list[dict]
    summary: dict


@app.get("/health")
def health():
    return {"status": "ok", "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


@app.post("/analyse", response_model=AnalyseResponse)
def analyse(req: AnalyseRequest):
    try:
        schema_path = Path("schemas/product/product_spec.schema.json")
        spec = product_spec_from_dict(req.product_spec, schema_path=schema_path)
        mdb = load_material_db(Path(req.materials_db_path))
        res = compute_features(spec, mdb)
        return {"features": res["data_points"], "summary": res["summary"]}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


class SynthRequest(BaseModel):
    request: Dict[str, Any]


@app.post("/synth")
def synth(req: SynthRequest):
    try:
        resp = synthesize(req.request)
        return resp
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))


class PlanRequest(BaseModel):
    features: list[dict]
    capabilities_path: Optional[str] = Field(default="configs/plan/capabilities.json")
    catalog_path: Optional[str] = Field(default="configs/machines/machine_catalog.json")


@app.post("/plan")
def plan(req: PlanRequest):
    try:
        cand = compute_candidates(Path("/tmp/features.json").write_text(""), Path(req.capabilities_path), Path(req.catalog_path))  # type: ignore
    except Exception:
        # compute_candidates reads from file; adapt by writing temp
        tmp = Path("/tmp/api_features.json")
        tmp.write_text(__import__("json").dumps(req.features))
        cand = compute_candidates(tmp, Path(req.capabilities_path), Path(req.catalog_path))
    graph = build_graph_from_candidates(cand["candidates"])
    sched = greedy_schedule(graph)
    return {"candidates": cand["candidates"], "graph": graph.to_dict(), "schedule": sched.to_dict()}


class LayoutRequest(BaseModel):
    graph: dict
    gap_m: float = 0.5


@app.post("/layout")
def layout(req: LayoutRequest):
    placed = place_from_process(req.graph, gap_m=req.gap_m)
    scene = placed["scene"]
    routes = build_routes(scene)
    scene["routes"] = routes["routes"]
    return {"scene": scene, "placed": placed["placed"], "collisions": placed["collisions"], "routes": routes["routes"]}


class SimRequest(BaseModel):
    scene: dict
    graph: dict
    steps: int = 1000
    dt: float = 0.02
    engine: str = Field(default="stub", pattern="^(stub|pyb)$")


@app.post("/simulate")
def simulate(req: SimRequest):
    # Write temp files for runner
    import json as _json
    run_dir = Path("/tmp/api_sim")
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "scene.json").write_text(_json.dumps(req.scene))
    (run_dir / "graph.json").write_text(_json.dumps(req.graph))
    out_dir = run_dir / "out"
    sim_run(run_dir / "scene.json", run_dir / "graph.json", out_dir, steps=req.steps, dt=req.dt, engine=req.engine)
    metrics = _json.loads((out_dir / "metrics.json").read_text())
    return {"metrics": metrics}


class ValidateRequest(BaseModel):
    sim_metrics: dict
    scene: Optional[dict] = None
    criteria_path: str = Field(default="examples/validation/criteria.json")


@app.post("/validate")
def validate(req: ValidateRequest):
    import json as _json
    tmp_dir = Path("/tmp/api_val")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    (tmp_dir / "metrics.json").write_text(_json.dumps(req.sim_metrics))
    (tmp_dir / "events.jsonl").write_text("")
    scene_path = None
    if req.scene:
        scene_path = tmp_dir / "scene.json"
        scene_path.write_text(_json.dumps(req.scene))
    crit = load_criteria(Path(req.criteria_path))
    rep = val_evaluate(crit, tmp_dir, tmp_dir / "out", scene_path=scene_path)
    return rep


class LossReportRequest(BaseModel):
    inputs: list[str]
    config_path: str = Field(default="configs/loss/global.yaml")


@app.post("/loss/report")
def loss_report(req: LossReportRequest):
    out_dir = Path("/tmp/api_loss")
    rep = aggregate_losses([Path(p) for p in req.inputs], Path(req.config_path), out_dir)
    return rep


class RunRequest(BaseModel):
    product_spec: Dict[str, Any]
    materials_db_path: Optional[str] = "data/materials.db.json"
    capabilities_path: Optional[str] = "configs/plan/capabilities.json"
    catalog_path: Optional[str] = "configs/machines/machine_catalog.json"
    criteria_path: Optional[str] = "examples/validation/criteria.json"
    loss_config_path: Optional[str] = "configs/loss/global.yaml"
    engine: Optional[str] = "stub"
    steps: Optional[int] = 1000
    dt: Optional[float] = 0.02
    run_name: Optional[str] = "api"


@app.post("/run")
def run(req: RunRequest):
    cfg = PipelineConfig(
        materials_db_path=Path(req.materials_db_path),
        capabilities_path=Path(req.capabilities_path),
        catalog_path=Path(req.catalog_path),
        criteria_path=Path(req.criteria_path),
        loss_config_path=Path(req.loss_config_path),
        engine=req.engine or "stub",
        steps=int(req.steps or 1000),
        dt=float(req.dt or 0.02),
        run_name=req.run_name or "api",
    )
    res = run_pipeline(req.product_spec, cfg)
    return res


def _render_report_html(run_dir: Path) -> str:
    import html as _html
    import os as _os
    def _load(path: Path) -> dict:
        try:
            return json.loads(path.read_text())
        except Exception:
            return {}
    vrep = _load(run_dir / "validation" / "report.json")
    mrep = _load(run_dir / "sim" / "metrics.json")
    lrep = _load(run_dir / "opt" / "loss_report.json")
    title = f"Run Report — {run_dir.name}"
    sim_completed = mrep.get("completed")
    cycle = mrep.get("cycle_time_s", mrep.get("sim_time_s"))
    vpass = vrep.get("pass")
    gl = lrep.get("total")
    per_scope = lrep.get("per_scope", {})
    per_name = lrep.get("per_name", {})
    def _human(v: Any) -> str:
        if isinstance(v, float):
            return f"{v:.3f}" if abs(v) < 1000 else f"{v:,.0f}"
        return str(v)
    scope_rows = "".join(f"<tr><td>{_html.escape(s)}</td><td class=val>{_human(v)}</td></tr>" for s, v in per_scope.items())
    name_rows = "".join(f"<tr><td>{_html.escape(k)}</td><td class=val>{_human(v)}</td></tr>" for k, v in per_name.items())
    html_doc = f"""<!doctype html><html><head><meta charset='utf-8'/><title>{_html.escape(title)}</title>
    <style>body{{font-family:system-ui,Segoe UI,Roboto,sans-serif;margin:24px;color:#222}}h1{{margin-bottom:8px}}h2{{margin-top:24px}}table.kv th{{text-align:left;padding-right:12px}}table.data{{border-collapse:collapse}}table.data th,table.data td{{border:1px solid #ddd;padding:6px 8px}}table.data th{{background:#f7f7f7}}td.val{{text-align:right}}section{{margin-bottom:24px}}</style>
    <base href='{_html.escape(_os.path.relpath(run_dir, run_dir))}/'></head><body>
    <h1>{_html.escape(title)}</h1><div class='meta'>Source: {_html.escape(str(run_dir))}</div>
    <section><h2>Summary</h2><table class=kv>
    <tr><th>Run</th><td>{_html.escape(run_dir.name)}</td></tr>
    <tr><th>Completed</th><td>{'Yes' if sim_completed else 'No'}</td></tr>
    <tr><th>Cycle Time [s]</th><td>{_human(cycle)}</td></tr>
    <tr><th>Validation</th><td>{'PASS' if vpass else 'FAIL'}</td></tr>
    <tr><th>Global Loss</th><td>{_human(gl)}</td></tr>
    </table></section>
    <section><h2>Losses</h2><h3>By Scope</h3><table class=data><thead><tr><th>Scope</th><th>Loss</th></tr></thead><tbody>{scope_rows}</tbody></table>
    <h3>By Name</h3><table class=data><thead><tr><th>Scope:Name</th><th>Loss</th></tr></thead><tbody>{name_rows}</tbody></table></section>
    </body></html>"""
    return html_doc


@app.get("/report/{run_id}")
def report(run_id: str):
    run_dir = Path("runs") / run_id
    if not run_dir.exists():
        raise HTTPException(status_code=404, detail="run not found")
    html = _render_report_html(run_dir)
    from fastapi.responses import HTMLResponse
    return HTMLResponse(content=html)

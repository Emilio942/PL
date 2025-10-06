from __future__ import annotations

import json
import time
import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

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
from libs.loss.api import LossEmitter, LossPacket
from libs.loss.aggregate import aggregate_losses


@dataclass
class PipelineConfig:
    materials_db_path: Path
    capabilities_path: Path
    catalog_path: Path
    criteria_path: Path
    loss_config_path: Path
    engine: str = "stub"
    steps: int = 1000
    dt: float = 0.02
    run_name: str = "api"


def _sha256(path: Path) -> Optional[str]:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except Exception:
        return None


def run_pipeline(product_spec: Dict[str, Any], cfg: PipelineConfig, base_dir: Optional[Path] = None) -> Dict[str, Any]:
    ts = time.strftime("%Y%m%d_%H%M%SZ", time.gmtime())
    run_id = f"run_{ts}"
    run_dir = (base_dir or Path("runs")) / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    # 1. Analysis
    schema_path = Path("schemas/product/product_spec.schema.json")
    spec = product_spec_from_dict(product_spec, schema_path=schema_path)
    mdb = load_material_db(cfg.materials_db_path)
    anal = compute_features(spec, mdb)
    a_dir = run_dir / "analysis"
    a_dir.mkdir(parents=True, exist_ok=True)
    (a_dir / "features.json").write_text(json.dumps(anal["data_points"], indent=2))
    (a_dir / "report.json").write_text(json.dumps(anal["summary"], indent=2))
    # losses (analysis)
    emitter = LossEmitter(a_dir / "loss.jsonl")
    unknown = sum(1 for dp in anal["data_points"] if dp.get("value") is None)
    warnings = len(anal.get("summary", {}).get("warnings", []))
    emitter.emit(LossPacket(scope="analysis", name="unknown_values", value=float(unknown)))
    emitter.emit(LossPacket(scope="analysis", name="warnings", value=float(warnings)))

    # 2. Process
    p_dir = run_dir / "process"
    p_dir.mkdir(parents=True, exist_ok=True)
    tmp_feat = p_dir / "features.json"
    tmp_feat.write_text(json.dumps(anal["data_points"]))
    cand = compute_candidates(tmp_feat, cfg.capabilities_path, cfg.catalog_path)
    (p_dir / "candidates.json").write_text(json.dumps(cand, indent=2))
    graph = build_graph_from_candidates(cand["candidates"])    
    (p_dir / "graph.json").write_text(json.dumps(graph.to_dict(), indent=2))
    (p_dir / "graph.dot").write_text("digraph ProcessGraph{}\n" if not graph.nodes else "\n")
    sched = greedy_schedule(graph)
    (p_dir / "schedule.json").write_text(json.dumps(sched.to_dict(), indent=2))
    # loss (process)
    LossEmitter(p_dir / "loss.jsonl").emit(LossPacket(scope="process", name="makespan_s", value=float(sched.makespan_s)))

    # 3. Layout
    l_dir = run_dir / "scene"
    l_dir.mkdir(parents=True, exist_ok=True)
    placed = place_from_process(graph.to_dict(), gap_m=0.5)
    scene = placed["scene"]
    routes = build_routes(scene)
    scene["routes"] = routes["routes"]
    (l_dir / "scene.json").write_text(json.dumps(scene, indent=2))
    (l_dir / "placed.json").write_text(json.dumps(placed["placed"], indent=2))
    (l_dir / "routes.json").write_text(json.dumps(routes, indent=2))
    (l_dir / "collisions.json").write_text(json.dumps({"collisions": placed["collisions"]}, indent=2))
    # losses (layout)
    import math
    total_len = 0.0
    for r in scene.get("routes", []) or []:
        wps = r.get("waypoints_m", [])
        for i in range(len(wps) - 1):
            x0, y0 = wps[i][0], wps[i][1]
            x1, y1 = wps[i+1][0], wps[i+1][1]
            total_len += math.hypot(x1 - x0, y1 - y0)
    em_l = LossEmitter(l_dir / "loss.jsonl")
    em_l.emit(LossPacket(scope="layout", name="collisions_count", value=float(len(placed["collisions"]))))
    em_l.emit(LossPacket(scope="layout", name="total_route_length_m", value=float(total_len)))

    # 4. Synthesis (optional for first node)
    assets = run_dir / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    if graph.nodes:
        n0 = graph.nodes[0]
        if n0.capability == "transport.surface":
            req = {
                "type": "conveyor",
                "params": n0.params,
                "semantic_tags": ["transport.surface", "io.in", "io.out"],
                "materials": {"frame": "steel", "belt": "pu"},
                "seed": 1337,
            }
            (assets / "synth.request.json").write_text(json.dumps(req, indent=2))
            try:
                resp = synthesize(req)
                (assets / "synth.response.json").write_text(json.dumps(resp, indent=2))
            except Exception:
                pass

    # 5. Simulation
    s_dir = run_dir / "sim"
    res = sim_run(l_dir / "scene.json", p_dir / "graph.json", s_dir, steps=cfg.steps, dt=cfg.dt, engine=cfg.engine)
    # emit sim losses
    try:
        mets = json.loads((s_dir / "metrics.json").read_text())
        ems = LossEmitter(s_dir / "loss.jsonl")
        ct = mets.get("cycle_time_s", mets.get("sim_time_s"))
        if ct is not None:
            ems.emit(LossPacket(scope="sim", name="cycle_time_s", value=float(ct)))
        ems.emit(LossPacket(scope="sim", name="drop_rate_pct", value=float(mets.get("drop_rate_pct", 0.0))))
    except Exception:
        pass

    # 6. Validation
    v_dir = run_dir / "validation"
    crit = load_criteria(cfg.criteria_path)
    val_evaluate(crit, s_dir, v_dir, scene_path=l_dir / "scene.json")

    # 7. Loss aggregation
    o_dir = run_dir / "opt"
    aggregate_losses([
        a_dir / "loss.jsonl",
        p_dir / "loss.jsonl",
        l_dir / "loss.jsonl",
        s_dir / "loss.jsonl",
        v_dir / "loss.jsonl",
    ], cfg.loss_config_path, o_dir)

    # 8. Audit manifest
    manifest = {
        "run_id": run_id,
        "run_name": cfg.run_name,
        "timestamp_utc": ts,
        "inputs": {
            "materials_db": {"path": str(cfg.materials_db_path), "sha256": _sha256(cfg.materials_db_path)},
            "capabilities": {"path": str(cfg.capabilities_path), "sha256": _sha256(cfg.capabilities_path)},
            "catalog": {"path": str(cfg.catalog_path), "sha256": _sha256(cfg.catalog_path)},
            "criteria": {"path": str(cfg.criteria_path), "sha256": _sha256(cfg.criteria_path)},
            "loss_config": {"path": str(cfg.loss_config_path), "sha256": _sha256(cfg.loss_config_path)},
        },
        "summary": {
            "sim_completed": res.completed,
            "sim_time_s": res.duration_s,
        }
    }
    (run_dir / "audit.json").write_text(json.dumps(manifest, indent=2))
    return {
        "run_id": run_id,
        "run_dir": str(run_dir),
        "audit": json.loads((run_dir / "audit.json").read_text()),
    }


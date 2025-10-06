from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Any, List


def _load(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text())


def _route_length(scene: Dict[str, Any]) -> float:
    total = 0.0
    for r in scene.get("routes", []) or []:
        wps = r.get("waypoints_m", [])
        for i in range(len(wps) - 1):
            x0, y0 = wps[i][0], wps[i][1]
            x1, y1 = wps[i+1][0], wps[i+1][1]
            dx, dy = x1 - x0, y1 - y0
            total += (dx * dx + dy * dy) ** 0.5
    return total


def _segment_speeds(graph: Dict[str, Any]) -> List[float]:
    speeds: List[float] = []
    for n in graph.get("nodes", []):
        if n.get("capability") == "transport.surface":
            p = n.get("params", {})
            sp = float(p.get("speed_mps", 0.8))
            speeds.append(sp)
    return speeds


def compute_cross(scene_path: Path, graph_path: Path, sim_metrics_path: Path) -> Dict[str, float]:
    scene = _load(scene_path)
    graph = _load(graph_path)
    mets = _load(sim_metrics_path)

    L = _route_length(scene)
    speeds = _segment_speeds(graph)
    if not speeds:
        return {
            "layout_route_length_m": L,
            "pred_cycle_time_s": 0.0,
            "sim_cycle_time_s": float(mets.get("cycle_time_s", mets.get("sim_time_s", 0.0))),
            "mismatch_s": float(mets.get("cycle_time_s", mets.get("sim_time_s", 0.0))),
        }
    # assume segments correspond to nodes in order; use harmonic mean speed for whole route as heuristic
    import math
    hm = len(speeds) / sum(1.0 / max(s, 1e-9) for s in speeds)
    pred_time = L / max(hm, 1e-9)
    sim_time = float(mets.get("cycle_time_s", mets.get("sim_time_s", pred_time)))
    mismatch = abs(sim_time - pred_time)
    return {
        "layout_route_length_m": L,
        "pred_cycle_time_s": pred_time,
        "sim_cycle_time_s": sim_time,
        "mismatch_s": mismatch,
    }


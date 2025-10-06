from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .criteria import Criteria


def _read_events(path: Path) -> List[Dict[str, Any]]:
    evs: List[Dict[str, Any]] = []
    if not path.exists():
        return evs
    with path.open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                evs.append(json.loads(line))
            except Exception:
                pass
    return evs


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text())


def _aabb_clearance(a_center: List[float], a_size: List[float], b_center: List[float], b_size: List[float]) -> float:
    # Minimal edge-to-edge distance in XY; negative implies overlap
    ax0 = a_center[0] - a_size[0] / 2.0
    ax1 = a_center[0] + a_size[0] / 2.0
    ay0 = a_center[1] - a_size[1] / 2.0
    ay1 = a_center[1] + a_size[1] / 2.0
    bx0 = b_center[0] - b_size[0] / 2.0
    bx1 = b_center[0] + b_size[0] / 2.0
    by0 = b_center[1] - b_size[1] / 2.0
    by1 = b_center[1] + b_size[1] / 2.0
    dx = max(0.0, max(ax0 - bx1, bx0 - ax1))
    dy = max(0.0, max(ay0 - by1, by0 - ay1))
    # If they overlap on one axis, clearance is distance on the other axis
    if dx > 0.0 and dy > 0.0:
        return (dx**2 + dy**2) ** 0.5
    return dx + dy


def _min_service_clearance_mm(scene: dict) -> Optional[float]:
    cells = scene.get("work_cells", [])
    if not cells:
        return None
    # min clearance between cells
    min_c = float("inf")
    for i in range(len(cells)):
        for j in range(i + 1, len(cells)):
            a = cells[i]["bounds_m"]
            b = cells[j]["bounds_m"]
            c = _aabb_clearance(a["center_m"], a["size_m"], b["center_m"], b["size_m"])
            min_c = min(min_c, c)
    # clearance to workspace bounds
    wb = scene.get("workspace_bounds_m")
    if wb:
        cx, cy, cz = wb.get("center_m", [0, 0, 0])
        sx, sy, sz = wb.get("size_m", [0, 0, 0])
        half_x, half_y = sx / 2.0, sy / 2.0
        for cell in cells:
            c = cell["bounds_m"]
            ccx, ccy, ccz = c.get("center_m", [0, 0, 0])
            csx, csy, csz = c.get("size_m", [0, 0, 0])
            # distances to each wall in XY
            d_left = (ccx - csx / 2.0) - (cx - half_x)
            d_right = (cx + half_x) - (ccx + csx / 2.0)
            d_bottom = (ccy - csy / 2.0) - (cy - half_y)
            d_top = (cy + half_y) - (ccy + csy / 2.0)
            min_c = min(min_c, d_left, d_right, d_bottom, d_top)
    if min_c == float("inf"):
        return None
    return max(0.0, min_c) * 1000.0


def _segment_intersect(p1: Tuple[float, float], p2: Tuple[float, float], q1: Tuple[float, float], q2: Tuple[float, float]) -> bool:
    def orient(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
    def on_seg(a, b, c):
        return min(a[0], b[0]) - 1e-9 <= c[0] <= max(a[0], b[0]) + 1e-9 and \
               min(a[1], b[1]) - 1e-9 <= c[1] <= max(a[1], b[1]) + 1e-9
    o1 = orient(p1, p2, q1)
    o2 = orient(p1, p2, q2)
    o3 = orient(q1, q2, p1)
    o4 = orient(q1, q2, p2)
    if (o1 == 0 and on_seg(p1, p2, q1)) or (o2 == 0 and on_seg(p1, p2, q2)) or (o3 == 0 and on_seg(q1, q2, p1)) or (o4 == 0 and on_seg(q1, q2, p2)):
        return True
    return (o1 > 0) != (o2 > 0) and (o3 > 0) != (o4 > 0)


def _routes_no_go_violations(scene: dict) -> int:
    routes = scene.get("routes", []) or []
    zones = scene.get("no_go_zones", []) or []
    if not routes or not zones:
        return 0
    # Build zone edges from polygon_m
    edges = []
    for z in zones:
        poly = z.get("polygon_m", [])
        if len(poly) < 2:
            continue
        for i in range(len(poly)):
            a = tuple(poly[i])
            b = tuple(poly[(i+1) % len(poly)])
            edges.append((a, b))
    v = 0
    for r in routes:
        wps = r.get("waypoints_m", [])
        for i in range(len(wps) - 1):
            p1 = (wps[i][0], wps[i][1])
            p2 = (wps[i+1][0], wps[i+1][1])
            for (q1, q2) in edges:
                if _segment_intersect(p1, p2, q1, q2):
                    v += 1
                    break
    return v


def _metrics(sim_dir: Path, scene_path: Optional[Path]) -> Dict[str, Any]:
    metrics: Dict[str, Any] = {}
    mpath = sim_dir / "metrics.json"
    if mpath.exists():
        metrics.update(_load_json(mpath))
    events = _read_events(sim_dir / "events.jsonl")
    t_start = next((e["t_s"] for e in events if e.get("type") == "enter_cell"), None)
    t_end = next((e["t_s"] for e in reversed(events) if e.get("type") == "complete"), None)
    if t_start is not None and t_end is not None:
        metrics["cycle_time_s"] = float(t_end) - float(t_start)
    else:
        metrics.setdefault("cycle_time_s", metrics.get("sim_time_s"))

    drops = sum(1 for e in events if e.get("type") == "drop")
    completes = sum(1 for e in events if e.get("type") == "complete")
    total = drops + completes if (drops + completes) > 0 else 1
    metrics["drop_rate_pct"] = 100.0 * drops / total

    if scene_path and scene_path.exists():
        scene = _load_json(scene_path)
        sc = _min_service_clearance_mm(scene)
        if sc is not None:
            metrics["service_clearance_mm"] = sc
        v = _routes_no_go_violations(scene)
        metrics["no_go_zone_violation"] = v
        # Simple emergency access heuristic: service clearance >= 600 mm
        if "service_clearance_mm" in metrics:
            metrics["emergency_access"] = metrics["service_clearance_mm"] >= 600.0
    return metrics


@dataclass
class Violation:
    name: str
    value: Any
    relation: str
    threshold: Any


def evaluate(criteria: Criteria, sim_dir: Path, out_dir: Path, scene_path: Optional[Path] = None) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    mets = _metrics(sim_dir, scene_path)
    violations: List[Violation] = []

    for name, lim in criteria.limits.items():
        if name not in mets:
            violations.append(Violation(name=name, value=None, relation="present", threshold=True))
            continue
        val = mets[name]
        if lim.min is not None:
            if lim.inclusive:
                ok = val >= lim.min
                rel = ">="
            else:
                ok = val > lim.min
                rel = ">"
            if not ok:
                violations.append(Violation(name=name, value=val, relation=rel, threshold=lim.min))
        if lim.max is not None:
            if lim.inclusive:
                ok = val <= lim.max
                rel = "<="
            else:
                ok = val < lim.max
                rel = "<"
            if not ok:
                violations.append(Violation(name=name, value=val, relation=rel, threshold=lim.max))

    # Safety rules are expressions over metrics; very simple eval context
    env = {k: mets.get(k) for k in mets.keys()}
    for expr in criteria.safety_rules:
        try:
            expr_py = (
                expr.replace(" true", " True").replace("true", "True")
                    .replace(" false", " False").replace("false", "False")
                    .replace("&&", " and ").replace("||", " or ")
            )
            ok = bool(eval(expr_py, {"__builtins__": {}}, env))
        except Exception:
            ok = False
        if not ok:
            violations.append(Violation(name=f"rule:{expr}", value=None, relation="==", threshold=True))

    report = {
        "pass": len(violations) == 0,
        "metrics": mets,
        "violations": [asdict(v) for v in violations],
        "limits": {k: asdict(v) for k, v in criteria.limits.items()},
        "safety_rules": criteria.safety_rules,
    }
    (out_dir / "report.json").write_text(json.dumps(report, indent=2))
    return report

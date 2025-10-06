from __future__ import annotations

from typing import Any, Dict, List, Tuple


def _port_pose(cell: Dict[str, Any], name: str) -> Tuple[float, float]:
    for p in cell.get("io_ports", []):
        if p.get("name") == name:
            pm = p.get("pose_m", {})
            return float(pm.get("x", 0.0)), float(pm.get("y", 0.0))
    raise KeyError(f"port '{name}' not found in cell {cell.get('id')}")


def build_routes(scene: Dict[str, Any]) -> Dict[str, Any]:
    cells = scene.get("work_cells", [])
    # sort by x center to define a linear flow
    cells_sorted = sorted(cells, key=lambda c: c.get("bounds_m", {}).get("center_m", [0, 0, 0])[0])
    routes: List[Dict[str, Any]] = []
    for i in range(len(cells_sorted) - 1):
        a = cells_sorted[i]
        b = cells_sorted[i + 1]
        ax, ay = _port_pose(a, "out")
        bx, by = _port_pose(b, "in")
        route = {
            "id": f"r_{a['id']}_to_{b['id']}",
            "waypoints_m": [[ax, ay, 0.0], [bx, by, 0.0]],
            "min_radius_m": 0.5,
        }
        routes.append(route)

    return {"routes": routes}


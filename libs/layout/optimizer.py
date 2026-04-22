from __future__ import annotations

import copy
import math
import numpy as np
from typing import Any, Dict, List, Tuple

from .aabb import Bounds3D, soft_aabb_penalty


def _get_center(cell: Dict[str, Any]) -> Tuple[float, float, float]:
    c = cell.get("bounds_m", {}).get("center_m", [0, 0, 0])
    return (float(c[0]), float(c[1]), float(c[2]))


def _set_center(cell: Dict[str, Any], center: Tuple[float, float, float]) -> None:
    old_c = _get_center(cell)
    dx = center[0] - old_c[0]
    dy = center[1] - old_c[1]
    dz = center[2] - old_c[2]
    
    cell["bounds_m"]["center_m"] = list(center)
    
    # Update io_ports by shifting them
    for port in cell.get("io_ports", []):
        p = port.get("pose_m", {})
        if "x" in p: p["x"] = float(p["x"]) + dx
        if "y" in p: p["y"] = float(p["y"]) + dy
        if "z" in p: p["z"] = float(p["z"]) + dz


def refine_layout_lagrangian(
    scene: Dict[str, Any],
    iterations: int = 100,
    learning_rate: float = 0.02,
    dual_step_size: float = 0.1,
) -> Dict[str, Any]:
    """
    Implements a rigorous Lagrangian Relaxation with Dual Ascent.
    Minimizes routing distance while resolving AABB overlaps by learning
    the optimal penalty weights (lambdas) for each constraint.
    """
    new_scene = copy.deepcopy(scene)
    cells = new_scene.get("work_cells", [])
    if not cells:
        return new_scene

    n = len(cells)
    # Dual variables (lambdas) for each pair (i, j)
    # These represent the 'force' needed to keep machines apart.
    lambdas = np.zeros((n, n))

    for it in range(iterations):
        forces = np.zeros((n, 3))

        # 1. Primal Step: Compute forces based on current lambdas
        # --- Attraction (Routing) ---
        for route in new_scene.get("routes", []):
            parts = route["id"].split("_")
            if len(parts) >= 4 and parts[0] == "r" and parts[2] == "to":
                id_a, id_b = parts[1], parts[3]
                idx_a = next((i for i, c in enumerate(cells) if c["id"] == id_a), -1)
                idx_b = next((i for i, c in enumerate(cells) if c["id"] == id_b), -1)
                if idx_a >= 0 and idx_b >= 0:
                    ca = np.array(_get_center(cells[idx_a]))
                    cb = np.array(_get_center(cells[idx_b]))
                    diff = cb - ca
                    dist = np.linalg.norm(diff) + 1e-9
                    # Spring force
                    f = (diff / dist) * 0.05 
                    forces[idx_a] += f
                    forces[idx_b] -= f

        # --- Repulsion (AABB with Dual Weights) ---
        for i in range(n):
            for j in range(i + 1, n):
                ba = Bounds3D(center_m=_get_center(cells[i]), size_m=tuple(cells[i]["bounds_m"]["size_m"]))
                bb = Bounds3D(center_m=_get_center(cells[j]), size_m=tuple(cells[j]["bounds_m"]["size_m"]))
                
                penalty = soft_aabb_penalty(ba, bb)
                
                if penalty > 0:
                    # 2. Dual Step: Update lambda based on violation (Subgradient Ascent)
                    lambdas[i, j] += dual_step_size * penalty
                    
                    # Apply repulsion force scaled by the learned lambda
                    ca, cb = np.array(ba.center_m), np.array(bb.center_m)
                    diff = ca - cb
                    direction = diff / (np.linalg.norm(diff) + 1e-9)
                    
                    # Force is proportional to lambda and penalty
                    repulsion = direction * lambdas[i, j] * penalty
                    forces[i] += repulsion
                    forces[j] -= repulsion

        # 3. Update Positions (Gradient Descent on Lagrangian)
        for i in range(n):
            c = np.array(_get_center(cells[i]))
            new_c = c + forces[i] * learning_rate
            _set_center(cells[i], tuple(new_c))

    # Re-route to match new positions
    from .router import build_routes
    routes_data = build_routes(new_scene)
    new_scene["routes"] = routes_data["routes"]

    return new_scene

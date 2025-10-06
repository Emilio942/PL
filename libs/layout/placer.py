from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

from .aabb import Bounds3D, aabb_intersect


@dataclass
class WorkCellPlaced:
    id: str
    bounds_m: Bounds3D
    io_ports: List[Dict[str, Any]]
    tags: List[str]


def _cell_size_for_node(node: Dict[str, Any]) -> Tuple[float, float, float]:
    cap = node.get("capability")
    params = node.get("params", {})
    if cap == "transport.surface":
        length = float(params.get("length_m", 2.0))
        width = float(params.get("width_m", 0.6))
        height = 1.2
        return (length, width, height)
    # default cell size
    return (1.5, 1.0, 2.0)


def _io_ports_for_node(node: Dict[str, Any], center: Tuple[float, float, float], size: Tuple[float, float, float]) -> List[Dict[str, Any]]:
    cap = node.get("capability")
    cx, cy, cz = center
    lx, wy, hz = size
    ports: List[Dict[str, Any]] = []
    if cap == "transport.surface":
        ports.append({"name": "in", "pose_m": {"x": cx - lx / 2.0, "y": cy, "yaw_deg": 0}})
        ports.append({"name": "out", "pose_m": {"x": cx + lx / 2.0, "y": cy, "yaw_deg": 0}})
    return ports


def place_from_process(graph: Dict[str, Any], gap_m: float = 0.5) -> Dict[str, Any]:
    nodes = graph.get("nodes", [])

    placed: List[WorkCellPlaced] = []
    # Lay out along X axis with gap
    cursor_x = 0.0
    for i, node in enumerate(nodes):
        size = _cell_size_for_node(node)
        if i == 0:
            center_x = 0.0
        else:
            center_x = cursor_x + gap_m + size[0] / 2.0
        cursor_x = center_x + size[0] / 2.0
        center = (center_x, 0.0, 0.0)
        bounds = Bounds3D(center_m=center, size_m=size)
        io_ports = _io_ports_for_node(node, center=center, size=size)
        tags = [node.get("capability", "cell")]
        placed.append(WorkCellPlaced(id=node["id"], bounds_m=bounds, io_ports=io_ports, tags=tags))

    # Collision check and resolve by pushing forward if needed
    changed = True
    while changed:
        changed = False
        for i in range(len(placed)):
            for j in range(i + 1, len(placed)):
                if aabb_intersect(placed[i].bounds_m, placed[j].bounds_m):
                    # push j forward minimally to clear + gap
                    gap = gap_m
                    sx = placed[j].bounds_m.size_m[0]
                    # set j center x just after i
                    xi_max = placed[i].bounds_m.center_m[0] + placed[i].bounds_m.size_m[0] / 2.0
                    new_cx = xi_max + gap + sx / 2.0
                    cx, cy, cz = placed[j].bounds_m.center_m
                    placed[j].bounds_m.center_m = (new_cx, cy, cz)
                    # update its io ports as well
                    node_j = next(n for n in nodes if n["id"] == placed[j].id)
                    placed[j].io_ports = _io_ports_for_node(node_j, center=placed[j].bounds_m.center_m, size=placed[j].bounds_m.size_m)
                    changed = True

    # Build SceneLayout dict
    min_x = min(b.bounds_m.min_corner()[0] for b in placed) if placed else -1
    max_x = max(b.bounds_m.max_corner()[0] for b in placed) if placed else 1
    width = 6.0
    height = 3.0
    margin = 1.0
    center = ((min_x + max_x) / 2.0, 0.0, 0.0)
    size = ((max_x - min_x) + margin * 2.0, width, height)

    scene = {
        "id": "auto_scene",
        "workspace_bounds_m": {"center_m": list(center), "size_m": list(size)},
        "work_cells": [
            {
                "id": p.id,
                "bounds_m": {"center_m": list(p.bounds_m.center_m), "size_m": list(p.bounds_m.size_m)},
                "io_ports": p.io_ports,
                "tags": p.tags,
            }
            for p in placed
        ],
        "no_go_zones": [],
        "routes": [],
    }

    # Export a simpler placed list too
    placed_json = [
        {
            "id": p.id,
            "center_m": list(p.bounds_m.center_m),
            "size_m": list(p.bounds_m.size_m),
            "io_ports": p.io_ports,
            "tags": p.tags,
        }
        for p in placed
    ]

    # Collisions report
    collisions: List[dict] = []
    for i in range(len(placed)):
        for j in range(i + 1, len(placed)):
            if aabb_intersect(placed[i].bounds_m, placed[j].bounds_m):
                collisions.append({"a": placed[i].id, "b": placed[j].id})

    return {
        "scene": scene,
        "placed": placed_json,
        "collisions": collisions,
    }


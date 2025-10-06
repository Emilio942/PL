from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from .world import Conveyor, SimWorld
from .events import Event


def _port(scene_cell: dict, name: str) -> tuple[float, float]:
    for p in scene_cell.get("io_ports", []):
        if p.get("name") == name:
            pm = p.get("pose_m", {})
            return float(pm.get("x", 0.0)), float(pm.get("y", 0.0))
    raise KeyError(f"port '{name}' not found in cell {scene_cell.get('id')}")


def build_world_from_scene(scene_path: Path, graph_path: Path, world: SimWorld) -> None:
    scene = json.loads(scene_path.read_text())
    graph = json.loads(graph_path.read_text())
    node_params: Dict[str, dict] = {n["id"]: n.get("params", {}) for n in graph.get("nodes", [])}

    # For each work_cell tagged as transport.surface, create a conveyor
    conveyors: List[str] = []
    for cell in scene.get("work_cells", []):
        tags = set(cell.get("tags", []))
        cid = cell.get("id")
        if "transport.surface" in tags or cid in node_params:
            try:
                in_xy = _port(cell, "in")
                out_xy = _port(cell, "out")
            except Exception:
                continue
            params = node_params.get(cid, {})
            speed = float(params.get("speed_mps", 0.8))
            width = float(params.get("width_m", 0.6))
            conv = Conveyor(id=cid, in_xy=in_xy, out_xy=out_xy, width_m=width, speed_mps=speed)
            world.add_conveyor(conv)
            conveyors.append(cid)

    # Define a default route: conveyors ordered by their input x position
    def in_x(cid: str) -> float:
        c = world.conveyors[cid]
        return c.in_xy[0]

    conveyors.sort(key=in_x)
    if conveyors:
        world.set_route(conveyors)
    else:
        world.bus.publish(Event(0.0, "warn", {"msg": "no conveyors found in scene"}))


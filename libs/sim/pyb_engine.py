from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any

from .events import EventBus
from .world import SimWorld


@dataclass
class PBRunResult:
    steps: int
    dt: float
    duration_s: float
    completed: bool


def run_pybullet(scene_path: Path, graph_path: Path, out_dir: Path, steps: int = 1000, dt: float = 0.02) -> PBRunResult:
    try:
        import pybullet as p  # type: ignore
    except Exception as e:  # pragma: no cover
        raise RuntimeError("pybullet is not installed") from e

    out_dir.mkdir(parents=True, exist_ok=True)

    # We still use our SimWorld kinematics for simplicity; pybullet used for stepping/timing/env
    bus = EventBus()
    bus.attach_jsonl(out_dir / "events.jsonl")
    world = SimWorld(bus)
    from .importer import build_world_from_scene
    build_world_from_scene(scene_path, graph_path, world)

    # Start physics server in DIRECT mode
    cid = p.connect(p.DIRECT)
    p.setGravity(0, 0, -9.81)

    world.spawn_part("p1")
    completed = False
    trace_rows = ["t_s,x_m,y_m\n"]
    for i in range(steps):
        world.step(dt)
        # Step physics to keep clocks aligned (no bodies used)
        p.stepSimulation()
        if world.part and world.part.pos_xy:
            x, y = world.part.pos_xy
            trace_rows.append(f"{world.t_s},{x},{y}\n")
        if bus.events and bus.events[-1].type == "complete":
            completed = True
            break

    metrics: Dict[str, Any] = {
        "completed": completed,
        "sim_time_s": world.t_s,
        "steps": i + 1,
        "dt": dt,
    }
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2))
    (out_dir / "trace.csv").write_text("".join(trace_rows))

    p.disconnect(cid)
    return PBRunResult(steps=i + 1, dt=dt, duration_s=world.t_s, completed=completed)


from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any

from .events import EventBus
from .world import SimWorld


@dataclass
class RunResult:
    steps: int
    dt: float
    duration_s: float
    completed: bool


def run(scene_path: Path, graph_path: Path, out_dir: Path, steps: int = 1000, dt: float = 0.02, engine: str = "stub") -> RunResult:
    from .importer import build_world_from_scene

    out_dir.mkdir(parents=True, exist_ok=True)
    if engine == "pyb":
        try:
            from .pyb_engine import run_pybullet  # type: ignore
            return run_pybullet(scene_path, graph_path, out_dir, steps=steps, dt=dt)
        except Exception:
            # Fallback to stub if pybullet not available or failed
            pass

    # Stub engine
    bus = EventBus()
    bus.attach_jsonl(out_dir / "events.jsonl")
    world = SimWorld(bus)
    build_world_from_scene(scene_path, graph_path, world)

    world.spawn_part("p1")
    completed = False
    trace_rows = ["t_s,x_m,y_m\n"]
    for i in range(steps):
        world.step(dt)
        if world.part and world.part.pos_xy:
            x, y = world.part.pos_xy
            trace_rows.append(f"{world.t_s},{x},{y}\n")
        # cheap completion check: last event type
        if bus.events and bus.events[-1].type == "complete":
            completed = True
            break

    # derive extra metrics from events
    jam_count = sum(1 for ev in bus.events if ev.type == "jam")
    jam_first = next((ev.t_s for ev in bus.events if ev.type == "jam"), None)

    metrics: Dict[str, Any] = {
        "completed": completed,
        "sim_time_s": world.t_s,
        "steps": i + 1,
        "dt": dt,
    }
    if jam_count:
        metrics["jam_count"] = jam_count
        metrics["jam_first_s"] = jam_first
    if not completed:
        metrics["drop_rate_pct"] = 100.0
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2))
    (out_dir / "trace.csv").write_text("".join(trace_rows))
    return RunResult(steps=i + 1, dt=dt, duration_s=world.t_s, completed=completed)

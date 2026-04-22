from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .events import Event, EventBus


@dataclass
class Conveyor:
    id: str
    in_xy: Tuple[float, float]
    out_xy: Tuple[float, float]
    width_m: float
    speed_mps: float
    variance: float = 0.0  # speed fluctuation

    def direction(self) -> Tuple[float, float]:
        x0, y0 = self.in_xy
        x1, y1 = self.out_xy
        dx, dy = (x1 - x0, y1 - y0)
        n = (dx**2 + dy**2) ** 0.5 or 1.0
        return (dx / n, dy / n)

    def length(self) -> float:
        x0, y0 = self.in_xy
        x1, y1 = self.out_xy
        return ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5


@dataclass
class Part:
    id: str
    pos_xy: Tuple[float, float]
    on_conveyor: Optional[str]
    progress_m: float = 0.0  # distance along current conveyor


class SimWorld:
    def __init__(self, bus: EventBus, seed: Optional[int] = None) -> None:
        self.bus = bus
        import random
        self.rng = random.Random(seed)
        self.conveyors: Dict[str, Conveyor] = {}
        self.route_order: List[str] = []  # ordered conveyor IDs that form a path
        self.part: Optional[Part] = None
        self.t_s: float = 0.0
        self._expected_cycle_time_s: Optional[float] = None

    def add_conveyor(self, conv: Conveyor) -> None:
        self.conveyors[conv.id] = conv

    def set_route(self, ids: List[str]) -> None:
        self.route_order = ids
        # precompute expected cycle time as sum(length/speed)
        t = 0.0
        for cid in ids:
            c = self.conveyors.get(cid)
            if c:
                spd = max(c.speed_mps, 1e-9)
                t += c.length() / spd
        self._expected_cycle_time_s = t

    def spawn_part(self, part_id: str) -> None:
        if not self.route_order:
            raise RuntimeError("route_order is empty")
        first = self.conveyors[self.route_order[0]]
        self.part = Part(id=part_id, pos_xy=first.in_xy, on_conveyor=first.id, progress_m=0.0)
        self.bus.publish(Event(self.t_s, "enter_cell", {"part": part_id, "cell": first.id}))
        self.bus.publish(Event(self.t_s, "sensor", {"name": f"{first.id}.in", "state": 1}))

    def step(self, dt: float) -> None:
        self.t_s += dt
        if not self.part:
            return
        p = self.part
        conv = self.conveyors[p.on_conveyor] if p.on_conveyor else None
        if not conv:
            return

        # apply stochastic speed
        effective_speed = conv.speed_mps
        if conv.variance > 0:
            effective_speed += self.rng.uniform(-conv.variance, conv.variance)

        p.progress_m += max(0, effective_speed) * dt
        if p.progress_m >= conv.length():
            # leave current conveyor
            p.pos_xy = conv.out_xy
            self.bus.publish(Event(self.t_s, "sensor", {"name": f"{conv.id}.out", "state": 1}))
            self.bus.publish(Event(self.t_s, "exit_cell", {"part": p.id, "cell": conv.id}))

            # move to next conveyor if available
            try:
                idx = self.route_order.index(conv.id)
            except ValueError:
                idx = -1
            if idx >= 0 and idx + 1 < len(self.route_order):
                nxt = self.conveyors[self.route_order[idx + 1]]
                p.on_conveyor = nxt.id
                p.progress_m = 0.0
                p.pos_xy = nxt.in_xy
                self.bus.publish(Event(self.t_s, "enter_cell", {"part": p.id, "cell": nxt.id}))
                self.bus.publish(Event(self.t_s, "sensor", {"name": f"{nxt.id}.in", "state": 1}))
            else:
                # end of route
                self.bus.publish(Event(self.t_s, "complete", {"part": p.id}))
                p.on_conveyor = None
        else:
            # move along conveyor
            dirx, diry = conv.direction()
            x0, y0 = conv.in_xy
            p.pos_xy = (x0 + dirx * p.progress_m, y0 + diry * p.progress_m)

        # Jam detection heuristic: exceed 1.5x expected cycle time without completion
        if self._expected_cycle_time_s and (not self.part or self.part.on_conveyor is not None):
            if self.t_s > 1.5 * self._expected_cycle_time_s:
                self.bus.publish(Event(self.t_s, "jam", {"reason": "timeout", "expected_s": self._expected_cycle_time_s}))

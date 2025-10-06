from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, List, Any

from .process_graph import ProcessGraph


@dataclass
class ScheduledOp:
    op_id: str
    machine_id: str
    start_s: float
    end_s: float


@dataclass
class Schedule:
    ops: List[ScheduledOp]
    makespan_s: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ops": [asdict(o) for o in self.ops],
            "makespan_s": self.makespan_s,
        }


def greedy_schedule(graph: ProcessGraph) -> Schedule:
    # Build adjacency and indegrees for topo ordering
    adj: Dict[str, List[str]] = {n.id: [] for n in graph.nodes}
    indeg: Dict[str, int] = {n.id: 0 for n in graph.nodes}
    node_map = {n.id: n for n in graph.nodes}
    for e in graph.edges:
        adj[e.src].append(e.dst)
        indeg[e.dst] += 1

    # Kahn's algorithm
    ready = [nid for nid, d in indeg.items() if d == 0]
    order: List[str] = []
    while ready:
        nid = ready.pop(0)
        order.append(nid)
        for v in adj[nid]:
            indeg[v] -= 1
            if indeg[v] == 0:
                ready.append(v)

    if len(order) != len(graph.nodes):
        # Cycle detected; fall back to input order
        order = [n.id for n in graph.nodes]

    # Resource timeline: earliest available per machine
    machine_time: Dict[str, float] = {}
    # Predecessor completion time per node
    pred_done: Dict[str, float] = {n.id: 0.0 for n in graph.nodes}
    for e in graph.edges:
        pred_done[e.dst] = 0.0  # initialize

    scheduled: List[ScheduledOp] = []
    for nid in order:
        n = node_map[nid]
        avail = machine_time.get(n.machine_id, 0.0)
        # earliest due to predecessors
        pred_end = 0.0
        for e in graph.edges:
            if e.dst == nid:
                # find pred end time in scheduled ops
                so = next((s for s in scheduled if s.op_id == e.src), None)
                if so:
                    pred_end = max(pred_end, so.end_s)
        start = max(avail, pred_end)
        end = start + n.duration_s
        scheduled.append(ScheduledOp(op_id=n.id, machine_id=n.machine_id, start_s=start, end_s=end))
        machine_time[n.machine_id] = end

    makespan = max((s.end_s for s in scheduled), default=0.0)
    return Schedule(ops=scheduled, makespan_s=makespan)


from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict, List, Any


@dataclass
class OpNode:
    id: str
    part_id: str
    capability: str
    machine_id: str
    duration_s: float
    params: Dict[str, Any]


@dataclass
class Edge:
    src: str
    dst: str


@dataclass
class ProcessGraph:
    nodes: List[OpNode]
    edges: List[Edge]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "nodes": [asdict(n) for n in self.nodes],
            "edges": [asdict(e) for e in self.edges],
        }


def build_graph_from_candidates(candidates: List[Dict[str, Any]]) -> ProcessGraph:
    # Pick minimal-cost candidate per part for now (single required op: transport)
    by_part: Dict[str, List[Dict[str, Any]]] = {}
    for c in candidates:
        by_part.setdefault(c["part_id"], []).append(c)

    nodes: List[OpNode] = []
    for part_id, lst in by_part.items():
        best = min(lst, key=lambda x: x.get("cost", x.get("duration_s", 0.0)))
        nodes.append(
            OpNode(
                id=best["op_id"],
                part_id=part_id,
                capability=best["capability"],
                machine_id=best["machine_id"],
                duration_s=float(best["duration_s"]),
                params=dict(best.get("params", {})),
            )
        )

    edges: List[Edge] = []  # no precedence constraints in v1
    return ProcessGraph(nodes=nodes, edges=edges)


def to_dot(graph: ProcessGraph) -> str:
    lines = ["digraph ProcessGraph {"]
    for n in graph.nodes:
        label = f"{n.id}\n{n.capability}@{n.machine_id}\\n{n.duration_s:.2f}s"
        lines.append(f'  "{n.id}" [label="{label}"];')
    for e in graph.edges:
        lines.append(f'  "{e.src}" -> "{e.dst}";')
    lines.append("}")
    return "\n".join(lines)


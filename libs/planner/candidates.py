from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List

from .capabilities import load_machine_catalog, Machine


@dataclass
class Candidate:
    op_id: str
    part_id: str
    capability: str
    machine_id: str
    params: Dict[str, Any]
    duration_s: float
    cost: float
    risk: float


def _load_features(path: Path) -> List[Dict[str, Any]]:
    data = json.loads(path.read_text())
    if not isinstance(data, list):
        raise ValueError("features.json must be a list of data points")
    return data


def _features_by_part(features: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for dp in features:
        pid = dp.get("applies_to")
        name = dp.get("name")
        if pid is None or name is None:
            continue
        out.setdefault(pid, {})[name] = dp.get("value")
    return out


def _gen_transport_candidates(part_id: str, feats: Dict[str, Any], machines: List[Machine]) -> List[Candidate]:
    # Defaults; can be amended by layout later
    default_length = 2.0  # meters
    margin_w = 0.1  # meters
    width = float(feats.get("width_m", 0.2)) + margin_w

    cands: List[Candidate] = []
    for m in machines:
        cap = next((c for c in m.capabilities if c.name == "transport.surface"), None)
        if not cap:
            continue
        # Clamp within machine ranges if provided
        def clamp(pname: str, value: float) -> float:
            r = cap.params.get(pname)
            if not r:
                return value
            v = value
            if r.min is not None:
                v = max(v, r.min)
            if r.max is not None:
                v = min(v, r.max)
            return v

        length_m = clamp("length_m", default_length)
        width_m = clamp("width_m", width)
        # Choose speed as mid of allowed range (or default 0.8 m/s)
        sp_r = cap.params.get("speed_mps")
        if sp_r and sp_r.min is not None and sp_r.max is not None and sp_r.max > 0:
            speed_mps = (sp_r.min + sp_r.max) / 2.0
        else:
            speed_mps = 0.8

        # Duration = length / speed
        duration_s = length_m / max(speed_mps, 1e-6)
        cost = duration_s
        risk = 0.1

        cands.append(
            Candidate(
                op_id=f"{part_id}.transport.{m.id}",
                part_id=part_id,
                capability="transport.surface",
                machine_id=m.id,
                params={"length_m": length_m, "width_m": width_m, "speed_mps": speed_mps},
                duration_s=duration_s,
                cost=cost,
                risk=risk,
            )
        )
    return cands


def compute_candidates(features_path: Path, capabilities_path: Path, catalog_path: Path) -> Dict[str, Any]:
    machines = load_machine_catalog(catalog_path)
    feats = _load_features(features_path)
    by_part = _features_by_part(feats)

    candidates: List[Candidate] = []
    for part_id, pf in by_part.items():
        candidates.extend(_gen_transport_candidates(part_id, pf, machines))

    serialized = [asdict(c) for c in candidates]
    return {"candidates": serialized}


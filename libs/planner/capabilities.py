from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple


@dataclass
class ParamSpec:
    ptype: str  # number|integer|boolean|enum
    unit: Optional[str]
    enum: Optional[List[str]]
    range: Optional[Tuple[float, float]]  # (min, max)


@dataclass
class CapabilityDef:
    name: str
    params: Dict[str, ParamSpec]
    description: Optional[str] = None


@dataclass
class Range:
    min: float
    max: float
    inclusive: bool = True


@dataclass
class CapabilityConstraint:
    name: str
    params: Dict[str, Range]
    materials_supported: List[str]
    throughput_per_hour: Optional[float] = None


@dataclass
class Machine:
    id: str
    type: str
    location: Optional[str]
    capabilities: List[CapabilityConstraint]


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text())


def load_capability_defs(path: Path) -> Dict[str, CapabilityDef]:
    data = _load_json(path)
    try:
        from jsonschema import Draft202012Validator
        schema = json.loads(Path("schemas/plan/capabilities.schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(data)
    except Exception:
        pass

    defs: Dict[str, CapabilityDef] = {}
    for cap in data["capabilities"]:
        params: Dict[str, ParamSpec] = {}
        for pname, pspec in cap.get("params", {}).items():
            rng = None
            if "range" in pspec and pspec.get("type") in ("number", "integer"):
                rng = (pspec["range"].get("min", float("-inf")), pspec["range"].get("max", float("inf")))
            params[pname] = ParamSpec(
                ptype=pspec["type"],
                unit=pspec.get("unit"),
                enum=pspec.get("enum"),
                range=rng,
            )
        defs[cap["name"]] = CapabilityDef(name=cap["name"], params=params, description=cap.get("description"))
    return defs


def load_machine_catalog(path: Path) -> List[Machine]:
    data = _load_json(path)
    try:
        from jsonschema import Draft202012Validator
        schema = json.loads(Path("schemas/plan/machine_catalog.schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(data)
    except Exception:
        pass

    machines: List[Machine] = []
    for m in data["machines"]:
        caps: List[CapabilityConstraint] = []
        for c in m["capabilities"]:
            params: Dict[str, Range] = {}
            for pname, r in c.get("params", {}).items():
                params[pname] = Range(min=r.get("min", float("-inf")), max=r.get("max", float("inf")), inclusive=r.get("inclusive", True))
            caps.append(
                CapabilityConstraint(
                    name=c["name"],
                    params=params,
                    materials_supported=list(c.get("materials_supported", [])),
                    throughput_per_hour=c.get("throughput_per_hour"),
                )
            )
        machines.append(Machine(id=m["id"], type=m["type"], location=m.get("location"), capabilities=caps))
    return machines


def lint_catalog(cap_defs: Dict[str, CapabilityDef], machines: List[Machine]) -> List[str]:
    errors: List[str] = []

    # Duplicate machine IDs
    seen = set()
    for m in machines:
        if m.id in seen:
            errors.append(f"duplicate machine id: {m.id}")
        seen.add(m.id)

    for m in machines:
        for cap in m.capabilities:
            # Known capability
            if cap.name not in cap_defs:
                errors.append(f"machine {m.id}: unknown capability '{cap.name}'")
                continue

            cdef = cap_defs[cap.name]
            # Param names must be subset
            for pname in cap.params.keys():
                if pname not in cdef.params:
                    errors.append(f"machine {m.id}/{cap.name}: unknown parameter '{pname}'")
            # Range checks
            for pname, rng in cap.params.items():
                if rng.min > rng.max:
                    errors.append(f"machine {m.id}/{cap.name}: invalid range for '{pname}' (min>{'max'})")
                ps = cdef.params.get(pname)
                if ps and ps.range is not None:
                    # Check machine range within global param range
                    gmin, gmax = ps.range
                    if rng.min < gmin or rng.max > gmax:
                        errors.append(
                            f"machine {m.id}/{cap.name}: range for '{pname}' [{rng.min},{rng.max}] outside spec [{gmin},{gmax}]"
                        )
            # Materials non-empty for material-sensitive ops
            if cap.name in {"cut", "drill"} and not cap.materials_supported:
                errors.append(f"machine {m.id}/{cap.name}: materials_supported should not be empty")
            # Throughput sanity
            if cap.throughput_per_hour is not None and cap.throughput_per_hour < 0:
                errors.append(f"machine {m.id}/{cap.name}: negative throughput")

    return errors


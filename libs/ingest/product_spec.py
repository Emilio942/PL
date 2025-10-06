from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Dict, Any


@dataclass
class PartSpec:
    id: str
    material: str
    dims_mm: List[float]  # [L, W, H]
    tolerance: str = "med"
    mass_g: Optional[float] = None
    center_of_mass_mm: Optional[List[float]] = None


@dataclass
class ProductSpec:
    id: str
    bom: List[Dict[str, Any]]
    parts: List[PartSpec]
    demand_per_hour: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None


def _validate_schema(data: dict, schema_path: Path) -> None:
    try:
        from jsonschema import Draft202012Validator
    except Exception:
        return  # schema validation optional if jsonschema not installed
    schema = json.loads(schema_path.read_text())
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(data)


def product_spec_from_dict(data: dict, schema_path: Optional[Path] = None) -> ProductSpec:
    if schema_path and schema_path.exists():
        _validate_schema(data, schema_path)
    parts = []
    for p in data.get("parts", []):
        parts.append(
            PartSpec(
                id=p["id"],
                material=p["material"],
                dims_mm=list(p["dims_mm"]),
                tolerance=p.get("tolerance", "med"),
                mass_g=p.get("mass_g"),
                center_of_mass_mm=p.get("center_of_mass_mm"),
            )
        )
    return ProductSpec(
        id=data["id"],
        bom=list(data["bom"]),
        parts=parts,
        demand_per_hour=data.get("demand_per_hour"),
        metadata=data.get("metadata"),
    )


def load_product_spec(path: Path, schema_path: Optional[Path] = None) -> ProductSpec:
    data = json.loads(path.read_text())
    return product_spec_from_dict(data, schema_path=schema_path)

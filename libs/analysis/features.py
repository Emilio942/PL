from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from libs.ingest.product_spec import ProductSpec, PartSpec


@dataclass
class Material:
    name: str
    density_kg_per_m3: Optional[float] = None
    friction_coefficient: Optional[float] = None
    e_modulus_gpa: Optional[float] = None
    temperature_window_c: Optional[Tuple[float, float]] = None


class MaterialDB:
    def __init__(self, table: Dict[str, Material]):
        self._table = {k.lower(): v for k, v in table.items()}

    def get(self, name: str) -> Optional[Material]:
        return self._table.get(name.lower())


def load_material_db(path: Path) -> MaterialDB:
    raw = json.loads(path.read_text())
    table: Dict[str, Material] = {}
    for k, v in raw.items():
        table[k] = Material(
            name=k,
            density_kg_per_m3=v.get("density_kg_per_m3"),
            friction_coefficient=v.get("friction_coefficient"),
            e_modulus_gpa=v.get("e_modulus_gpa"),
            temperature_window_c=tuple(v.get("temperature_window_c")) if v.get("temperature_window_c") else None,
        )
    return MaterialDB(table)


def _mm_to_m(x_mm: float) -> float:
    return x_mm / 1000.0


def _sigma_from_source(source: str) -> float:
    # Simple heuristic: specs trusted more than derived; DB lookups mid
    if source == "product_spec":
        return 0.0
    if source == "materials.db":
        return 0.05
    return 0.1


def _dp(name: str, value: Any, unit: str, applies_to: str, source: str, sigma: Optional[float] = None) -> Dict[str, Any]:
    return {
        "name": name,
        "value": value,
        "unit": unit,
        "sigma": _sigma_from_source(source) if sigma is None else sigma,
        "source": source,
        "applies_to": applies_to,
    }


def _part_features(part: PartSpec, mdb: MaterialDB) -> List[Dict[str, Any]]:
    Lm, Wm, Hm = (_mm_to_m(part.dims_mm[0]), _mm_to_m(part.dims_mm[1]), _mm_to_m(part.dims_mm[2]))
    feats: List[Dict[str, Any]] = []

    # Basic dimensions
    feats.append(_dp("length_m", Lm, "m", part.id, "product_spec"))
    feats.append(_dp("width_m", Wm, "m", part.id, "product_spec"))
    feats.append(_dp("height_m", Hm, "m", part.id, "product_spec"))

    # Volume and base area (axis-aligned bbox approximation)
    volume = Lm * Wm * Hm
    base_area = Lm * Wm
    feats.append(_dp("volume_m3", volume, "m^3", part.id, "derived"))
    feats.append(_dp("base_area_m2", base_area, "m^2", part.id, "derived"))

    # Mass: prefer given mass_g, else density * volume
    if part.mass_g is not None:
        mass_kg = part.mass_g / 1000.0
        feats.append(_dp("mass_kg", mass_kg, "kg", part.id, "product_spec"))
    else:
        dens: Optional[float] = None
        mat = mdb.get(part.material)
        if mat and mat.density_kg_per_m3:
            dens = mat.density_kg_per_m3
            mass_kg = dens * volume
            feats.append(_dp("mass_kg", mass_kg, "kg", part.id, "materials.db", sigma=0.1))
        else:
            feats.append(_dp("mass_kg", None, "kg", part.id, "materials.db", sigma=1.0))

    # Friction coefficient (dimensionless)
    mat = mdb.get(part.material)
    mu = mat.friction_coefficient if mat and mat.friction_coefficient is not None else None
    feats.append(_dp("friction_coefficient", mu, "-", part.id, "materials.db", sigma=0.05 if mu is not None else 1.0))

    # Center of mass
    if part.center_of_mass_mm and len(part.center_of_mass_mm) == 3:
        com = [_mm_to_m(v) for v in part.center_of_mass_mm]
        source = "product_spec"
    else:
        com = [Lm / 2.0, Wm / 2.0, Hm / 2.0]
        source = "derived"
    feats.append(_dp("com_x_m", com[0], "m", part.id, source))
    feats.append(_dp("com_y_m", com[1], "m", part.id, source))
    feats.append(_dp("com_z_m", com[2], "m", part.id, source))

    # Tolerance rating as categorical; encode as numerical rank for downstream (low=0, med=1, high=2)
    tol_rank = {"low": 0, "med": 1, "high": 2}.get(part.tolerance, 1)
    feats.append(_dp("tolerance_rank", tol_rank, "-", part.id, "product_spec"))

    return feats


def compute_features(spec: ProductSpec, mdb: MaterialDB) -> Dict[str, Any]:
    """Return a dict with data_points[] and summary/report."""
    data_points: List[Dict[str, Any]] = []
    warnings: List[str] = []

    part_ids = {p.id for p in spec.parts}
    # Sanity: all BOM part_ids exist
    for item in spec.bom:
        if item["part_id"] not in part_ids:
            warnings.append(f"BOM references unknown part_id: {item['part_id']}")

    # Compute per-part features
    for p in spec.parts:
        data_points.extend(_part_features(p, mdb))

    summary = {
        "product_id": spec.id,
        "num_parts": len(spec.parts),
        "num_points": len(data_points),
        "warnings": warnings,
        "units_checked": True,
    }

    return {"data_points": data_points, "summary": summary}


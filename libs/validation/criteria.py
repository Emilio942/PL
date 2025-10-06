from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional


@dataclass
class NumericLimit:
    min: Optional[float] = None
    max: Optional[float] = None
    inclusive: bool = True
    unit: Optional[str] = None


@dataclass
class Criteria:
    limits: Dict[str, NumericLimit]
    safety_rules: list[str]


def load_criteria(path: Path) -> Criteria:
    data = json.loads(path.read_text())
    # Validate against schema if available
    try:
        from jsonschema import Draft202012Validator
        schema = json.loads(Path("schemas/validation/validation_criteria.schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(data)
    except Exception:
        pass

    limits: Dict[str, NumericLimit] = {}
    for k, v in data.get("limits", {}).items():
        limits[k] = NumericLimit(
            min=v.get("min"), max=v.get("max"), inclusive=v.get("inclusive", True), unit=v.get("unit")
        )
    safety = list(data.get("safety_rules", []))
    return Criteria(limits=limits, safety_rules=safety)


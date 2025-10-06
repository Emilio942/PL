#!/usr/bin/env python3
"""
Validate example JSON files against the JSON Schemas.

Requires the 'jsonschema' package:
  pip install jsonschema

This script validates:
  - examples/product_A/spec.json -> schemas/product/product_spec.schema.json
  - examples/layouts/simple_layout.json -> schemas/scene/scene_layout.schema.json
  - examples/validation/criteria.json -> schemas/validation/validation_criteria.schema.json
  - examples/api/synth.request.conveyor.json -> schemas/synth/synthesis_request.schema.json
  - examples/api/synth.response.conveyor.json -> schemas/synth/synthesis_response.schema.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> int:
    try:
        from jsonschema import Draft202012Validator
    except Exception:  # pragma: no cover
        print("[WARN] jsonschema not available. Install with: pip install jsonschema", file=sys.stderr)
        return 2

    repo = Path(__file__).resolve().parents[1]

    pairs = [
        (repo / "examples/product_A/spec.json", repo / "schemas/product/product_spec.schema.json"),
        (repo / "examples/layouts/simple_layout.json", repo / "schemas/scene/scene_layout.schema.json"),
        (repo / "examples/validation/criteria.json", repo / "schemas/validation/validation_criteria.schema.json"),
        (repo / "examples/api/synth.request.conveyor.json", repo / "schemas/synth/synthesis_request.schema.json"),
        (repo / "examples/api/synth.response.conveyor.json", repo / "schemas/synth/synthesis_response.schema.json"),
    ]

    ok = True
    for data_path, schema_path in pairs:
        data = json.loads(data_path.read_text())
        schema = json.loads(schema_path.read_text())
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        errors = sorted(validator.iter_errors(data), key=lambda e: e.path)
        if errors:
            ok = False
            print(f"[FAIL] {data_path} -> {schema_path}")
            for err in errors:
                loc = "/".join(str(p) for p in err.path)
                print(f"  - {loc or '<root>'}: {err.message}")
        else:
            print(f"[OK]   {data_path} -> {schema_path}")

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())


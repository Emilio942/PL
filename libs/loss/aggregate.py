from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple


def load_loss_config(path: Path) -> Dict[str, Dict[str, float]]:
    if not path.exists():
        return {}
    text = path.read_text()
    try:
        import yaml  # type: ignore
        cfg = yaml.safe_load(text)
    except Exception:
        cfg = json.loads(text)
    if not isinstance(cfg, dict):
        return {}
    weights = cfg.get("weights", {})
    wnorm: Dict[str, Dict[str, float]] = {}
    if isinstance(weights, dict):
        for scope, table in weights.items():
            if isinstance(table, dict):
                wnorm[scope] = {str(k): float(v) for k, v in table.items() if isinstance(v, (int, float))}
    return wnorm


def _iter_packets(files: List[Path]):
    for fp in files:
        if not fp.exists():
            continue
        with fp.open() as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    yield json.loads(line)
                except Exception:
                    continue


def _weight_for(weights: Dict[str, Dict[str, float]], scope: str, name: str, default: float) -> float:
    table = weights.get(scope, {})
    if name in table:
        return table[name]
    if "*" in table:
        return table["*"]
    return default


def aggregate_losses(inputs: List[Path], config_path: Path, out_dir: Path) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    weights = load_loss_config(config_path)
    per_scope: Dict[str, float] = {}
    per_name: Dict[Tuple[str, str], float] = {}

    for pkt in _iter_packets(inputs):
        scope = str(pkt.get("scope", "unknown"))
        name = str(pkt.get("name", "unknown"))
        value = float(pkt.get("value", 0.0))
        default_w = float(pkt.get("weight", 1.0))
        w = _weight_for(weights, scope, name, default_w)
        per_scope[scope] = per_scope.get(scope, 0.0) + value * w
        per_name[(scope, name)] = per_name.get((scope, name), 0.0) + value * w

    total = sum(per_scope.values())
    report = {
        "weights": weights,
        "per_scope": per_scope,
        "per_name": {f"{s}:{n}": v for (s, n), v in per_name.items()},
        "total": total,
        "inputs": [str(p) for p in inputs],
        "config": str(config_path),
    }
    (out_dir / "loss_report.json").write_text(json.dumps(report, indent=2))
    return report


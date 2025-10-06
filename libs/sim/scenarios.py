from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any, List, Tuple


@dataclass
class Range:
    lo: float
    hi: float

    def sample(self, rng: random.Random) -> float:
        return rng.uniform(self.lo, self.hi)


@dataclass
class ScenarioConfig:
    count: int = 50
    speed_scale: Range = None  # type: ignore
    width_noise_m: Range = None  # type: ignore
    gap_m: Range = None  # type: ignore
    seed: int = 1337

    def __post_init__(self):
        if self.speed_scale is None:
            self.speed_scale = Range(0.8, 1.2)
        if self.width_noise_m is None:
            self.width_noise_m = Range(-0.05, 0.05)
        if self.gap_m is None:
            self.gap_m = Range(0.3, 1.0)


def make_variants(scene: Dict[str, Any], graph: Dict[str, Any], cfg: ScenarioConfig) -> List[Tuple[Dict[str, Any], Dict[str, Any]]]:
    rng = random.Random(cfg.seed)
    variants: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []
    for i in range(cfg.count):
        # Copy structures
        sc = json.loads(json.dumps(scene))
        gr = json.loads(json.dumps(graph))
        s = cfg.speed_scale.sample(rng)
        w_noise = cfg.width_noise_m.sample(rng)

        # Adjust graph node params for transport.surface
        for n in gr.get("nodes", []):
            if n.get("capability") == "transport.surface":
                params = n.setdefault("params", {})
                if "speed_mps" in params:
                    params["speed_mps"] = float(params["speed_mps"]) * s
                if "width_m" in params:
                    params["width_m"] = max(0.1, float(params["width_m"]) + w_noise)

        # Adjust scene gap by shifting cells along X to ensure >= gap
        gap = cfg.gap_m.sample(rng)
        cells = sc.get("work_cells", [])
        if cells:
            # sort by center x
            cells.sort(key=lambda c: c.get("bounds_m", {}).get("center_m", [0, 0, 0])[0])
            cx = None
            for c in cells:
                b = c.get("bounds_m", {})
                size = b.get("size_m", [1, 1, 1])
                if cx is None:
                    cx = float(b.get("center_m", [0, 0, 0])[0])
                else:
                    cx = cx + gap + size[0]
                    cm = b.get("center_m", [0, 0, 0])
                    cm[0] = cx
                    b["center_m"] = cm

        variants.append((sc, gr))
    return variants

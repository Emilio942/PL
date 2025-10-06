from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass
class Bounds3D:
    center_m: Tuple[float, float, float]
    size_m: Tuple[float, float, float]

    def min_corner(self) -> Tuple[float, float, float]:
        cx, cy, cz = self.center_m
        sx, sy, sz = self.size_m
        return (cx - sx / 2.0, cy - sy / 2.0, cz - sz / 2.0)

    def max_corner(self) -> Tuple[float, float, float]:
        cx, cy, cz = self.center_m
        sx, sy, sz = self.size_m
        return (cx + sx / 2.0, cy + sy / 2.0, cz + sz / 2.0)


def aabb_intersect(a: Bounds3D, b: Bounds3D, epsilon: float = 1e-9) -> bool:
    ax0, ay0, az0 = a.min_corner()
    ax1, ay1, az1 = a.max_corner()
    bx0, by0, bz0 = b.min_corner()
    bx1, by1, bz1 = b.max_corner()
    # Overlap on all three axes
    ovx = (ax0 - epsilon) < bx1 and (bx0 - epsilon) < ax1
    ovy = (ay0 - epsilon) < by1 and (by0 - epsilon) < ay1
    ovz = (az0 - epsilon) < bz1 and (bz0 - epsilon) < az1
    return ovx and ovy and ovz


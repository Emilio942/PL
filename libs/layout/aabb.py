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
    ovz = (az0 - epsilon) < bz1 and (bx0 - epsilon) < az1
    return ovx and ovy and ovz


def soft_aabb_penalty(a: Bounds3D, b: Bounds3D) -> float:
    """
    Computes a differentiable overlap penalty (hinge loss).
    Returns > 0 if boxes overlap, 0 otherwise.
    Formula: penalty = sum_k max(0, (size_a_k + size_b_k)/2 - |center_a_k - center_b_k|)
    This is only positive if ALL axes overlap (which is a bit different from the sum).
    A better 'soft' overlap that is 0 only when NOT overlapping at all:
    penalty = product of overlaps if overlapping on all axes, else 0? No, that's not good for gradients.
    Instead, we use the sum of negative signed distances along all axes where they overlap.
    """
    ax, ay, az = a.center_m
    bx, by, bz = b.center_m
    asx, asy, asz = a.size_m
    bsx, bsy, bsz = b.size_m

    ox = max(0.0, (asx + bsx) / 2.0 - abs(ax - bx))
    oy = max(0.0, (asy + bsy) / 2.0 - abs(ay - by))
    oz = max(0.0, (asz + bsz) / 2.0 - abs(az - bz))

    # If any is 0, there is no overlap.
    if ox > 0 and oy > 0 and oz > 0:
        # Return the 'volume' of overlap or a sum. Sum is better for gradients
        # because it provides a signal even if only one axis is barely overlapping.
        return ox + oy + oz
    return 0.0



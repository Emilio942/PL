from __future__ import annotations

import numpy as np
from typing import Any, Dict, List, Tuple


def compute_spectral_stability(scene: Dict[str, Any], beta: float = 0.5) -> Dict[str, Any]:
    """
    Computes the Spectral Gap of the factory transition matrix.
    Based on the distance-biased routing probabilities: p_ij = exp(-beta * d_ij).
    Stability condition: Spectral Radius < 1.0.
    A small spectral gap indicates potential 'Jam Events' (metastability).
    """
    cells = scene.get("work_cells", [])
    n = len(cells)
    if n < 2:
        return {"spectral_radius": 0.0, "spectral_gap": 0.0, "stable": True}

    # 1. Build Distance Matrix
    dist_matrix = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            ci = np.array(cells[i].get("bounds_m", {}).get("center_m", [0, 0, 0]))
            cj = np.array(cells[j].get("bounds_m", {}).get("center_m", [0, 0, 0]))
            dist_matrix[i, j] = np.linalg.norm(ci - cj)

    # 2. Build Transition Matrix M(P)
    # p_ij = exp(-beta * d_ij) / sum_k exp(-beta * d_ik)
    M = np.zeros((n, n))
    for i in range(n):
        row_weights = np.exp(-beta * dist_matrix[i, :])
        row_weights[i] = 0.0  # no self-loops in basic model
        total_w = np.sum(row_weights)
        if total_w > 0:
            M[i, :] = row_weights / total_w
            
    # Add a small 'exit' probability to make it sub-stochastic (realistic for factories)
    # This reflects parts leaving the system.
    M *= 0.95

    # 3. Eigenvalue Analysis
    evals = np.linalg.eigvals(M)
    evals_sorted = sorted(np.abs(evals), reverse=True)
    
    rho = evals_sorted[0]
    lambda2 = evals_sorted[1] if len(evals_sorted) > 1 else 0.0
    gap = rho - lambda2

    return {
        "spectral_radius": float(rho),
        "spectral_gap": float(gap),
        "stable": bool(rho < 1.0),
        "relaxation_time_steps": float(1.0 / gap) if gap > 1e-6 else float('inf'),
        "n_stations": n
    }

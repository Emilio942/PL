# PL - Factory Layout & Process Planning (Conceptual Framework)

**Status: Conceptual Research Concluded (Theoretical Phase)**

> [!CAUTION]
> **Scientific Limitation Disclaimer:** This project is a theoretical framework and has NOT been realistically tested against physical ground-truth data. All results, optimizations (Lagrangian Dual Ascent), and stability metrics (Spectral Gap) are based on unverified mathematical assumptions.

## Overview
This repository contains a modular pipeline for automated factory planning, layout generation, and simulation. It was designed to explore the intersection of graph theory, Riemannian geometry, and stochastic simulation in the context of industrial engineering.

## Key Research Findings & Limitations
During the development phase, the following critical limitations were identified:

1. **The Assumption-to-Evidence Gap:** 
   The simulation parameters (friction, motor torque, sensor latency, material properties) are currently defined as static constants or simple Gaussian distributions. Without real-world telemetry (SPS/PLC logs) and empirical calibration, the simulation results remain purely speculative.

2. **Geometric Simplification:**
   The use of AABB (Axis-Aligned Bounding Boxes) for collision management is a significant abstraction. Real-world robotics and machine placement require high-fidelity CAD/URDF integration to account for swing ranges and complex kinematics.

3. **Spectral Stability Validity:**
   While the *Spectral Gap* analysis provides a mathematical indicator of system stability, its correlation with physical "Jam Events" in a real production environment is unproven. The model currently lacks the data-driven grounding required for predictive maintenance or reliable throughput forecasting.

## Adversarial Audit (Mathematical Vulnerabilities)
A formal adversarial analysis of the optimization framework revealed several "cheating" modes where the mathematics diverge from physical reality:

- **Duality Gap Trap:** Due to the non-convex nature of AABB constraints, the *Lagrangian Dual Ascent* can converge to local saddle points. This results in layouts that are mathematically "optimized" but may still contain physical overlaps or suboptimal "jam" states.
- **Spectral Blind Spots:** The distance-biased transition matrix $M(P)$ can be "tricked" by adversarial configurations that maximize the *Spectral Gap* (suggesting stability) while simultaneously maximizing *Wait-Time Variance*. This allows for layouts that look stable on paper but contain hidden, latent bottlenecks.
- **Hinge-Loss Leakage (Tunneling):** The `soft_aabb_penalty` (hinge loss) is zero outside of intersections. This creates a "flat landscape" where the gradient vanishes near narrow passages, allowing machines to numerically "tunnel" or pass through each other in simulation without triggering a corrective force.
- **Stochastic Masking:** Specific geometric arrangements can act as *low-pass filters*. These filters mask high-frequency stochastic noise (making the layout appear robust in tests) while remaining critically fragile to correlated, low-frequency system shocks (e.g., floor vibrations or synchronized power dips).

## Conclusion

The current phase of this project is considered **concluded**. It serves as a proof-of-concept for how a mathematical optimization loop *could* look if fed with high-fidelity industrial data. 

**Future research would require:**
- Integration of real-time sensor data (IoT/Industry 4.0).
- Digital Twin synchronization with physical PLC controllers.
- Validation against historical production logs (Residual Analysis).

Without these empirical data sources, the project remains in a theoretical state and is not suitable for applied industrial research.

---
*Developed as a conceptual study in algorithmic factory optimization.*

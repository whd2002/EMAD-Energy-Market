# Alternating Direction Method of Multipliers (ADMM)

This document explains convex consensus dispatch and distinguishes it from the cited unbalanced three-phase AC design problem.

## Reference

Steven, Klymenko, and Short, Distributed energy system design including unbalanced AC power flow for large LV networks with ADMM, Applied Energy 2027.

DOI: https://doi.org/10.1016/j.apenergy.2026.128852

## Local implementation

A convex energy-balance dispatch problem with local box-constrained proximal updates, consensus projection, scaled dual updates, and primal/dual residuals.

## Fidelity boundary

The original three-phase unbalanced AC design problem, investment variables, tie-line voltage-angle consensus, and temporal decomposition are not implemented.

This is newly written code. The search did not establish an official author implementation for this exact reference. See [source search](../../docs/BASELINE_SOURCES.md) and [implementation status](../../docs/IMPLEMENTATION_STATUS.md).

## Run

From the repository root:

```bash
python -m experiments.run --methods ADMM --output results/runs/admm-demo
```

Each method receives an independent grid state and the same orders. CSV method labels identify local adapters, not author-verified implementations.


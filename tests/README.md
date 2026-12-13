# Existing functional test suite

This directory contains the original functional tests for reserve accounting, grid screening, market allocation, ADMM consensus, and run provenance.

| File | Covered behavior |
|---|---|
| `test_pool.py` | Equilibrium, virtual reserves, swaps, fees, rejection, and LP settlement |
| `test_grid.py` | Branch capacities, counterflow, supplied voltage sensitivities, and OC-PF convergence |
| `test_markets.py` | Resource/tariff constraints, atomic orders, regional delivery, and consensus |
| `test_experiments.py` | Input provenance and protection against overwriting completed runs |

These files are retained without execution. Historical results concern an earlier version and do not validate the later per-figure modules. CI is manual only. See [VALIDATION.md](../docs/VALIDATION.md) for the scope of the historical record.


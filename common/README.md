# Shared market, accounting and network infrastructure

This directory provides data contracts, conserved transfer records, constrained allocation and selectable physical backends.

| Module | Responsibility |
|---|---|
| `types.py` | Order, trade and market-result records |
| `data.py` | Input loading, labeled synthetic cases and grid backend selection |
| `ledger.py` | Explicit balances, asset transfers, transaction rollback and hash-chained journal |
| `allocation.py` | Trading graph, joint resource/network LP, projection and physical reconciliation |
| `grid.py` | Signed DC PTDF, optional voltage sensitivities and incremental resistive losses |
| `ocpf.py` | Manuscript-style fixed-point OC-PF equations |
| `radial_grid.py` | Radial matrix construction and connected OC-PF transaction screening |
| `three_phase.py` | Unbalanced radial sweep with coupled phase impedance, voltage/current limits |
| `bilateral.py` | Bilateral execution and feasible-quantity helpers |
| `metrics.py` | Energy accounting, utilities, HHI, prices and fees |

The default backend is `dc`. Radial backends require compatible directed tree inputs. Local linear allocation and nonlinear physical replay are separate stages. These models are not real-grid operating certificates.

All expanded modules are source-only and unvalidated. [Algorithm/model details](../docs/ALGORITHM_IMPLEMENTATION.md) · [Data contracts](../docs/DATA.md)


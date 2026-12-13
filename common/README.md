# Shared market and physical-model interfaces

This directory defines the data contracts, accounting metrics, input adapters, and physical screening functions shared by EMAD and its comparison methods.

| Module | Responsibility |
|---|---|
| `types.py` | Order, trade, and market-result records |
| `data.py` | File-based input loading and explicitly labeled synthetic examples |
| `grid.py` | Signed DC PTDF screening, optional voltage sensitivities, and approximate loss accounting |
| `ocpf.py` | Standalone fixed-point OC-PF calculation for supplied radial-network matrices |
| `bilateral.py` | Shared bilateral allocation and feasible-quantity helpers |
| `metrics.py` | Energy accounting, utilities, supplier HHI, prices, and fee totals |

The default market backend is approximate and does not certify full AC feasibility. Units and external data requirements are documented in [DATA.md](../docs/DATA.md).


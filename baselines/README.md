# Comparison mechanisms

Each directory contains an independently implemented comparison method, its source attribution, and the limits of its relation to the cited publication.

| Directory | Implemented algorithm modules |
|---|---|
| [odb](odb/README.md) | Stateful order book plus multi-period portfolio unit commitment |
| [oa](oa/README.md) | Single-pool aggregation controller and shared atomic accounting |
| [dpn](dpn/README.md) | Constrained utility responses, projected prices and network coordination |
| [da](da/README.md) | Welfare allocation, Clarke-pivot payments and explicit budget reduction |
| [admm](admm/README.md) | Participant proximal solves and constrained network consensus |

All expose `clear(orders, grid, tariffs, **options)`. Portfolio ODB additionally exposes `clear_portfolio`. Short entry points delegate to substantive solver modules.

The expansion is unexecuted and unvalidated. These are not verified original-author implementations. DA does not reproduce published modified VCG/MTR; ADMM does not reproduce nonlinear AC investment design.

[Sources](../docs/BASELINE_SOURCES.md) · [Algorithm details](../docs/ALGORITHM_IMPLEMENTATION.md) · [Fidelity](../docs/IMPLEMENTATION_STATUS.md)


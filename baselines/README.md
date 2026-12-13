# Comparison mechanisms

This directory groups the five independently implemented comparison mechanisms used alongside EMAD, with a separate source and scope description for each method.

| Directory | Mechanism | Local implementation scope |
|---|---|---|
| [odb](odb/README.md) | Order Book | Price-time matching and resting-order execution |
| [oa](oa/README.md) | One AMM | A shared concentrated pool with physical seller locations |
| [dpn](dpn/README.md) | Decentralized Price Negotiation | Projected price updates and demand allocation |
| [da](da/README.md) | Double Auction | Welfare LP and midpoint settlement adaptation |
| [admm](admm/README.md) | ADMM | Convex consensus dispatch adaptation |

Each module exposes `clear(orders, grid, tariffs, **options)` and returns the shared `MarketResult` type. Method labels identify these local implementations, not verified original author code. In particular, DA does not implement the cited MTR/modified-VCG rule and ADMM does not implement the cited three-phase AC design problem.

[Bibliographic sources](../docs/BASELINE_SOURCES.md) · [Implementation fidelity](../docs/IMPLEMENTATION_STATUS.md)


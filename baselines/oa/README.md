# One AMM (OA)

This directory defines a dedicated aggregation policy for one shared liquidity pool while retaining local participant constraints and physical seller locations.

Source: K.C. and Verma, Applied Energy 2023, [DOI](https://doi.org/10.1016/j.apenergy.2023.120689). No official implementation was verified.

`controller.py` defines `AggregationPolicy` and `SinglePoolMarket`. Regional price intervals are intersected by default; incompatible intervals raise an error. Explicit common lower/upper bounds are supported. Initial energy liquidity equals the sum of regional LP contributions, while money liquidity is derived from the common bounds and is not forced to equal the regional total.

`market.py` accepts the shared EMAD configuration and an `aggregation` dictionary. The inherited engine supplies wallet transfers, seller escrow, atomic rollback, loss accounts, refunds, and LP distributions. The OA controller supplies the global-pool mapping and aggregation diagnostics.

Sharing these accounting primitives keeps OA and EMAD comparable without duplicating their reserve equations. OA remains a manuscript-style single-pool adaptation, not a verified reproduction of the cited author's complete market.

**Status:** expanded source is unexecuted and unvalidated.

[Algorithm and configuration guide](../../docs/ALGORITHM_IMPLEMENTATION.md#oa-one-pool-with-controlled-aggregation)


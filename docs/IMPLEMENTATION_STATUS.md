# Implementation fidelity

This document maps manuscript components to implemented modules and states the model reductions, adaptations, and external dependencies affecting scientific interpretation.

This file is part of the scientific interface of the repository. The short method labels in CSV files identify local adapters, not verified reproductions of all cited papers.

| Component | Implemented | Difference or unresolved dependency |
|---|---|---|
| EMAD initialization | Equilibrium price, real/virtual reserves, proportional LP addition | Per-region LP endowments are synthetic defaults |
| EMAD swaps | Constant-product quotations with explicit retained money fees | Current product is recomputed after fees; no fixed-K assumption across fee-bearing trades |
| EMAD matching | Atomic exact-delivery buy orders; local seller commitments; cross-region candidates | Exhaustive candidate enumeration instead of Appendix D dual subgradients |
| EMAD finalization | Unsold energy return, proportional money/fee reversal, LP distributions | Aggregated LP by default; explicit shares supported by pool API |
| EMAD penalties | Reduced shortfall and counterfactual externality calculation functions | Shortfall helper omits manuscript tolerance; multiplier is configurable but defaults to 1 rather than the paper's condition greater than 1; no measured truth-data/counterfactual pipeline |
| EMAD physical model | Signed DC PTDF, incremental resistive-loss estimate, optional voltage sensitivities | No nonlinear AC solution; loss injection not redispatched; nominal voltage in default demo |
| OC-PF | Standalone fixed-point solver for Eqs. 25-30 | Caller supplies radial matrices; not connected to default meshed benchmark |
| ODB | Price-time priority and resting quote | No unit commitment MILP, startup costs, ramp constraints, or portfolio scheduling |
| OA | One global concentrated AMM and preserved physical seller nodes | Manuscript interpretation; not verified K.C./Verma implementation; tariff intersection explicit |
| DPN | Iterative producer prices and consumer demand responses | Reconstructed response function and step schedule; no exact original network-fee model |
| DA | Loss-aware welfare LP with subsequent feasibility screening | Midpoint transfers; no published MTR, modified VCG, or incentive-compatibility guarantee |
| ADMM | Genuine convex consensus ADMM with both primal and dual residuals | Single-period energy-balance dispatch, not three-phase AC investment/design |
| Blockchain | Accounting records and simulation outputs | No contracts, signatures, mining, gas, or oracle verification |
| Experiment data | Seeded synthetic inputs and user-file loader | No original PyPSA-Eur orders, SCADA measurements, or manuscript results reproduction |

## Important interpretation choices

1. The paper begins with Uniswap V2 intuition but Section 4.1.2 uses concentrated liquidity and virtual reserves. The implementation follows the latter equations.
2. Fees are charged outside the fee-free quote and retained in money reserves. This follows the paper's balance updates; it is not a byte-for-byte Uniswap router implementation.
3. Pool spot prices and participant all-in tariff limits are checked separately. Loss compensation and fees can otherwise make a transaction unacceptable even when the pool's spot price is within bounds.
4. LP energy is not treated as an independent physical counterparty. A buyer must have one seller commitment large enough to cover delivery and losses, consistent with Section 5.1's discussion.
5. Quotes are processed in arrival order for EMAD/OA/ODB. DPN/DA/ADMM use a slot batch. These are method differences, not controlled-away confounders.
6. Bilateral methods can partially fill orders. EMAD cannot split a buy order. The benchmark does not hide this difference.
7. Supplier HHI and delivered-energy buyer utility are explicitly defined local conventions. They are not asserted to reproduce all normalization choices in the paper.
8. The paper's externality equations use a particular counterfactual own-utility term. Helpers implement that expression without repairing or claiming a theorem about it.

## Appropriate and inappropriate uses

Appropriate: inspect reserve equations, test accounting, develop input pipelines, explore modeling assumptions, compare explicitly named local algorithm variants, and replace adapters with validated implementations.

Inappropriate: label local synthetic measurements as the paper's original results, claim the DA code is the cited truthful auction, claim the ADMM code solves the cited unbalanced AC problem, or treat DC screening as a real-grid safety certificate.

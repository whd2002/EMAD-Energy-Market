# Implementation fidelity

This matrix describes the expanded source and its scientific limits. All new and changed algorithms in this expansion are unexecuted and unvalidated. Historical test results do not cover this revision. Method labels identify independently implemented local variants, not verified author releases.

| Component | Implemented source | Boundary |
|---|---|---|
| EMAD reserves | Concentrated liquidity, real/virtual reserves, fee-aware buy/sell updates | Follows the manuscript equations; no deployed contracts |
| EMAD engine | Lifecycle, user/pool/LP accounts, seller escrow, atomic rollback, physical trades, refunds and distributions | Auto-funded accounts are synthetic; escrow timing is explicit |
| EMAD selection | Exact feasible candidate enumeration and optional projected dual trace | Dual mode retains enumerated incumbent; no Appendix D scalability claim |
| EMAD penalties | Tolerance-aware shortfall, multiplier >1, fixed-endowment counterfactual replay | Requires supplied measurements/truth; no oracle or automatic collection |
| Network | DC, connected radial OC-PF, radial unbalanced three-phase load flow | Radial methods do not solve arbitrary meshed AC networks |
| ODB | Stateful heap book, price-time priority, GTC/IOC/FOK, amendments/cancellation; multi-period unit-commitment MILP | Portfolio API is separate from the default slot runner; original author model not verified |
| OA | Dedicated single-pool aggregation controller, explicit common bounds, LP attribution, physical seller locations | Equal energy liquidity does not imply equal money liquidity |
| DPN | Concave constrained buyer best responses, supply/network duals, residual histories and feasible recovery | Utility and update rules are independent reconstruction choices |
| DA | Welfare LP, participant-removal counterfactuals, Clarke-pivot transfers and explicit budget accounting | Not published modified VCG/MTR; physical pipeline has no truthfulness guarantee |
| DA reduction | Optional iterative edge removal and recomputation until budget condition holds | Heuristic can eliminate all trades; no incentive theorem |
| ADMM | Local constrained proximal problems, network consensus, adaptive penalty, primal/dual criteria | Single-slot convex dispatch, not AC investment design or storage scheduling |
| Accounting | Conserved transfer journal with hash chain and rollback | Not blockchain consensus, signatures, or audited custody |
| Experiments | Configurable runner, existing figure-specific source, provenance output | No new execution, plots, or original-data reproduction |

See [algorithm equations and module map](ALGORITHM_IMPLEMENTATION.md) for the exact interfaces, objectives, settlement choices, and failure behavior.

## Interpretation choices

EMAD buys are atomic while bilateral methods allow partial fills. Arrival-based EMAD/OA/ODB and batch DPN/DA/ADMM have different information timing. Network allocation uses locally frozen coefficients and sequential physical reconciliation; this is not globally optimal nonlinear AC clearing. External-grid fallback in the EMAD ledger is accounting only.

DA requires disjoint buyer/seller roles per participant in a slot. VCG deficits remain visible. DPN inexact recovery is disclosed and can be disabled. ADMM fails on nonconvergence by default; midpoint transfers are separate from its dispatch objective.

Default data, funding, and configurable utility curvature are model choices, not manuscript measurements. Original PyPSA-Eur inputs, full author implementations, calibrated solver settings, and external physical validation remain necessary for exact reproduction.

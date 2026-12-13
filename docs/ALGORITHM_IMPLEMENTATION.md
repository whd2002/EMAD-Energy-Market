# Algorithm implementation guide

This guide connects the manuscript to the expanded source, numerical subproblems, configuration interfaces, and settlement records. The implementation is organized by responsibility: a short market entry point delegates to substantial mechanism modules.

**Execution status:** this expansion is source-only. No project code, experiments, tests, compilation, lint, or numerical validation were run for this revision. Historical test records describe an earlier implementation and do not establish correctness of these modules. No new result images were generated.

## Architecture and equation map

| Mechanism | Modules | Responsibility |
|---|---|---|
| EMAD | config, pool, routing, engine, penalties, counterfactual | Configuration; Eqs. 9–16 reserves; Eqs. 20/24 swaps; Eqs. 31–34 seller selection; Eq. 21 loss account; Eqs. 35–38 finalization; supplied-data penalty assessment |
| ODB | book, commitment, market | Stateful price-time order book, order amendments/cancellations, portfolio unit commitment, slot execution |
| OA | controller, market plus shared EMAD primitives | Single-pool tariff and LP aggregation with independent physical participant locations |
| DPN | negotiation, market | Constrained buyer responses, producer/network dual updates, convergence diagnostics, primal recovery |
| DA | payments, market | Constrained welfare allocation, participant-removal counterfactuals, pivot payments, explicit budget reduction option |
| ADMM | consensus, market | Participant proximal solves, network consensus, scaled duals, residual balancing, bilateral settlement |
| Common | ledger, allocation, radial_grid, three_phase | Transactional account journal, shared feasible domain, radial OC-PF and three-phase screening |

## EMAD lifecycle and accounts

The engine opens user wallets, per-pool wallets, LP wallets, per-seller escrow accounts, a loss account, and an external-grid account. Account names remain in exported diagnostics so each transfer can be traced. All transfers record the source, destination, asset, quantity, and reason. Journal records carry chained SHA-256 digests; these are simulation audit records, not signatures or blockchain consensus.

The lifecycle is explicitly stateful:

1. Initialization aggregates LP energy by pool, derives the corresponding money reserve, funds the pool, and fixes the LP shares.
2. A seller passes its local reservation-price check, deposits energy, and receives a commitment. The corresponding net proceeds are held in escrow.
3. A buyer evaluates eligible commitments across pools. One seller must supply the entire order and its incremental physical loss. Pool price bounds, all-in buyer tariff, wallet balance, and network feasibility restrict the candidates.
4. Execution atomically changes reserves, seller commitments, wallets, escrow, loss accounting, grid state, and trade records. Failed execution rolls back these states.
5. Finalization returns unsold commitments, reverses unearned escrow proceeds, and distributes residual pool assets to LPs.
6. An optional external-grid settlement records unmet purchases and unsold sales at regional tariffs. This is financially explicit fallback; it does not perform physical AC redispatch.

Seller proceeds are released proportionally when a physical trade is allocated. This escrow convention avoids spending money that must later be reversed on unsold energy. It is a documented implementation choice, not a deployed smart contract.

Default account funding is synthetic and disclosed in diagnostics. Fixed-balance mode requires caller-provided user and LP balances. LP account names include the pool, provider, and contribution ordinal. Shared LP IDs can contribute separately to several regions.

### Routing

The default enumerates feasible seller commitments and minimizes the total buyer payment. The optional dual mode records projected Lagrangian multiplier iterations and retains an enumerated feasible incumbent. It supplies a transparent optimization trace but does not claim to be an exact implementation or scalability reproduction of Appendix D.

Buyer retries after new sellers arrive are optional and disabled by default because arrival handling changes market outcomes. Buy orders remain atomic; splitting them would change the proposed mechanism.

### Penalties and counterfactual inputs

Metered shortfall assessment accepts real measurements supplied by the caller. The helper includes a tolerance and a penalty multiplier greater than one, with a default of two. Counterfactual replay holds explicit wallet endowments fixed and changes only the reporting participant's orders. It computes actual and supplied-truth utilities and evaluates the manuscript-inspired externality expression.

Truth acquisition, meter authentication, enforcement, and penalty collection are outside this simulation. The replay API rejects automatic endowments because report-dependent funding would confound the counterfactual.

## Shared network allocation

For the batch baselines, each edge joins a seller and buyer in the same slot, excluding self-trades. Let the delivered edge quantity be $q_e$, the frozen loss multiplier be $a_e$, the bid be $b_e$, the ask be $c_e$, and the network charge be $\tau_e$.

```math
\max_{q\in\mathcal C}\sum_e(b_e-a_ec_e-\tau_e)q_e,\qquad
\mathcal C=\{q:0\le q\le \bar q,\;Aq\le h\}.
```

Buyer resource rows sum delivered energy. Seller rows sum injected energy using the loss multipliers. Network rows constrain incremental signed flows and voltage changes around the current grid state. These coefficients are local approximations, not an exact nonlinear AC feasible set.

A physical replay uses a deep copy of the network. Failed edges receive tighter quantity caps. Changed incremental losses update the resource coefficients and objective; the allocation is then recomputed. This bounded reconciliation loop either returns a feasible trial or raises an error without committing a partial network state. Sequential replay order can affect incremental losses.

The LP and projection interfaces deliberately separate allocation from settlement. Positive linear surplus is required when constructing edges. This screening also limits the admissible auction domain; it prevents claiming general strategyproofness for the whole physical pipeline.

## ODB: order book and portfolio scheduling

The order book implements resting-price trades with price-time priority, partial fills, cancellation ownership, revision-aware heaps, and time-in-force instructions. GTC orders can rest; IOC residuals are cancelled; FOK orders roll back the complete matching attempt when full execution is unavailable. A same-price quantity reduction retains queue priority; increasing size or changing price creates a new priority.

The optional portfolio path solves a multi-period MILP before generating sell orders. Continuous generation variables are coupled to binary on, startup, and shutdown decisions:

```math
\min\sum_{g,t}\left[(c_g-\pi_t)P_{g,t}\Delta t
+C_g^{nl}u_{g,t}\Delta t+C_g^{su}y_{g,t}+C_g^{sd}z_{g,t}\right],
\quad
u_{g,t}-u_{g,t-1}=y_{g,t}-z_{g,t}.
```

Constraints include availability-dependent maximum generation, minimum output, ramp limits, minimum on/off durations, initial-state obligations, aggregate sales capacity, and optional linear network rows. The schedule API reports solver status and dispatch. The order book then clears the generated offers against actual buyers.

Call `clear_portfolio` for this multi-period path; the generic per-slot runner uses `clear` and does not silently invent generation units. Scheduling optimizes against caller-supplied forecast prices. Subsequent partial fills are not a guarantee that generation costs are recovered. Minimum-duration obligations extending beyond the supplied horizon are explicitly truncated.

## OA: one pool with controlled aggregation

OA has its own controller. Its default common price interval is the intersection of regional intervals; an empty intersection is a configuration error. Explicit common bounds are another supported policy. All regional LP energy is combined, while contributions and seller physical nodes remain identifiable.

Equal total energy liquidity does not imply equal total money liquidity: concentrated-pool initialization depends on the selected tariff interval. Local participant price checks still apply. The shared engine provides atomic accounting, escrow, refunds, and LP distributions without duplicating those primitives.

## DPN: nonlinear response and price coordination

Each buyer solves a constrained concave utility problem. With delivered total $Q_b=\sum_s q_{bs}$, the local objective is:

```math
\max_{q_b\ge0}\left[
v_bQ_b-\frac{\kappa}{2}Q_b^2
-\sum_s(a_{bs}p_s+\tau_{bs})q_{bs}
-\frac{\epsilon}{2}\sum_s q_{bs}^2
-\lambda^\top H_bq_b\right],
\qquad Q_b\le D_b.
```

The source provides an analytical gradient and SLSQP constraints. Producer prices are projected supply duals with a reservation-price floor; network multipliers price constraint violations:

```math
p_s^{k+1}=\max\{c_s,p_s^k+\alpha_k(\sum_ba_{bs}q_{bs}^k-S_s)\},
\qquad
\lambda^{k+1}=[\lambda^k+\alpha_k(Hq^k-h)]_+.
```

The decreasing step is configurable. Stopping considers projected price residuals, network multiplier residuals, demand changes, primal violations, and complementarity. Full demand and price histories are retained. Feasible recovery projects quantities onto resource and network constraints while preventing an increase over proposed demand.

A nonconverged recovery is allowed only when `allow_inexact=True`; this is the default DPN policy and is disclosed in diagnostics. Set it to false for strict experiments. Network duals coordinate allocation but are not separately collected as cash. Settlement uses the producer price and the explicit network charge. Recovery is not an equilibrium certificate.

## DA: externality transfers and budget reporting

The welfare LP is solved jointly over the shared constraints. Counterfactual removal excludes every order from a participant. The current settlement API requires each participant to have a single role within a slot. Let $W$ be optimal welfare, $W_{-u}$ welfare without participant $u$, and $v_u$ the participant's reported value (negative for seller costs). A positive transfer is money paid to the operator:

```math
t_u=W_{-u}-(W-v_u),\qquad
U_u=v_u-t_u.
```

Buyer payments are $t_b$; seller receipts are $-t_s$. The implementation reports counterfactual welfare, utilities, network costs, and operator net balance. It does not clamp negative transfers or conceal a VCG deficit.

Optional `budget_reduction` removes the active edge with the smallest welfare contribution and resolves allocations and counterfactuals until the reported budget condition holds. This is an independently specified heuristic, **not** the cited paper's modified VCG/MTR mechanism. It can remove all trades and has no truthfulness guarantee.

Physical reconciliation changes the final frozen allocation domain. Counterfactual LPs use that domain; they do not rerun nonlinear physical clearing separately for every removed participant. Thus the classical fixed-domain VCG argument is not a proof of truthfulness for this complete implementation.

## ADMM: participant copies and network consensus

Each edge has buyer and seller local copies and one shared network quantity. Participant objectives include tariff-adjusted linear values/costs, optional quadratic curvature, and explicit fees. Local proximal subproblems enforce participant energy limits. The consensus projection enforces the entire shared feasible domain:

```math
x_i^{k+1}=\arg\min_{x_i\in X_i}
 f_i(x_i)+\frac{\rho}{2}\|x_i-z_i^k+u_i^k\|_2^2,
\quad
z^{k+1}=\Pi_{\mathcal C}\left(\frac12\sum_{\mathrm{side}}(\hat x_{\mathrm{side}}+u_{\mathrm{side}})\right),
\quad
u_i^{k+1}=u_i^k+\hat x_i-z_i^{k+1}.
```

Over-relaxation, absolute and relative stopping thresholds, primal and dual residuals, and residual-based penalty adaptation are configurable. Changing the penalty rescales the scaled dual so the unscaled multiplier is preserved. Diagnostics include objective history, local copies, participant dispatch, multipliers, and constraint violations.

By default nonconvergence raises an error before grid mutation. Explicit inexact mode returns a feasible consensus allocation, marked nonconverged. The old `solve_dispatch` helper remains for compatibility and is not the clearing algorithm.

Settlement is a separately declared bid/ask midpoint, not a claimed ADMM equilibrium price. It respects the linear reservation interval after loss adjustment; individual rationality for the optional quadratic utilities is not claimed.

This is single-slot convex dispatch with network constraints. The three-phase backend can screen physical trades, but the optimizer does not solve the cited nonlinear unbalanced AC investment-design problem. Storage trajectories, investment variables, and intertemporal ADMM decomposition are not implemented.

## Network backends and configuration

- `dc`: default signed PTDF and incremental resistive-loss screening; nominal voltages unless sensitivities are supplied.
- `radial_ocpf`: derives radial feeder/path matrices, invokes the manuscript-style fixed-point OC-PF, and screens losses, voltages, and branch limits.
- `three_phase`: backward/forward sweep with complex 3×3 branch impedances, unbalanced constant-power loads, phase weights, voltage/current limits, and a fixed neutral reference.

Radial backends require a connected tree with branches oriented away from the slack. They must not be applied directly to the meshed synthetic demo. Three-phase impedance and load entries can be JSON complex strings such as `"0.01+0.02j"`; phase arrays follow the documented constructor dimensions.

The optional runner configuration has `grid` and `methods` sections. The checked-in `experiments/configs/expanded.json` contains parameter choices, not experimental results. Runner manifests include the chosen backend and method options. Units, topology, and data provenance remain caller responsibilities.

## Experiment coverage and scientific boundary

The existing source for Figures 5–10 covers 22 manuscript panels and remains separate from the new solver modules. It has not been executed in this revision. Only original manuscript images appear in the documentation. A configuration example is not a calibrated reproduction, and no benchmark ranking is inferred from source length.

Use the [fidelity matrix](IMPLEMENTATION_STATUS.md), [baseline source evidence](BASELINE_SOURCES.md), and [reproducibility protocol](REPRODUCIBILITY.md) together when selecting a study configuration.

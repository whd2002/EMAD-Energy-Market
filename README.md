<div align="center">

# EMAD

### Unlocking Liquidity in Cross-Regional Energy Markets<br>with an Automated Market Maker-Based Exchange Mechanism

**Cross-regional energy trading · Concentrated liquidity · Grid-aware allocation**

Hengdi Wang · Yebo Feng · Konglin Zhu · Lin Zhang · Jiahua Xu

Beijing University of Posts and Telecommunications · Nanyang Technological University · University College London

[Quick start](#quick-start) · [Method](#how-emad-works) · [Experiments](#experimental-design-in-the-manuscript) · [Results](#results-reported-in-the-manuscript) · [Baselines](#five-baselines-and-their-sources) · [中文说明](README.zh-CN.md)

</div>

EMAD studies how regional electricity markets can share liquidity while preserving local price discovery and accounting for physical energy delivery. This repository connects the manuscript's mathematical mechanism, five comparison approaches, and figure-specific experimental documentation in a single research codebase.

<p align="center">
  <a href="docs/assets/paper/figure-01.png">
    <img src="docs/assets/paper/figure-01.png" alt="Figure 1: regional energy markets, physical delivery, and token settlement" width="480">
  </a>
</p>

**Figure 1. System scenario.** Each region maintains a local liquidity pool; eligible buyers access energy across regional DEXs. Physical delivery and token settlement are coordinated through the off-chain and on-chain layers. Select the image to view the original at full resolution.

> **Research scope.** This is a manuscript-based research implementation with documented baseline adaptations, not the original experimental code. Paper figures and reported results are distinguished from local measurements. Figure-specific source has not been executed or validated; execution remains manual. See [implementation fidelity](docs/IMPLEMENTATION_STATUS.md) and [experimental figure documentation](docs/experiments/README.md).

## Research overview

The transition from centralized generation to distributed renewable energy changes both the physical power system and the organization of electricity markets. Producers, consumers, storage operators, and prosumers increasingly exchange energy across regional boundaries. A market that clears trades only inside isolated local communities can leave surplus energy stranded in one region while another region purchases expensive balancing energy from the external grid.

The manuscript studies this fragmentation through **Energy Market via AMM-based DEX (EMAD)**. Each region operates an automated market maker and maintains a local energy-money liquidity pool. Sellers deposit energy commitments into their local pool. Buyers can evaluate eligible sellers across regional pools and select a transaction that minimizes their payment while accounting for delivery losses and grid constraints. Pool reserve changes determine prices endogenously, allowing price signals to respond to changes in available supply and demand.

The proposed architecture separates market settlement from computationally intensive grid operations. Token balances, pool reserves, and transaction outcomes belong to the settlement layer. Network analysis and seller selection belong to the off-chain layer. The manuscript describes blockchain settlement; this Python repository implements a deterministic simulation and accounting workflow, rather than a deployed blockchain service.

The research question is whether access to interconnected regional liquidity pools improves clearing efficiency, participant utility, and price stability while retaining physically meaningful delivery constraints. The proposed design combines continuous AMM pricing, bounded liquidity, atomic seller selection, and an explicit finalization stage. The repository makes these components inspectable and provides a shared execution interface for comparison methods.

## What the paper contributes

- **Cross-regional access to liquidity.** A buyer is not restricted to the liquidity and sellers available in its home region. Feasible alternatives in other regional pools can be considered during matching.
- **Endogenous, bounded price discovery.** Energy and money reserves determine the pool price. Virtual reserves concentrate liquidity between the local feed-in tariff and the retail grid tariff.
- **Economic and physical coordination.** The buyer's objective includes the energy needed to compensate for transmission losses; branch-flow and voltage constraints restrict candidate transactions.
- **A complete market lifecycle.** Initialization, trading, and finalization are separate stages. Unsold seller commitments and proportional fees are returned before remaining real assets are distributed to liquidity providers.
- **Evaluation across multiple market designs.** The manuscript compares EMAD with order books, one AMM, decentralized negotiation, double auctions, and ADMM, and studies both scaling and regional supply-demand shocks.

These are contributions described in the manuscript. The expanded source has not been executed or validated. Existing tests and historical records concern earlier code and do not establish correctness of the current implementation or the paper's economic claims.

## Expanded algorithm implementation

The source now separates market entry points from their accounting engines, optimization models, and settlement modules. A short `market.py` is an API boundary; the mechanism is implemented across the modules listed below.

| Method | Main implementation | Added algorithmic detail |
|---|---|---|
| EMAD | `engine.py`, `routing.py`, `pool.py`, `counterfactual.py` | Stateful lifecycle, multiple LPs, wallet/escrow transfers, atomic rollback, physical loss accounting, selection traces, refunds and supplied-truth replay |
| ODB | `book.py`, `commitment.py` | Heap-based price-time matching, amendments/cancellation, GTC/IOC/FOK, and multi-period unit-commitment MILP |
| OA | `controller.py` | Explicit common-tariff and LP aggregation policies with preserved seller nodes |
| DPN | `negotiation.py` | Constrained concave buyer responses, producer/network multipliers, complementarity diagnostics and feasible recovery |
| DA | `payments.py` | Participant-removal welfare counterfactuals, Clarke-pivot payments, operator budgets and optional edge reduction |
| ADMM | `consensus.py` | Participant proximal problems, joint network projection, over-relaxation, adaptive penalty and residual stopping |

Shared modules provide a transfer ledger, loss-aware allocation, connected radial OC-PF, and unbalanced three-phase physical screening. The [algorithm guide](docs/ALGORITHM_IMPLEMENTATION.md) gives the objectives, equations, configuration, and exact model boundaries. [Example configuration](experiments/configs/expanded.json) contains parameters only. No new experiments, tests, or charts were produced.

## How EMAD works

<p align="center">
  <a href="docs/assets/paper/figure-03.png">
    <img src="docs/assets/paper/figure-03.png" alt="Figure 3: initialization, transactions, and finalization in EMAD" width="900">
  </a>
</p>

**Figure 3. Method architecture.** Each time slot comprises three windows: initialization establishes bounded regional liquidity; transactions coordinate pool pricing with physical delivery; finalization reverses unsold commitments and distributes residual assets. [Original method Figures 1–4](docs/METHOD.md).

### Mathematical setting and notation

Let $\mathcal I$ denote the regional DEXs and $\mathcal U_i$ the participants associated with region $i$. A time slot lasts $\Delta t$. Tariffs and pool initialization may change between slots; the slot index is suppressed below when describing a single cycle. Sellers submit to their local pools, while buyers can consider eligible sellers across regions.

| Symbol | Meaning | Convention |
|---|---|---|
| $p_i^{\mathrm{lo}},p_i^{\mathrm{up}}$ | Regional feed-in and retail tariffs | Currency/MWh; $0<p_i^{\mathrm{lo}}<p_i^{\mathrm{up}}$ |
| $E_{i,k}^{r},M_{i,k}^{r}$ | Real energy and money reserves before transaction $k$ | Transferable assets |
| $E_i^{v},M_i^{v}$ | Virtual energy and money reserves | Pricing offsets, excluded from payouts |
| $X_{i,k},Y_{i,k}$ | Effective reserves: real plus virtual | AMM pricing state |
| $L_i$ | Initial concentrated-liquidity parameter | Determines virtual offsets |
| $K_{i,k}$ | Current effective-reserve product | Recomputed after retained fees |
| $\tau$ | Money-denominated swap-fee rate | Manuscript setting: 0.003 |
| $d_b$ | Buyer's requested net delivery | MWh |
| $\ell_{bs}$ | Delivery loss for buyer $b$ and seller $s$ | MWh |
| $e_{bs}=d_b+\ell_{bs}$ | Energy drawn from the selected commitment | MWh |
| $q_s^{\mathrm{rem}}$ | Seller's remaining available commitment | MWh |

Energy and money are distinct assets. One E-token per kWh in the manuscript corresponds to 1,000 E-tokens per MWh in the numerical code. Virtual balances influence quotations but do not establish physical generation, transferable money, or an additional seller.

### Stage 1 — Bounded liquidity initialization

**Effective reserves and price formation.** Following manuscript Equations (9)–(10), define

```math
\begin{aligned}
X_{i,k}&=E_{i,k}^{r}+E_i^{v},&
Y_{i,k}&=M_{i,k}^{r}+M_i^{v},\\
K_{i,k}&=X_{i,k}Y_{i,k},&
p_{i,k}&=\frac{Y_{i,k}}{X_{i,k}}.
\end{aligned}
```

The initial concentrated-liquidity state satisfies

```math
E_i^{v}=\frac{L_i}{\sqrt{p_i^{\mathrm{up}}}},
\qquad
M_i^{v}=L_i\sqrt{p_i^{\mathrm{lo}}},
\qquad
K_{i,0}=L_i^2.
```

For the fee-free curve at a feasible price $p$, real reserves can be written as

```math
E_i^{r}(p)
=L_i\left(\frac{1}{\sqrt p}-\frac{1}{\sqrt{p_i^{\mathrm{up}}}}\right),
\qquad
M_i^{r}(p)
=L_i\left(\sqrt p-\sqrt{p_i^{\mathrm{lo}}}\right).
```

At the upper endpoint, real energy is exhausted; at the lower endpoint, real money is exhausted. These expressions describe the initial fee-free liquidity geometry. During trading, nonnegative real balances and post-swap tariff bounds are enforced separately, including the effect of fees.

**Symmetric initialization.** Equation (13) chooses the price so the pool can release and absorb the same quantity of energy before reaching either endpoint:

```math
\frac{1}{\sqrt{p_i^{\mathrm{eq}}}}
-\frac{1}{\sqrt{p_i^{\mathrm{up}}}}
=
\frac{1}{\sqrt{p_i^{\mathrm{lo}}}}
-\frac{1}{\sqrt{p_i^{\mathrm{eq}}}}.
```

Solving this condition gives

```math
p_i^{\mathrm{eq}}
=
\frac{4p_i^{\mathrm{lo}}p_i^{\mathrm{up}}}
{\left(\sqrt{p_i^{\mathrm{lo}}}+\sqrt{p_i^{\mathrm{up}}}\right)^2}.
```

For an initial real-energy allocation $E_{i,0}^{r}$,

```math
L_i=
\frac{E_{i,0}^{r}}
{1/\sqrt{p_i^{\mathrm{eq}}}-1/\sqrt{p_i^{\mathrm{up}}}},
\qquad
M_{i,0}^{r}
=L_i\left(\sqrt{p_i^{\mathrm{eq}}}-\sqrt{p_i^{\mathrm{lo}}}\right).
```

**LP contributions.** An LP adding energy $e_{il}$ at the equilibrium price contributes liquidity $L_{il}$ and money $m_{il}$:

```math
L_{il}=
\frac{e_{il}}
{1/\sqrt{p_i^{\mathrm{eq}}}-1/\sqrt{p_i^{\mathrm{up}}}},
\qquad
m_{il}=L_{il}\left(\sqrt{p_i^{\mathrm{eq}}}-\sqrt{p_i^{\mathrm{lo}}}\right),
\qquad
c_{il}=\frac{L_{il}}{\sum_j L_{ij}}.
```

This relationship connects the proportional deposit rule in Equations (14)–(16) with the LP shares in Equations (36)–(38). <code>ConcentratedPool.add_liquidity</code> supports initialization-stage additions at equilibrium. Finalization accepts explicit LP shares; the runner uses an aggregate LP by default.

### Stage 2 — Prices, orders, and cross-regional matching

**Exact-output buying.** If $e$ units of energy are drawn from a pool, the gross money quote and fee are

```math
m_i^{\mathrm{buy}}(e)
=\frac{K_{i,k}}{X_{i,k}-e}-Y_{i,k}
=\frac{Y_{i,k}e}{X_{i,k}-e},
\qquad
F_i^{\mathrm{buy}}=\tau m_i^{\mathrm{buy}}(e).
```

The denominator must be positive, real energy must cover the withdrawal, and the resulting price must remain admissible. The fee-free average execution price and relative slippage are

```math
\bar p_i^{\mathrm{buy}}=\frac{m_i^{\mathrm{buy}}(e)}{e},
\qquad
\frac{\bar p_i^{\mathrm{buy}}-p_{i,k}}{p_{i,k}}
=\frac{e}{X_{i,k}-e}.
```

A larger effective reserve reduces slippage for the same transaction size. It does not remove the need for a physical seller, sufficient real reserves, or an admissible transmission allocation.

**Local sell commitments.** A seller submitting energy $q$ obtains

```math
m_i^{\mathrm{sell}}(q)
=Y_{i,k}-\frac{K_{i,k}}{X_{i,k}+q}
=\frac{Y_{i,k}q}{X_{i,k}+q},
\qquad
F_i^{\mathrm{sell}}=\tau m_i^{\mathrm{sell}}(q).
```

The net receipt is $m_i^{\mathrm{sell}}-F_i^{\mathrm{sell}}$. The original committed quantity, gross quote, and fee are retained for proportional reversal at finalization. Sellers submit to their own regional pool; cross-regional access is exercised through buyer matching.

**Reserve updates.** The balance rules in Equations (20) and (24) are

```math
\begin{aligned}
\text{Buy:}\quad E_{i,k+1}^{r}
&=E_{i,k}^{r}-e,&
M_{i,k+1}^{r}
&=M_{i,k}^{r}+m_i^{\mathrm{buy}}+F_i^{\mathrm{buy}},\\
\text{Sell:}\quad E_{i,k+1}^{r}
&=E_{i,k}^{r}+q,&
M_{i,k+1}^{r}
&=M_{i,k}^{r}-m_i^{\mathrm{sell}}+F_i^{\mathrm{sell}}.
\end{aligned}
```

Retained fees increase the effective product:

```math
K_{i,k+1}^{\mathrm{buy}}
=K_{i,k}+(X_{i,k}-e)F_i^{\mathrm{buy}},
\qquad
K_{i,k+1}^{\mathrm{sell}}
=K_{i,k}+(X_{i,k}+q)F_i^{\mathrm{sell}}.
```

The next quote uses this current product. The initial identity $K_{i,0}=L_i^2$ is not imposed unchanged after fee-bearing trades.

**Buyer optimization.** For buyer $b$ and candidate seller $s$ in pool $i(s)$,

```math
e_{bs}=d_b+\ell_{bs},
\qquad
C_{bs}
=m_{i(s)}^{\mathrm{buy}}(e_{bs})
+F_{i(s)}^{\mathrm{buy}}(e_{bs}).
```

The seller-selection problem in Equations (31)–(32) is

```math
\begin{aligned}
s^\star\in\arg\min_{s\in\mathcal S_b}\quad &C_{bs}\\
\text{subject to}\quad
&e_{bs}\le q_s^{\mathrm{rem}},\\
&\mathbf F_{\min}^{p}
\le\mathbf F^{p}-\mathbf S_f\Delta\mathbf P_{bs}
\le\mathbf F_{\max}^{p},\\
&\mathbf V_{\min}
\le\mathbf V+\mathbf S_v\Delta\mathbf P_{bs}
\le\mathbf V_{\max}.
\end{aligned}
```

Here $\mathcal S_b$ contains eligible, already-submitted commitments. The signs of $\mathbf S_f,\mathbf S_v$ and $\Delta\mathbf P_{bs}$ follow the manuscript's injection/withdrawal convention. The repository additionally checks real pool balances, post-swap spot prices, and the buyer's all-in acceptance condition:

```math
C_{bs}\le d_b
\min\left(p_{\mathrm{home}(b)}^{\mathrm{up}},p_b^{\mathrm{limit}}\right).
```

Seller acceptance similarly requires the net receipt per committed MWh to satisfy the local feed-in tariff and seller reservation price. Spot-price bounds and all-in transaction limits are different: fees and losses can make a delivery unattractive even when the pool spot price is within its interval.

**Atomic execution.** One buy order selects one seller through one pool; it is not split among several commitments or DEXs, consistent with Section 7.1. The default matcher enumerates feasible candidates. Optional projected Lagrangian routing records multiplier updates while retaining an enumerated feasible incumbent; it is not claimed as the exact Appendix D implementation. If no candidate meets the complete demand, the order remains uncleared and contributes to grid-fallback accounting. Wallets, escrow, commitments, reserves and physical state participate in transaction rollback.

### Physical delivery and loss accounting

The manuscript's auxiliary-variable power-flow model, Equations (25)–(29), takes the form

```math
\begin{aligned}
\mathbf P^\ast&=\mathbf P\oslash\mathbf V,&
\mathbf Q^\ast&=\mathbf Q\oslash\mathbf V,\\
\mathbf F_p^\ast&=\mathbf A_f\mathbf P^\ast,&
\mathbf F_q^\ast&=\mathbf A_f\mathbf Q^\ast,\\
\mathbf V&=\mathbf V_{\mathrm{ref}}
-\mathbf H_v\left(\mathbf r\odot\mathbf A_f(\mathbf P\oslash\mathbf V)\right)
-\mathbf H_v\left(\mathbf x\odot\mathbf A_f(\mathbf Q\oslash\mathbf V)\right).
\end{aligned}
```

$\mathbf A_f$ maps node demand to feeder flows; $\mathbf H_v$ represents feeder-to-node paths; $\mathbf r,\mathbf x$ are resistance and reactance vectors. Elementwise multiplication and division are written as $\odot$ and $\oslash$. Voltage occurs on both sides, so the calculation requires a fixed-point iteration with an explicit convergence criterion. Physical flows are recovered using parent-node voltages.

For a unit reference voltage, Equation (30) gives network loss as

```math
P_{\mathrm{loss}}
=\sum_n P_n\left(\frac{1}{V_n}-1\right).
```

The time interval connects the energy and power formulations: $e/\Delta t$ is average power for energy $e$ within the slot. Per-unit inputs must share a consistent base. Network-level losses also require a declared transaction-level allocation before being assigned to a buyer.

| Component | Manuscript formulation | Current repository |
|---|---|---|
| Feeder flows and voltage | OC-PF auxiliary variables and fixed-point voltage equation | Standalone <code>common/ocpf.py</code> for caller-supplied radial matrices |
| Default trade screening | Power and voltage limits during seller selection | Signed DC PTDF, branch capacities, optional voltage sensitivities |
| Default delivery loss | Loss-aware transaction selection | Nonnegative incremental resistive-loss approximation |
| Meshed-grid AC validation | Described in the original evaluation | Not reproduced by the default backend |

The default DC backend omits reactive-power control, uses nominal voltage unless sensitivity data are supplied, and does not redispatch loss compensation through a full AC solution. Passing its screen is not an AC-feasibility certificate.

For an accepted transaction, the buyer receives $d_b$, the commitment supplies $e_{bs}$, and the zero account records the loss, following Equation (21):

```math
E_{\mathrm{zero}}^{k+1}=E_{\mathrm{zero}}^{k}+\ell_{bs}.
```

Loss energy is therefore distinguished from useful delivery instead of being recorded as additional buyer consumption.

### Stage 3 — Commitment reversal and LP settlement

Let seller $s$ have deposited $q_s$ and supplied $q_s^{\mathrm{sold}}$. For $q_s>0$,

```math
r_s=q_s-q_s^{\mathrm{sold}},
\qquad
\theta_s=\frac{r_s}{q_s}.
```

Equation (35) reverses the unexecuted fraction at its original recorded quote and fee:

```math
E_s^{\mathrm{return}}=r_s,
\qquad
M_s^{\mathrm{return}}=\theta_sM_s^{\mathrm{sell}},
\qquad
F_s^{\mathrm{return}}=\theta_sF_s^{\mathrm{sell}}.
```

The seller receives the remaining energy and proportional fee refund while returning the corresponding gross money receipt. This is the reversal of a commitment, not a new trade at the final pool price.

The real assets available for LP distribution are

```math
\begin{aligned}
E_i^{\mathrm{dist}}
&=E_i^{r,\mathrm{end}}-\sum_{s\in\mathcal S_i}E_s^{\mathrm{return}},\\
M_i^{\mathrm{dist}}
&=M_i^{r,\mathrm{end}}
+\sum_{s\in\mathcal S_i}
\left(M_s^{\mathrm{return}}-F_s^{\mathrm{return}}\right).
\end{aligned}
```

LP $l$ receives

```math
E_{il}^{\mathrm{left}}=c_{il}E_i^{\mathrm{dist}},
\qquad
M_{il}^{\mathrm{left}}=c_{il}M_i^{\mathrm{dist}},
\qquad
\sum_l c_{il}=1.
```

Virtual reserves are excluded. Fees are already included in distributable money and must not create a second payout. Finalization closes the pool; the next slot starts with newly initialized reserves.

### Economic objectives and reporting conventions

The seller utility in Equation (39) measures net proceeds relative to the feed-in outside option, after refunds, fees, and penalties:

```math
\mathcal Q_s
=\left(M_s^{\mathrm{sell}}-M_s^{\mathrm{return}}\right)
-p_{\mathrm{home}(s)}^{\mathrm{lo}}\left(q_s-E_s^{\mathrm{return}}\right)
-\left(F_s^{\mathrm{sell}}-F_s^{\mathrm{return}}\right)
-\phi_s-\varphi_s.
```

Equation (41) values an LP's final assets against its original contribution:

```math
\mathcal Q_{il}^{\mathrm{LP}}
=\left(p_i^{\mathrm{lo}}E_{il}^{\mathrm{left}}+M_{il}^{\mathrm{left}}\right)
-\left(p_i^{\mathrm{lo}}e_{il}+m_{il}\right).
```

The manuscript's shortfall term, Equation (42), is

```math
\phi_s=\alpha p_i^{\mathrm{up}}
\left[A_s-B_s-\eta_i\right]^+,
\qquad
\alpha>1,\qquad
[z]^+=\max(z,0).
```

$A_s$ is declared supply, $B_s$ is deliverable supply, and $\eta_i$ is a tolerance. The shortfall helper includes this tolerance and requires a multiplier greater than one. The counterfactual module replays actual and caller-supplied truthful orders using fixed explicit endowments. Truth acquisition, authenticated metering and automatic penalty collection remain external; these functions do not validate the incentive-compatibility analysis.

For buyer utility, the local runner uses avoided retail expenditure on **net delivered energy**:

```math
\mathcal Q_b^{\mathrm{runner}}
=\sum_{j\in\mathcal T_b}
\left(p_{\mathrm{home}(b)}^{\mathrm{up}}d_{b,j}-C_{b,j}\right).
```

This convention is explicit because manuscript Equation (40) uses pool-indexed tariffs and its own $E_{\mathrm{buy}}$ notation, which elsewhere includes loss compensation. Exact replication must align utility accounting and normalization with the original experiment.

### Operational sequence and implementation correspondence

| Step | Operation | State or output | Main implementation |
|---|---|---|---|
| 1 | Read tariffs, network inputs, and LP endowments | Slot-specific input state | <code>common/data.py</code> |
| 2 | Calculate equilibrium, virtual offsets, and real reserves | Regional liquidity pools | <code>emad/pool.py</code> |
| 3 | Process local seller commitments | Remaining energy, original quote, fee | <code>emad/market.py</code> |
| 4 | Evaluate the buyer against eligible sellers | Losses and feasible quotations | <code>common/grid.py</code>, <code>emad/market.py</code> |
| 5 | Select the minimum feasible all-in cost | One seller and pool, or no match | <code>emad/market.py</code> |
| 6 | Apply reserve and delivery updates | Trade record and loss-account entry | <code>emad/pool.py</code>, <code>common/grid.py</code> |
| 7 | Reverse unsold commitments | Seller energy/money/fee adjustments | <code>ConcentratedPool.finalize</code> |
| 8 | Distribute real assets and close pools | LP allocations and settlement records | <code>ConcentratedPool.finalize</code> |
| 9 | Calculate economic and physical metrics | Energy totals, utilities, prices, timing | <code>common/metrics.py</code>, <code>experiments/</code> |

The mechanism couples a financial reserve transition with a physical-delivery allocation. A complete deployment additionally needs authenticated metering, transaction authorization, oracle integrity, and settlement contracts; these services are outside the Python research implementation.

## Repository organization

The proposed method has one dedicated directory. Each of the five baselines has its own directory, implementation, and source documentation.

```text
EMAD/
├── emad/                      # Proposed method
│   ├── pool.py                # Concentrated liquidity, swaps, LP settlement
│   ├── market.py              # Atomic cross-regional seller selection
│   └── penalties.py           # Explicit penalty calculation helpers
├── baselines/
│   ├── odb/                   # Order Book
│   ├── oa/                    # One AMM
│   ├── dpn/                   # Decentralized Price Negotiation
│   ├── da/                    # Double Auction adaptation
│   └── admm/                  # Consensus ADMM adaptation
├── common/                    # Data contracts, grid models, metrics
├── experiments/               # CLI and source-only experimental implementations
│   └── figures/               # One implementation for each of Figures 5-10
├── configs/paper.json         # Manuscript settings and unresolved inputs
├── data/example/              # Small documented CSV/JSON input example
├── docs/                      # Implementation, provenance, reproducibility
│   ├── assets/paper/          # Original manuscript Figures 1-10, not redrawn
│   └── experiments/           # One documentation page per experimental figure
├── results/paper_reported/    # Transcribed manuscript numbers
├── results/demo/              # Actual local synthetic-run outputs
├── tests/                     # Accounting, feasibility, and solver tests
└── .github/workflows/         # Manual-only checks; no push or PR execution
```

## Five baselines and their sources

The cited studies were actively searched by title and author, with DOI metadata checked against Crossref and code candidates searched through GitHub. Search evidence and limits are documented in [BASELINE_SOURCES.md](docs/BASELINE_SOURCES.md). Similar repository names are not treated as proof of authorship. No downloaded third-party code is bundled here.

| Method | Source cited by the manuscript | Implemented source (unvalidated) | Important scope difference |
|---|---|---|---|
| **ODB** | Dreher et al., EEM 2019, [10.1109/EEM.2019.8916532](https://doi.org/10.1109/EEM.2019.8916532) | Stateful limit order book and optional multi-period unit-commitment MILP | Independent portfolio model; separate portfolio API needs supplied unit data |
| **OA** | K.C. and Verma, Applied Energy 2023, [10.1016/j.apenergy.2023.120689](https://doi.org/10.1016/j.apenergy.2023.120689) | A single concentrated-liquidity pool using the same accounting engine | Manuscript-style single-pool adaptation; not verified original author code |
| **DPN** | Paudel et al., IEEE TSG 2020, [10.1109/TSG.2020.2997956](https://doi.org/10.1109/TSG.2020.2997956) | Concave utility responses, supply/network dual prices and constrained recovery | Utility response and step schedule are explicit reconstruction choices |
| **DA** | Sim, Lee, and Yoon, Applied Energy 2025, [10.1016/j.apenergy.2024.124543](https://doi.org/10.1016/j.apenergy.2024.124543) | Welfare LP, Clarke-pivot transfers, budget reports and optional edge reduction | **Not** the published MTR/modified-VCG rule; no pipeline truthfulness claim |
| **ADMM** | Steven, Klymenko, and Short, Applied Energy 2027, [10.1016/j.apenergy.2026.128852](https://doi.org/10.1016/j.apenergy.2026.128852) | Participant proximal solves, network consensus and adaptive penalty | **Not** unbalanced three-phase AC investment design or spatiotemporal decomposition |

For OA, total initial energy liquidity equals the sum of the regional pools' initial energy allocations. The default common interval intersects regional intervals; an empty intersection raises a configuration error. Explicit bounds are also supported. Equal total energy liquidity does not imply equal money liquidity when tariff bounds differ.

## Quick start

Use Python 3.10 or newer. No GPU, commercial optimizer, blockchain account, or private credential is required for the included demonstration.

```bash
git clone https://github.com/whd2002/EMAD-Energy-Market.git
cd EMAD-Energy-Market
python -m venv .venv
```

Activate the environment on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Or on Linux/macOS:

```bash
source .venv/bin/activate
```

The following commands are documentation for optional future use. They were not run for this update. Install and, when requested, run all six methods:

```bash
python -m pip install -e ".[test]"
python -m experiments.run --users 48 --regions 4 --slots 4 --seed 42 --output results/runs/first-run
```

To run only EMAD:

```bash
python -m experiments.run --methods EMAD --users 128 --regions 8 --slots 24 --seed 7 --output results/runs/emad-128
```

The seed controls synthetic order generation. All selected methods receive the same input orders and network, with independent reset states. The output directory records an input hash, exact generated input data, environment information, per-slot metrics, trades, diagnostic convergence traces, and AMM settlement details. Existing completed runs cannot be silently overwritten.

## Experimental design in the manuscript

The supplied preprint evaluates a market constructed from PyPSA-Eur, covering one representative week with hourly resolution. The table below records manuscript settings, not properties of the included synthetic example.

| Component | Manuscript setting |
|---|---|
| Evaluation period | July 10-16, 2019, inclusive |
| Temporal resolution | 1 hour; 168 hourly slots |
| Participants | 512 total |
| Participant composition | 192 producers, 160 consumers, 160 prosumers |
| Regional DEXs | 37 |
| Reported transactions | 86,794 |
| Buy quantity | Mean 286 MWh; standard deviation 118 MWh |
| Sell quantity | Mean 273 MWh; standard deviation 129 MWh |
| Network | 3,803 substations; 7,072 high-voltage lines |
| Mean line capacity | 1,250 MVA |
| Voltage bounds | 0.9-1.1 per unit |
| Swap fee | 0.3% |
| Simulated blockchain block time | 12 seconds |
| Scaling factors | 0.5×, 1.0×, 1.5×, and 2.0× users |
| Reported compute device | NVIDIA GeForce RTX 4090, 24 GB |

The included code uses **MWh and currency/MWh** consistently. The paper's token interpretation is one E-token per kWh; therefore 1 MWh corresponds to 1,000 E-tokens. The demonstration is an economic simulator with floating-point quantities, not an ERC-20 implementation. It does not simulate 12-second mining or GPU execution.

There are unresolved reproducibility details. For example, 512 users submitting one order per hour for 168 hours implies 86,016 orders, which differs from the reported 86,794 transactions. The precise transaction-counting convention, dataset snapshot, user-to-bus mapping, regional hourly tariffs, LP endowments, and random seeds are not included with the manuscript. These are recorded in [REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) rather than silently filled with invented values.

## Results reported in the manuscript

The **original experimental figures**, not newly generated replacements, are embedded in their corresponding documentation pages:

| Figure | Original result and documentation | Source implementation |
|---|---|---|
| 5(a-d) | [EMAD/DPN/ODB/OA market performance](docs/experiments/figure05.md) | [figure05.py](experiments/figures/figure05.py) |
| 6(a-d) | [DA/ADMM, completion, and matching runtime](docs/experiments/figure06.md) | [figure06.py](experiments/figures/figure06.py) |
| 7(a-d) | [User scaling, utilities, HHI, and prices](docs/experiments/figure07.md) | [figure07.py](experiments/figures/figure07.py) |
| 8(a-b) | [Manipulation costs and supply-demand response](docs/experiments/figure08.md) | [figure08.py](experiments/figures/figure08.py) |
| 9(a-d) | [Stress-test utility and completion](docs/experiments/figure09.md) | [figure09.py](experiments/figures/figure09.py) |
| 10(a-d) | [Stress-test price dynamics](docs/experiments/figure10.md) | [figure10.py](experiments/figures/figure10.py) |

**The following values are transcribed from Figure 6 on page 16. They have not been reproduced by this repository.**

### Market completion

| Method | Reported energy completion rate |
|---|---:|
| EMAD | **86%** |
| ADMM | 75% |
| DA | 70% |
| ODB | 62% |
| DPN | 57% |
| OA | 45% |

EMAD's reported improvement over the strongest baseline is **11 percentage points**: 86% minus 75%. Expressed relative to that baseline, the improvement is approximately **14.7%**. These two quantities are different and should not be conflated.

The manuscript defines completion as cleared energy divided by cleared plus grid-settled energy. The local runner makes its denominator explicit: delivered peer-market energy plus unmet buyer demand plus unsold seller supply. It also reports buyer fill rate separately. An exact reproduction must resolve whether the original experiment used the same treatment of seller-side grid exports and physical losses.

### Matching runtime

| User scale | Minimum | Mean | Maximum |
|---|---:|---:|---:|
| 0.5× | 0.65 s | 1.21 s | 1.53 s |
| 1.0× | 0.81 s | 1.37 s | 1.94 s |
| 1.5× | 0.92 s | 1.64 s | 2.67 s |
| 2.0× | 1.04 s | 1.98 s | 3.16 s |

The manuscript describes these timings as the time to match a buy order. The local runner measures the wall-clock duration of clearing an entire slot, including implementation-specific work. They are different measurement units and must not be placed in the same speedup calculation.

### Other reported findings

The paper reports higher buyer and seller utilities, lower market concentration, and a more concentrated price distribution for EMAD. It also discusses the cost of price manipulation and the responsiveness of energy prices to supply-demand changes. Several plots show normalized quantities without sufficient underlying numerical data to reconstruct exact values. This repository describes those findings qualitatively and does not invent missing tables or digitize uncertain points as exact measurements.

The reported security and incentive arguments also rely on modeling assumptions. The Python implementation does not demonstrate universal manipulation resistance, deploy a trusted oracle, or establish incentive compatibility for the reconstructed comparison mechanisms.

## Regional stress experiments

The manuscript studies four supply-demand shocks:

| Scenario | Abbreviation | Experimental multiplier |
|---|---|---|
| Emergency Demand Response | EDR | Demand ×2 |
| Dispatchable Load | DL | Demand ×0.5 |
| Generation Curtailment | GC | Supply ×0.5 |
| Reserve Capacity Activation | RCA | Supply ×2 |

The synthetic scenario generator applies the multiplier to **region R0** and preserves other regions. This makes the spatial extent of the intervention explicit. The EDR prose in the manuscript mentions load reduction while specifying doubled demand; the code follows the stated numeric multiplier and records this interpretation.

```bash
python -m experiments.run --scenario gc --seed 42 --output results/runs/gc-42
python -m experiments.sweep --users 48 --regions 4 --slots 4 --seeds 7 42 2026 --output results/runs/stress-sweep
```

The sweep evaluates normal operation and all four stresses with the same selected seeds. A new output directory is required when repeating a completed sweep.

## Figure-by-figure source code

Each experimental figure has its own module in `experiments/figures/`, with the same panel types and method/scenario order as the manuscript: volume-price heatmaps, completion bars, matching-time bars, utility bars, HHI lines, price boxplots, broken-axis manipulation costs, supply-demand overlays, stress comparison bars, and time-series insets.

The scripts consume explicitly supplied CSV measurements and normalization references. They do not invent missing samples, infer confidence bands from a single run, or substitute the older synthetic demonstration for the author's experimental results. Empty header templates and the input specification are in [data/paper_figures/](data/paper_figures/README.md).

No new figures have been rendered from these modules. The original manuscript images remain the documentation illustrations. The old generated benchmark image and the custom Mermaid diagram have been removed. Numerical files from the earlier synthetic demonstration remain only as historical artifacts, not as paper figure inputs.

## Bring your own data

Provide three files in a directory:

1. `orders.csv`: order ID, user ID, slot, side, region, node, energy in MWh, limit price, and arrival sequence.
2. `network.json`: node IDs and branches with source, target, per-unit resistance, per-unit reactance, and MW capacity.
3. `tariffs.json`: regional feed-in and retail tariff pairs, in currency/MWh.

```bash
python -m experiments.run --data data/example --output results/runs/file-input
```

The exact schema, unit requirements, mapping responsibilities, and external-network preparation instructions are in [DATA.md](docs/DATA.md). The current CSV/JSON loader accepts fixed regional tariffs across a run. Hourly tariff changes require separate slot-specific cases or an extension to the loader; they are not silently approximated by a single average.

[PyPSA-Eur](https://github.com/PyPSA/pypsa-eur) is the upstream network source named by the paper. Its current outputs are not automatically equivalent to the manuscript's historical experiment. Pin the relevant upstream version and preserve the network preprocessing configuration, input licenses, snapshots, and participant mapping before claiming reproduction.

## Evaluation metrics and artifacts

The runner records energy completion, buyer fill rate, delivered and injected energy, losses, grid imports and exports, buyer utility, seller utility, supplier HHI, weighted transaction price, price dispersion, fee totals, and per-slot runtime. Supplier HHI uses percentage shares and therefore lies on the conventional 0-10,000 scale. This is an explicit subset convention; the manuscript refers more broadly to participant market shares.

Every completed run includes:

| Artifact | Purpose |
|---|---|
| `manifest.json` | Data provenance, input SHA-256, environment, seed, method list, and modeling conventions |
| `inputs.json` | Exact orders, tariffs, and network used by the run |
| `metrics.csv` | One row per method and slot |
| `trades.csv` | Individual allocations, payments, receipts, and physical energy quantities |
| `diagnostics.json` | Convergence status, algorithm distinctions, pool finalization, and loss accounts |

Figure-specific aggregation is documented alongside each experimental figure. Energy completion is calculated from summed numerator and denominator energies rather than an unweighted mean of slot percentages. The plotting modules require genuine per-match timings for Figure 6(d); whole-slot runtimes are not silently substituted.

## Testing and research quality

The retained test source covers earlier reserve, accounting, screening, dispatch and provenance interfaces. It has not been run or updated to establish coverage of the expanded algorithms.

GitHub Actions is configured for manual dispatch only, with no automatic push or pull-request runs. The expanded EMAD engine, all five baselines, shared infrastructure and figure-specific code have not been executed, tested, compiled, linted or otherwise validated in this revision, as requested by the author. Historical results do not apply to these changes.

## Current scope and next research steps

The principal remaining work for a paper-grade reproduction is to supply the original dataset and preprocessing, replace documented baseline adapters with verified author implementations or equation-complete reproductions, integrate and validate the physical-network model used in the original experiments, and run the full statistical evaluation with preserved seeds and environments.

The manuscript also identifies limitations including atomic unsplit orders, oracle dependence, and deployment constraints. This repository keeps those boundaries visible. It contains no production smart contracts, private keys, login credentials, SCADA integration, or live energy-control commands.

## Citation

The supplied document is labeled as a preprint submitted to Elsevier. No acceptance, publication date, or DOI for EMAD itself is asserted here. Update the citation once final publication metadata are available.

```bibtex
@unpublished{wang_emad,
  title = {Unlocking Liquidity in Cross-Regional Energy Markets with an Automated Market Maker-Based Exchange Mechanism},
  author = {Wang, Hengdi and Feng, Yebo and Zhu, Konglin and Zhang, Lin and Xu, Jiahua},
  note = {Author-supplied preprint submitted to Elsevier}
}
```

Please also cite the original baseline studies when using their ideas. Bibliographic entries are provided in [references.bib](references.bib).

## Rights and contributions

The original software and repository documentation are open source under the [MIT License](LICENSE). Original manuscript figure images are excluded from the software license and retain their original rights; the complete PDF is not redistributed. Figure provenance is recorded in `docs/assets/paper/provenance.json`. Third-party publications, data, and separately licensed materials retain their own terms. See [NOTICE.md](NOTICE.md) for the licensing scope.

For contributions, include the precise equation or upstream source, the data and parameter assumptions, a runnable example, and meaningful validation. See [CONTRIBUTING.md](CONTRIBUTING.md).

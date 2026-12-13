<div align="center">

# EMAD

### Unlocking Liquidity in Cross-Regional Energy Markets<br>with an Automated Market Maker-Based Exchange Mechanism

**Cross-regional energy trading · Concentrated liquidity · Grid-aware allocation**

Hengdi Wang · Yebo Feng · Konglin Zhu · Lin Zhang · Jiahua Xu

Beijing University of Posts and Telecommunications · Nanyang Technological University · University College London

[![Tests](https://github.com/whd2002/EMAD-Energy-Market/actions/workflows/tests.yml/badge.svg)](https://github.com/whd2002/EMAD-Energy-Market/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![Status](https://img.shields.io/badge/status-research%20implementation-1d8a99)

[Quick start](#quick-start) · [Method](#how-emad-works) · [Experiments](#experimental-design-in-the-manuscript) · [Results](#results-reported-in-the-manuscript) · [Baselines](#five-baselines-and-their-sources) · [中文说明](README.zh-CN.md)

</div>

> **Implementation status.** This repository contains a newly written research implementation based on the supplied manuscript, together with five independently written baseline adapters. It is not the original experiment code. The runnable example uses synthetic data and an approximate network backend. Manuscript values are explicitly labeled **reported**, and are never presented as measurements produced by this code. In particular, the DA adapter does not implement the cited modified VCG/MTR mechanism, and the ADMM adapter does not implement the cited three-phase AC design problem. See the [fidelity matrix](docs/IMPLEMENTATION_STATUS.md) before using comparative results in a publication.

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

These are contributions described in the manuscript. This repository's tests establish accounting and algorithmic properties of the implementation; they do not independently establish every economic claim made in the paper.

## How EMAD works

```mermaid
flowchart LR
    A[Hourly orders and regional tariffs] --> B[Initialize regional pools]
    B --> C[Local seller energy commitments]
    C --> D[Buyer request]
    D --> E[Evaluate eligible sellers across pools]
    E --> F[Network feasibility and delivery losses]
    F --> G[Minimum feasible buyer payment]
    G --> H[Atomic reserve and trade accounting]
    H --> I[Loss-token account]
    H --> J[Return unsold commitments]
    J --> K[Distribute remaining assets to LPs]
```

### 1. Initialization and concentrated liquidity

Let the regional feed-in and retail tariffs be $p_{lo}$ and $p_{up}$. The pool starts at the equilibrium price in Equation (13):

$$p_{eq}=\frac{4p_{lo}p_{up}}{(\sqrt{p_{lo}}+\sqrt{p_{up}})^2}.$$

For liquidity $L$, the virtual energy and money reserves follow Equation (10):

$$E_{virt}=\frac{L}{\sqrt{p_{up}}},\qquad M_{virt}=L\sqrt{p_{lo}}.$$

Only real reserves can be transferred or distributed. Virtual reserves shape the pricing curve and are removed from the settlement calculation. The initial invariant is

$$K=(E_{real}+E_{virt})(M_{real}+M_{virt})=L^2.$$

`emad/pool.py` implements these relations, proportional initialization-stage liquidity additions, buy and sell quotations, reserve updates, and finalization. Swap fees are denominated in money and remain in real reserves, following the account updates in Equations (20) and (24). Consequently, the invariant grows when fees are retained. The implementation recomputes the current invariant for each quotation rather than incorrectly keeping the fee-free initial product constant forever.

### 2. Sell commitments and atomic buy orders

Sellers submit commitments to their own regional pool and receive money according to the current pricing curve. Each commitment preserves its original quote and fee so that an unexecuted portion can be refunded consistently at the end of the slot.

A buyer requests an exact delivered quantity. The matcher checks each eligible seller's remaining commitment, determines the extra energy needed for transmission losses, obtains the corresponding pool quote, and checks the buyer's local tariff and limit price. The least expensive feasible candidate is selected. Rejected quotes do not mutate pool or network state.

**EMAD orders are atomic.** A single buy order is not split across several sellers or liquidity pools. This follows the limitation stated in Section 7.1. The implementation enumerates candidates directly; it does not claim to implement the appendix's dual-subgradient selection routine or to reproduce its reported timing.

### 3. Grid screening and energy losses

The default runnable backend builds a signed DC power-transfer distribution factor matrix. It checks all branch flows, including loop flows on meshed networks, and estimates the incremental resistive loss of a transaction. Energy tokens representing nonnegative delivery losses are recorded separately from delivered energy.

This backend is an approximation: reactive power is omitted, nominal voltages are used unless external voltage sensitivities are supplied, and loss compensation is accounted for financially rather than solved as a full AC redispatch. Passing this screen is **not** an AC-feasibility certificate. `common/ocpf.py` separately implements the manuscript's fixed-point equations for caller-supplied radial feeder/path matrices and reports nonconvergence explicitly. It is tested against an analytically solvable one-branch case; it is not automatically substituted for a meshed European transmission network.

### 4. Finalization and liquidity-provider accounting

At the end of the slot, the unsold fraction of each seller commitment is returned. The seller returns the proportional gross money receipt and receives the corresponding fee refund, following Equation (35). The remaining **real** energy and money reserves are then distributed according to LP shares. Fees are included in money distributions and are not paid a second time.

The pool is closed after finalization. It cannot accept additional swaps or be finalized twice. The benchmark initializes a new pool set for each slot, consistent with the manuscript's hourly lifecycle.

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
├── experiments/               # CLI, plotting, and stress sweeps
├── configs/paper.json         # Manuscript settings and unresolved inputs
├── data/example/              # Small documented CSV/JSON input example
├── docs/                      # Implementation, provenance, reproducibility
├── results/paper_reported/    # Transcribed manuscript numbers
├── results/demo/              # Actual local synthetic-run outputs
├── tests/                     # Accounting, feasibility, and solver tests
└── .github/workflows/         # Automated checks
```

## Five baselines and their sources

The cited studies were actively searched by title and author, with DOI metadata checked against Crossref and code candidates searched through GitHub. Search evidence and limits are documented in [BASELINE_SOURCES.md](docs/BASELINE_SOURCES.md). Similar repository names are not treated as proof of authorship. No downloaded third-party code is bundled here.

| Method | Source cited by the manuscript | Runnable implementation | Important scope difference |
|---|---|---|---|
| **ODB** | Dreher et al., EEM 2019, [10.1109/EEM.2019.8916532](https://doi.org/10.1109/EEM.2019.8916532) | Continuous limit order book; price-time priority; resting-price execution with buyer loss compensation | Does not reproduce portfolio unit-commitment MILP |
| **OA** | K.C. and Verma, Applied Energy 2023, [10.1016/j.apenergy.2023.120689](https://doi.org/10.1016/j.apenergy.2023.120689) | A single concentrated-liquidity pool using the same accounting engine | Manuscript-style single-pool adaptation; not verified original author code |
| **DPN** | Paudel et al., IEEE TSG 2020, [10.1109/TSG.2020.2997956](https://doi.org/10.1109/TSG.2020.2997956) | Projected producer-price updates and consumer demand allocation | Utility response and step schedule are explicit reconstruction choices |
| **DA** | Sim, Lee, and Yoon, Applied Energy 2025, [10.1016/j.apenergy.2024.124543](https://doi.org/10.1016/j.apenergy.2024.124543) | Welfare LP, network screening, individually rational midpoint settlement | **Not** the published MTR/modified-VCG transfer rule; no truthfulness claim |
| **ADMM** | Steven, Klymenko, and Short, Applied Energy 2027, [10.1016/j.apenergy.2026.128852](https://doi.org/10.1016/j.apenergy.2026.128852) | Convex local dispatch, consensus projection, primal/dual updates | **Not** unbalanced three-phase AC design or spatiotemporal network decomposition |

For OA, total initial energy liquidity equals the sum of the regional pools' initial energy allocations. A common feasible tariff interval is obtained by intersecting regional intervals; an empty intersection produces no AMM trades. Equal total energy liquidity does not imply equal money liquidity when tariff bounds differ.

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

Install, test, and run all six methods:

```bash
python -m pip install -e ".[test]"
python -m pytest -q
python -m experiments.run --users 48 --regions 4 --slots 4 --seed 42 --output results/runs/first-run
python -m experiments.plot results/runs/first-run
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

## Actual runnable demonstration

The [included demo](results/demo/) is a local run of 48 participants, 4 regions, 4 slots, and seed 42. Its data are synthetic; network impedances, tariffs, LP liquidity, participant timing, and limit-price sampling are explicit demonstration choices. There is no built-in adjustment that forces EMAD to outperform the comparison methods.

![Actual synthetic benchmark](results/demo/benchmark.png)

Results can differ substantially from the manuscript, including the ranking of mechanisms. Atomic EMAD orders and partially fillable bilateral baseline orders are different allocation rules. Sequential methods and batch methods also see order timing differently. These factors are documented so that a reader can interpret a benchmark instead of treating every numerical difference as a scientific conclusion.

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
| `benchmark.png` | Generated comparison figure, after running the plotting command |

The default chart uses arithmetic means of per-slot metrics. An energy-weighted aggregate completion rate must instead be calculated from summed numerator and denominator energies; the two statistics need not be equal.

## Testing and research quality

The tests check equilibrium initialization, virtual-reserve separation, the fee-free invariant, fee growth, rejected-order atomicity, seller refunds, LP money conservation, tariff protection, resource limits, cross-regional execution, non-splitting of EMAD buy orders, thermal constraints, counterflows, supplied voltage sensitivities, OC-PF convergence, ADMM consensus, seeded generation, and output provenance.

GitHub Actions runs the tests and a small six-method demonstration on Python 3.10 and 3.12. CI success establishes that the checked implementation behaves as expected on these tests; it does not certify real-grid safety or validate the manuscript's empirical results.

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

This repository does not assign an open-source license on behalf of the authors. Until the owner adds a license, no broad reuse permission should be inferred from repository visibility. The supplied manuscript PDF is not redistributed. Third-party data and code retain their own terms.

For contributions, include the precise equation or upstream source, the data and parameter assumptions, a runnable example, and meaningful validation. See [CONTRIBUTING.md](CONTRIBUTING.md).

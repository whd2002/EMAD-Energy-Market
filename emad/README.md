# Proposed EMAD mechanism

This directory implements regional liquidity pools, seller selection, atomic market accounting, finalization, and supplied-data penalty assessment.

| Module | Purpose |
|---|---|
| `config.py` | Typed lifecycle, funding, LP, and routing settings |
| `pool.py` | Eqs. 9–16 reserves, fee-bearing swaps, refunds and LP shares |
| `routing.py` | Cross-region candidate screening, exact feasible selection, optional projected multipliers |
| `engine.py` | Slot lifecycle, explicit wallets, escrow, loss account, physical commit and rollback |
| `counterfactual.py` | Fixed-endowment actual/truthful replay and metered shortfall assessment |
| `penalties.py` | Externality expression and tolerance-aware penalty multiplier |
| `market.py` | Stable `clear` interface delegating to the full engine |

Buy orders are not split. Sellers deposit energy commitments; their proceeds are escrowed and released upon allocation. Unexecuted proceeds reverse during finalization. Multiple LP contributions remain identifiable. Optional external-grid fallback is accounted financially, not redispatched physically.

`EMADConfig` exposes routing, retries, grid settlement, explicit balances, LP positions, and ledger detail. Automatic funding is a disclosed simulation convenience. Counterfactual replay requires fixed explicit endowments.

**Source-only expansion:** no code or tests were run. The dual route retains an enumerated feasible incumbent and is not an exact Appendix D reproduction.

[Equation and lifecycle guide](../docs/ALGORITHM_IMPLEMENTATION.md) · [Original method figures](../docs/METHOD.md)


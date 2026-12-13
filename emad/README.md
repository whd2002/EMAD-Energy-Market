# Proposed EMAD mechanism

This directory implements the proposed method's pool accounting, atomic cross-regional seller selection, and explicit penalty helpers.

| Module | Responsibility | Mathematical connection |
|---|---|---|
| `pool.py` | Equilibrium setup, virtual reserves, quotes, fees, and LP settlement | Manuscript Eqs. (9)–(16), (20), (24), (35)–(38) |
| `market.py` | Local seller commitments, feasible buyer selection, loss tracking, finalization | Eqs. (18), (21), (31)–(32) and Algorithms 1–3 |
| `penalties.py` | Reduced shortfall and externality calculation helpers | Related to Section 5; not a complete truth-data/counterfactual pipeline |

The implementation selects one seller and one pool per buy order. Candidate search is exhaustive, and physical screening uses the shared approximate backend. LP energy is not introduced as a separate physical seller. Original figure and equation explanations are in the [main method section](../README.md#how-emad-works).

[Detailed fidelity boundaries](../docs/IMPLEMENTATION_STATUS.md)


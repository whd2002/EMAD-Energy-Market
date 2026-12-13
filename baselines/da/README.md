# Double Auction (DA)

This directory implements welfare allocation and participant-level externality transfers with visible operator budget accounting.

Source: Sim, Lee and Yoon, Applied Energy 2025, [DOI](https://doi.org/10.1016/j.apenergy.2024.124543).

`market.py` solves a loss-aware welfare LP over shared resource and network constraints, then reconciles the allocation with physical replay. `payments.py` removes every order of each active participant, resolves the final frozen LP, and derives Clarke-pivot payments. Participants must have a single role within a slot.

The default `payment_rule="vcg"` reports buyer payments, seller receipts, counterfactual welfare, utilities, network cost and operator net balance. A deficit is preserved rather than hidden.

The optional `payment_rule="budget_reduction"` repeatedly removes the smallest active edge welfare contribution and recomputes allocation and transfers. It may eliminate all trades.

This reduction is **not** the published modified VCG/MTR rule. Candidate screening, loss reconciliation and bid-dependent domain choices prevent claiming truthfulness of the complete physical pipeline, even though the transfer formula is Clarke pivot on the final frozen domain.

**Status:** new source is unexecuted and unvalidated.

[Payment equations and limitations](../../docs/ALGORITHM_IMPLEMENTATION.md#da-externality-transfers-and-budget-reporting)


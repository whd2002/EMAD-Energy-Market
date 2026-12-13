# Decentralized Price Negotiation (DPN)

This directory implements constrained consumer responses and producer/network price coordination, replacing the earlier gain-weighted demand heuristic.

Source: Paudel et al., IEEE TSG 2020, [DOI](https://doi.org/10.1109/TSG.2020.2997956). The local utility and step schedule are independently specified.

`negotiation.py` solves each buyer's concave quadratic utility response using SLSQP and an analytical gradient. Supply mismatches update producer prices above reservation floors. Network violations update nonnegative congestion multipliers. Convergence requires price, network, demand, feasibility and complementarity residuals to satisfy the tolerance.

`market.py` projects negotiated quantities onto joint resource/network constraints without increasing the requested quantities, physically reconciles incremental losses, and settles at producer prices plus the explicit network fee. Network duals coordinate quantities; they are not additional cash transfers.

Configure `curvature`, `regularization`, `step_size`, `network_fee`, `max_iterations`, `tolerance`, and `allow_inexact`. The default allows disclosed feasible recovery from a nonconverged iterate; choose `allow_inexact=False` to fail instead. Diagnostics retain prices, demands, all residuals, and recovery distance.

**Status:** source-only and unvalidated. Recovery is not a proof of equilibrium or reproduction of the original paper's network-pricing model.

[Objective and update equations](../../docs/ALGORITHM_IMPLEMENTATION.md#dpn-nonlinear-response-and-price-coordination)


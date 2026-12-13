# Alternating Direction Method of Multipliers (ADMM)

This directory implements constrained participant-copy consensus over bilateral trading edges and a shared network feasible set.

Source: Steven, Klymenko and Short, Applied Energy 2027, [DOI](https://doi.org/10.1016/j.apenergy.2026.128852). Publication metadata is preserved from the verified DOI.

`consensus.py` contains participant proximal subproblems, buyer/seller local copies, network projection, optional over-relaxation, scaled dual updates, absolute/relative stopping tolerances, and residual-based penalty adaptation. Local objectives include linear bids/costs, optional curvature and explicit network fees.

`market.py` physically reconciles the consensus allocation and provides separately declared midpoint settlement. Nonconvergence raises by default before grid mutation; `allow_inexact=True` explicitly permits a marked nonconverged allocation. Diagnostics include objective/residual histories, dispatch and local/dual arrays.

Parameters include `rho`, `curvature`, `tolerance`, `relative_tolerance`, `max_iterations`, `relaxation`, `adaptive_rho`, `network_fee`, and `allow_inexact`. Legacy `solve_dispatch` remains as a compatibility helper; the clearing path uses `solve_consensus`.

Three-phase physical screening is available through the shared grid interface. This does not convert the convex single-slot optimizer into the cited nonlinear AC investment-design method. Storage, investment and spatiotemporal decomposition are not included. Midpoint settlement does not guarantee individual rationality for quadratic utility.

**Status:** expanded source is unexecuted and unvalidated.

[Consensus equations and model boundary](../../docs/ALGORITHM_IMPLEMENTATION.md#admm-participant-copies-and-network-consensus)


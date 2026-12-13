# Double Auction (DA)

This document explains welfare allocation and local settlement choices, including the absence of the cited modified-VCG/MTR transfer mechanism.

## Reference

Sim, Lee, and Yoon, Incentive-compatible double auction for Peer-to-Peer energy trading considering heterogeneous power losses and transaction costs, Applied Energy 2025.

DOI: https://doi.org/10.1016/j.apenergy.2024.124543

## Local implementation

Welfare-maximizing linear allocation followed by shared physical screening and individually rational midpoint transfers.

## Fidelity boundary

The published MTR and modified VCG payments are not implemented. This adapter makes no incentive-compatibility claim and must not be presented as an exact reproduction.

This is newly written code. The search did not establish an official author implementation for this exact reference. See [source search](../../docs/BASELINE_SOURCES.md) and [implementation status](../../docs/IMPLEMENTATION_STATUS.md).

## Run

From the repository root:

```bash
python -m experiments.run --methods DA --output results/runs/da-demo
```

Each method receives an independent grid state and the same orders. CSV method labels identify local adapters, not author-verified implementations.


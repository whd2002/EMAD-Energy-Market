# Decentralized Price Negotiation (DPN)

This document explains producer-price iteration, consumer demand allocation, convergence diagnostics, and reconstructed model elements.

## Reference

Paudel et al., Peer-to-Peer Energy Trading in Smart Grid Considering Power Losses and Network Fees, IEEE TSG 2020.

DOI: https://doi.org/10.1109/TSG.2020.2997956

## Local implementation

Producer price updates from excess demand, consumer gain-weighted demand allocation, projected prices, diminishing steps, convergence diagnostics.

## Fidelity boundary

The consumer response and step schedule are reconstruction choices; the original network-fee and utility model has not been fully reproduced.

This is newly written code. The search did not establish an official author implementation for this exact reference. See [source search](../../docs/BASELINE_SOURCES.md) and [implementation status](../../docs/IMPLEMENTATION_STATUS.md).

## Run

From the repository root:

```bash
python -m experiments.run --methods DPN --output results/runs/dpn-demo
```

Each method receives an independent grid state and the same orders. CSV method labels identify local adapters, not author-verified implementations.


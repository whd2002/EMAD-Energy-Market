# Order Book (ODB)

This document explains price-time order-book matching, its cited portfolio-trading source, and the omitted unit-commitment features.

## Reference

Dreher et al., A Limit Order Book Based Unit Commitment of a Renewable Energy Unit Portfolio in the European Continuous Intraday Market, EEM 2019.

DOI: https://doi.org/10.1109/EEM.2019.8916532

## Local implementation

Price-time priority and resting-order pricing with buyer-funded transmission losses.

## Fidelity boundary

The cited portfolio unit-commitment MILP is not implemented.

This is newly written code. The search did not establish an official author implementation for this exact reference. See [source search](../../docs/BASELINE_SOURCES.md) and [implementation status](../../docs/IMPLEMENTATION_STATUS.md).

## Run

From the repository root:

```bash
python -m experiments.run --methods ODB --output results/runs/odb-demo
```

Each method receives an independent grid state and the same orders. CSV method labels identify local adapters, not author-verified implementations.


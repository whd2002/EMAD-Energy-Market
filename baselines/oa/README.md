# One AMM (OA)

This document explains the single-pool comparison, common tariff interval, liquidity aggregation, and distinction from verified author code.

## Reference

K.C. and Verma, Decentralized local electricity market model using Automated Market Maker, Applied Energy 2023.

DOI: https://doi.org/10.1016/j.apenergy.2023.120689

## Local implementation

One shared concentrated pool, common tariff intersection, and the same total initial energy liquidity as regional EMAD pools.

## Fidelity boundary

This is the supplied manuscript's single-pool adaptation, not verified original author code. No common tariff intersection means no AMM trades.

This is newly written code. The search did not establish an official author implementation for this exact reference. See [source search](../../docs/BASELINE_SOURCES.md) and [implementation status](../../docs/IMPLEMENTATION_STATUS.md).

## Run

From the repository root:

```bash
python -m experiments.run --methods OA --output results/runs/oa-demo
```

Each method receives an independent grid state and the same orders. CSV method labels identify local adapters, not author-verified implementations.


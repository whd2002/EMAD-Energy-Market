# Actual local synthetic demonstration

Generated with:

```bash
python -m experiments.run --users 48 --regions 4 --slots 4 --seed 42 --output results/demo
python -m experiments.plot results/demo
```

This directory is committed as an inspectable example. To rerun, use a new output directory because completed manifests are protected from overwrite.

Inputs are synthetic. Results do not reproduce the manuscript. Runtime is measured for a whole slot and varies with hardware and background load. The exact input hash, platform, units, and conventions are recorded in `manifest.json`.

The chart displays arithmetic means across slots. To calculate total-energy completion, aggregate `cleared_mwh`, `grid_buy_mwh`, and `grid_sell_mwh` before dividing.

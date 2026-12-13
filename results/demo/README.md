# Actual local synthetic demonstration

This document describes the provenance and limitations of the earlier synthetic numerical artifacts; the removed benchmark image is not part of the current documentation.

Generated with:

```bash
python -m experiments.run --users 48 --regions 4 --slots 4 --seed 42 --output results/demo
```

This directory is committed as an inspectable example. To rerun, use a new output directory because completed manifests are protected from overwrite.

Inputs are synthetic. Results do not reproduce the manuscript. Runtime is measured for a whole slot and varies with hardware and background load. The exact input hash, platform, units, and conventions are recorded in `manifest.json`.

The previously generated benchmark chart has been deleted at the author's request. Only historical numerical artifacts remain. They are not used to populate the paper-figure scripts. No experiments were rerun for the original-figure documentation update.

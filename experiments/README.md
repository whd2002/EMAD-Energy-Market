# Experiment orchestration and paper-figure source

This directory contains optional market execution entry points and the source-only data-processing and plotting modules associated with the manuscript's experimental figures.

| Entry | Responsibility |
|---|---|
| `run.py` | Execute selected methods on common inputs and record per-slot metrics and provenance |
| `sweep.py` | Arrange normal, EDR, DL, GC, and RCA scenario/seed cases |
| `plot.py` | Dispatch an explicitly selected manuscript figure implementation |
| [figures](figures/README.md) | Separate implementations for Figures 5–10 and their 22 panels |

The execution and figure-generation commands are optional interfaces, not tasks performed during the current documentation work. New figure modules remain unexecuted and unvalidated. Paper figures shown in the documentation are original PDF crops, not outputs from these scripts.

[Experimental figure documentation](../docs/experiments/README.md)


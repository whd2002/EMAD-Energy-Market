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

## Solver configuration

`run.py` accepts an optional `--config` JSON path. The `grid` object selects a backend and its constructor parameters; the `methods` object maps method labels to solver options. The runner records both objects in the provenance manifest. [expanded.json](configs/expanded.json) is a parameter example, not a measured or calibrated experiment.

ODB portfolio commitment uses its separate multi-period `clear_portfolio` API and requires actual generation-unit data. Radial OC-PF and three-phase backends require compatible radial inputs and cannot be selected for an arbitrary meshed demo.

The EMAD and baseline expansions are also unexecuted and unvalidated. No commands in this document were run for this revision. [Detailed equations and interfaces](../docs/ALGORITHM_IMPLEMENTATION.md)


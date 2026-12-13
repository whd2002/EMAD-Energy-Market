# Local validation record

This document archives checks on the initial repository version and excludes later, unexecuted figure implementations from those results.

**Historical record only.** This describes the first repository version. The subsequent original-figure and per-figure-code update was explicitly not run or validated. New `experiments/figures/` modules are outside the scope of the historical checks below. The generated demo image has been removed and automatic CI is disabled.

Validation performed on 2026-12-13 (user-local date), Python 3.12.2, Windows.

| Check | Observed result |
|---|---|
| `python -m pytest -q` | 23 passed |
| Six-method demo, 48 users, 4 regions, 4 slots, seed 42 | Completed all 24 method-slot runs |
| Normal + EDR/DL/GC/RCA, 12 users, 2 regions, 1 slot, seeds 7 and 42 | Completed all 10 scenario-seed cases, 60 method-slot runs |
| CSV/JSON example through the public CLI | All six methods completed |
| Editable package installation without reinstalling dependencies | Completed |
| Local Markdown links | Verified |
| Generated demo plot | Visually inspected for legible labels and layout |

The committed synthetic demonstration is in `results/demo/`. Additional smoke-run outputs remain under the git-ignored `results/runs/` directory. GitHub Actions is configured to repeat tests on Python 3.10 and 3.12; this local record is not a claim that remote CI has completed.

These checks cover functional behavior. They do not establish exact reproduction of manuscript tables, author-verified baseline fidelity, or full AC network feasibility.

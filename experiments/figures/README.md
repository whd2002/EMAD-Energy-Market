# Figure-specific processing and plotting modules

This directory maps each of the manuscript's six experimental figures to its own source implementation, covering all 22 panels.

| Source | Figure responsibility |
|---|---|
| `figure05.py` | EMAD/DPN/ODB/OA transaction volume-price heatmaps |
| `figure06.py` | DA/ADMM heatmaps, energy completion, and per-match timing |
| `figure07.py` | User-scale utilities, HHI curves, and price boxplots |
| `figure08.py` | Measured manipulation capital and supply-demand price traces |
| `figure09.py` | EDR/DL/GC/RCA utility and completion comparisons |
| `figure10.py` | Stress-price trajectories and late-period insets |
| `common.py` | Shared input, normalization, aggregation, and plotting conventions |
| `prepare_measurements.py` | Explicit conversion of supplied trade and metric records |

The source has not been executed or validated. It requires author-supplied records and does not create fake observations for missing measurements. [Input schemas](../../data/paper_figures/README.md) · [Original figures and panel documentation](../../docs/experiments/README.md)


# Paper experiments: original figures and matching source code

This index connects each experimental figure to its original image, panel-level explanation, required measurements, and source module.

本目录按论文原图编号组织全部实验结果。图像直接来自论文 PDF；代码仅编写，不运行、不验证，也不生成替代图。

| Figure | Paper page | Panels | Original figure and documentation | Implementation |
|---|---:|---:|---|---|
| 5 | 16 | 4 | [Market distributions](figure05.md) | [figure05.py](../../experiments/figures/figure05.py) |
| 6 | 16 | 4 | [Completion and runtime](figure06.md) | [figure06.py](../../experiments/figures/figure06.py) |
| 7 | 17 | 4 | [Scaling and economic outcomes](figure07.md) | [figure07.py](../../experiments/figures/figure07.py) |
| 8 | 17 | 2 | [Manipulation and supply-demand response](figure08.md) | [figure08.py](../../experiments/figures/figure08.py) |
| 9 | 18 | 4 | [Stress performance](figure09.md) | [figure09.py](../../experiments/figures/figure09.py) |
| 10 | 18 | 4 | [Stress price dynamics](figure10.md) | [figure10.py](../../experiments/figures/figure10.py) |

There are six figure implementations covering all 22 panels. The input contract is in [data/paper_figures/README.md](../../data/paper_figures/README.md). Empty CSV templates define the expected measurements; no synthetic samples are supplied as manuscript data.

The functions aggregate explicitly supplied experimental records and implement the corresponding plots. They are not evidence that the underlying experimental protocols or the scientific results have been reproduced. In particular, manipulation costs and per-match timing require their own measured inputs; a generic AMM simulator is not substituted for them.

## Optional future entry points — not executed

```bash
python -m experiments.figures.figure05 --data data/paper_figures --output results/runs/figures/figure05.png
python -m experiments.figures.figure06 --data data/paper_figures --output results/runs/figures/figure06.png
python -m experiments.figures.figure07 --data data/paper_figures --output results/runs/figures/figure07.png
python -m experiments.figures.figure08 --data data/paper_figures --output results/runs/figures/figure08.png
python -m experiments.figures.figure09 --data data/paper_figures --output results/runs/figures/figure09.png
python -m experiments.figures.figure10 --data data/paper_figures --output results/runs/figures/figure10.png
```

These are usage documentation, not commands run during this update. The author must supply data and choose whether to execute them later. Original paper images remain separate from any future generated outputs.

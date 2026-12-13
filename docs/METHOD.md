# Original manuscript scenario and method figures

This document presents original Figures 1–4 in context and links the scenario, lifecycle, architecture, and information flow to the implementation.

These images are cropped from the supplied paper with the printed caption paragraphs removed. Diagram labels are retained; the figure titles and explanations are provided as editable document text. Source pages and crop rectangles are recorded in [provenance.json](assets/paper/provenance.json).

## Figure 1 — System preliminaries / 场景图

![Original Figure 1](assets/paper/figure-01.png)

Page 5. Regional AMM-based DEXs connect buyers, sellers, liquidity pools, and physical/token flows. This is also the first illustration on the repository homepage.

## Figure 2 — Time flow of market operation

![Original Figure 2](assets/paper/figure-02.png)

Page 6. The tariff bounds vary across time slots; each slot contains initialization, transaction processing, and finalization.

## Figure 3 — System design / 方法图

![Original Figure 3](assets/paper/figure-03.png)

Page 7. The detailed three-stage architecture corresponds to concentrated-liquidity setup, order matching, network calculations, asset allocation, and on-chain/off-chain data handling.

## Figure 4 — Participant information flow

![Original Figure 4](assets/paper/figure-04.png)

Page 8. The original flow diagram describes interactions among buyers, sellers, pools, LPs, and the zero account. Labels within the diagram are retained; the printed caption below it has been cropped out.

Method code: [pool.py](../emad/pool.py), [market.py](../emad/market.py), [penalties.py](../emad/penalties.py).

[Original experimental figures 5–10](experiments/README.md) · [Repository introduction](../README.md)

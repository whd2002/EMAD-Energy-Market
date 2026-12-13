# Order Book (ODB)

This directory separates continuous market microstructure from generation-portfolio scheduling.

Source: Dreher et al., EEM 2019, [DOI](https://doi.org/10.1109/EEM.2019.8916532). Bibliographic attribution is verified; an official source implementation was not identified.

## Modules

- `book.py`: price-time heaps, revision tracking, resting-price matching, partial fills, cancellation ownership, and amendment priority.
- `commitment.py`: multi-period MILP with generation/on/start/stop decisions, availability, ramps, minimum durations, initial-state obligations and optional network rows.
- `market.py`: event timeline and portfolio-to-order-book orchestration.

GTC, IOC and FOK instructions are supported; an unfilled FOK attempt restores the order book, trades, and physical state. Reducing quantity at the same price preserves FIFO priority.

## Portfolio inputs

`GenerationUnit` supplies identity, region, node, minimum/maximum output, marginal and commitment costs, ramps, minimum durations, and initial state. `schedule_portfolio` also needs forecast prices and sale capacities per slot. Availability has shape units × slots. Optional network rows map unit generation to lower/upper limits per slot.

`clear_portfolio` takes a grid factory and buyer orders. The default common runner does not supply portfolio data and therefore uses the order-book-only path. Minimum-duration obligations are truncated at the horizon end; generated offers do not guarantee full cost recovery after partial clearing.

**Status:** source written only; no execution or verification. This is an independent model, not the original portfolio software.

[Full algorithm guide](../../docs/ALGORITHM_IMPLEMENTATION.md#odb-order-book-and-portfolio-scheduling)


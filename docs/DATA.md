# Data interface

This document specifies the order, network, tariff, and unit conventions needed to prepare an input dataset for the shared market runner.

## Orders

Required CSV columns:

| Field | Type | Meaning |
|---|---|---|
| order_id | string | Unique across the whole input dataset |
| user_id | string | Participant identifier |
| slot | nonnegative integer | Hourly interval index |
| side | buy or sell | Demand or supply commitment |
| region | string | Key in tariff mapping |
| node | string | Node in network.json |
| energy_mwh | positive float | Delivered demand or maximum offered supply |
| limit_price | positive float | Buy willingness to pay or sell reservation price, currency/MWh |
| arrival | nonnegative integer | Ordering within a slot; ties break by order_id |

Supply quantities include energy available for delivery losses. A buyer's quantity is net delivered energy. IDs should be strings; all user input is validated before market execution where practical.

## Network

`network.json` contains `nodes` and `branches`. Each branch has `source`, `target`, `r_pu`, `x_pu`, and `capacity_mw`. The source/target orientation defines the sign convention, not a prohibition on reverse AC flow. Reactance and capacity must be positive; resistance must be nonnegative; the network must be connected.

The demonstration uses a 1,000 MVA system base and one-hour slots. Per-unit impedances must be on this same base. The DC approximation treats an MW limit directly; a manuscript MVA rating cannot be equated to MW without assumptions about reactive power. Do not copy ohmic resistance/reactance values from PyPSA straight into per-unit fields.

The input loader does not currently read transformers, tap changers, shunts, AC voltage control, contingencies, or time-dependent ratings. Those require an extended physical backend.

## Tariffs

`tariffs.json` maps every region to `[feed_in, retail]`. Both values use currency/MWh. Bounds must satisfy `0 < feed_in < retail`. Bounds are fixed for one run. To model time-varying tariff slots, run separately prepared cases or extend the loader explicitly.

## PyPSA-Eur preparation

Upstream project: https://github.com/PyPSA/pypsa-eur

Obtain the specific version used for the study and retain its data license and attribution. Select the intended 168 snapshots, convert physical impedances to a consistent per-unit base, preserve transformer and slack handling, and build explicit participant-to-bus and bus-to-region mappings. Household order data and LP balances are not inferable from the high-voltage topology alone.

Use the included CSV example to verify the schema before preparing a large input. The synthetic generator is not a substitute for the historical dataset. Its Gaussian quantities are clipped at 1 MWh, which changes exact moments; the paper's quoted means and standard deviations are source parameters, not guaranteed empirical moments of a small sample.

# Input measurements for manuscript Figures 5–10

This directory defines the measurement tables and normalization references required by each paper-figure implementation, without populating missing experiment records.

These CSV files intentionally contain headers only. They are schemas, not experimental results. The author supplies the original measurements before deciding whether to run any figure implementation. No script in this update was run or tested.

## Shared conventions

- Method IDs: `EMAD`, `DPN`, `ODB`, `OA`, `DA`, `ADMM`.
- Scenario IDs: `EDR`, `DL`, `GC`, `RCA`.
- `replicate` identifies an independent run or seed, not a sample fabricated from a mean.
- `user_scale` takes 0.5, 1.0, 1.5, or 2.0.
- `trade_fraction` is the actual recorded transaction position divided by the chosen final position, within [0, 1]. Align the sampling grid across replicates before aggregation; the code does not interpolate missing traces.
- Energy is in MWh. Raw prices are currency/MWh. Price definitions must be consistent across methods: document whether fees and transmission losses are included.
- Utilities, HHI scope, grid-energy accounting, and attack capital must use the original experiment's definitions. Numerical similarity to an image is not a substitute for specifying them.

## CSV mapping

| File | Figures | Row interpretation |
|---|---|---|
| `trades.csv` | 5, 6(a/b) | One actual transaction, with method, volume, and price |
| `completion.csv` | 6(c) | One energy-accounting block per method; blocks are summed |
| `matching_times.csv` | 6(d) | One individually timed EMAD matching call, with unique match ID per user scale |
| `scaling_metrics.csv` | 7(a/b/c) | One aggregated method/scale/replicate observation |
| `scaling_prices.csv` | 7(d) | One transaction-price observation at a method/scale/replicate |
| `manipulation_costs.csv` | 8(a) | Observed capital needed to reach one target multiplier in one replicate |
| `response_prices.csv` | 8(b) | One method/replicate/transaction-position price observation |
| `supply_demand.csv` | 8(b) | Demand and supply at one replicate/transaction position |
| `stress_metrics.csv` | 9 | A slot or accounting block for the affected region; sum within scenario/method/replicate |
| `stress_prices.csv` | 10 | Affected-region price at one scenario/method/replicate/transaction position |

## Explicit normalization

Fill positive numeric references in `normalization.json`. `null` means unknown and is intentionally rejected when the corresponding script is eventually run. Values are not inferred by normalizing each method separately, which could erase meaningful differences.

The keys `buyer_utility`, `seller_utility`, `hhi`, and `price` are shared across methods/scales in Figure 7. `price` also controls Figure 8(b); use a separate input directory if the two figures use different price references. `manipulation_cost` controls Figure 8(a). Each stress case has independent buyer/seller utility and price reference keys.

Use `normalization_notes.md` to identify the origin and interpretation of every denominator. If the source measurements are already normalized, specify a reference of 1 and record that the normalization was performed upstream; do not normalize twice.

## Missing original details

The manuscript supplies images and selected summary values, not all underlying transactions, price samples, attack trajectories, or normalization constants. The scripts do not extract numerical samples from pixels, generate fake boxplot distributions, fabricate error bands, or construct per-match timings from whole-slot durations.

## Optional measurement adapter

`experiments/figures/prepare_measurements.py` provides source-only helpers to convert explicit trade/utility records into some of these schemas. It is not invoked automatically and does not run a market. Manipulation-cost records, dynamic price traces, and individual matching times must come from their actual experimental protocols.

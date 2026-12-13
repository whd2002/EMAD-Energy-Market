# Manuscript experiment specification

This directory records experimental settings stated in the manuscript and identifies inputs that are still needed for a complete reproduction.

`paper.json` contains the evaluation week, user composition, regional pool count, network size, tariff/voltage assumptions, fee rate, scaling factors, and required external artifacts. It is a reference specification, not a complete executable experiment configuration.

The reported 86,794 transactions and the 86,016 user-hours implied by 512 users over 168 hours are preserved as distinct values. No additional orders are generated to force agreement. Original orders, participant mappings, time-varying tariffs, LP allocations, and baseline parameterization remain external requirements.

[Reproducibility protocol](../docs/REPRODUCIBILITY.md)


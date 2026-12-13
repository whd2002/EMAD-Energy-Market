# Contributing

This document defines how to contribute mechanism code, data interfaces, source provenance, and experimental documentation while preserving the distinction between the manuscript and the local implementation.

Keep each mechanism in its own directory and use the shared `Order`, `Trade`, and `MarketResult` interfaces. Add source provenance for new equations and separate author-verified upstream code from independent adaptations.

The current author instruction is source-only: do not run experiments, plotting implementations, tests, or code verification unless the author later requests execution. The CI workflow is manual only. Earlier validation records do not apply to newly added figure modules. Do not add expected performance rankings to tests: comparative performance is an experimental outcome.

For any result, include the input hash, seed, exact configuration, data license, and measurement scope. Update the implementation fidelity matrix when reducing or expanding model scope. Do not replace missing publication data with unlabeled synthetic values.

Original software and repository documentation are released under the MIT License. Keep third-party rights and the manuscript-figure exclusions in NOTICE.md intact. Do not include credentials, raw private participant data, or manuscript PDFs without the necessary permission.

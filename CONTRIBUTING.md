# Contributing

Keep each mechanism in its own directory and use the shared `Order`, `Trade`, and `MarketResult` interfaces. Add source provenance for new equations and separate author-verified upstream code from independent adaptations.

Run `python -m pytest -q` and a small six-method benchmark before submitting changes. Add tests when changing accounting, physical feasibility, allocation, or convergence behavior. Do not add expected performance rankings to tests: comparative performance is an experimental outcome.

For any result, include the input hash, seed, exact configuration, data license, and measurement scope. Update the implementation fidelity matrix when reducing or expanding model scope. Do not replace missing publication data with unlabeled synthetic values.

Do not include credentials, raw private participant data, or manuscript PDFs without the necessary permission. The repository owner must choose the project license before an open-source license can be claimed.

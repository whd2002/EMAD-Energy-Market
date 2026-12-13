# Manual workflow controls

This directory defines the manually triggered GitHub Actions workflow for the existing test suite and a small market demonstration.

`tests.yml` uses `workflow_dispatch` only. Pushes and pull requests do not start tests, experiments, or figure rendering. The configured Python versions are 3.10 and 3.12. A maintainer may request a manual run later; no workflow is run as part of the documentation update.

Historical test results are recorded separately in [VALIDATION.md](../../docs/VALIDATION.md). They do not establish correctness of subsequently added figure implementations.


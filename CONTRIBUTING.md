# Contributing

Use Python 3.10–3.12 and a virtual environment:

```bash
python -m pip install -e ".[dev,docs,demo]"
ruff check .
ruff format --check .
mypy src/excipio
pytest --cov=excipio
mkdocs build --strict
python -m build
```

Develop on the single existing feature branch, starting new work from the current
`dev` baseline. Integrate tested work into `dev` for maintainer testing; only the
maintainer promotes `dev` to `main`. Do not create redundant feature branches.

Include regression tests for behavioral changes. Keep tests and queries offline.
Do not submit patient data, private labels, local bundles, caches, or credentials.
Synthetic fixtures must be identified as synthetic. Public snapshots need source,
label version, retrieval date, checksums, and redistribution considerations.

For ontology changes, cite primary identity sources, distinguish exact identity
from clinical avoidance policy, and document mixture/component coverage limits.
Update both copies of the packaged YAML; the suite checks they are identical.
Do not promise clinical safety, equivalence, or performance without validation.

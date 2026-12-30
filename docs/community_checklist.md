# Community contributor checklist

Track the work in [Issue #1](https://github.com/cnusrini/excipio/issues/1).
The initial implementation is available on `dev`. Work on the existing feature
branch; completed work is integrated into `dev` for maintainer testing. Only the
maintainer promotes tested work to `main`. Read the repository's contributing
guide before starting, and use public or synthetic data only.

## Beginner-friendly tasks

Each task is tracked individually with the `good first issue` label so
contributors can pick a bounded change. Completed work remains listed for context.

- [x] **[Document input-format errors (#2)](https://github.com/cnusrini/excipio/issues/2).** Add a tutorial example for an ambiguous
  bare NDC-10, its valid hyphenated form, and an unknown allergen name. Explain how
  to read stderr and exit code 2 without implying clinical clearance.
  Completed in [PR #5](https://github.com/cnusrini/excipio/pull/5), merged through `main`.
- [ ] **[Test nested package containers (#3)](https://github.com/cnusrini/excipio/issues/3).** Add a synthetic SPL fixture containing
  two package levels and assert both package NDCs remain associated with their
  own product; a source-ingredient NDC must not become a package link.
  Acceptance: regression test runs offline without changing public source snapshots.
- [ ] **[Improve screening-result examples (#4)](https://github.com/cnusrini/excipio/issues/4).** Add JSON examples for `SAFE`,
  `FLAGGED`, and `UNKNOWN`, including ontology version and data-quality issues.
  Acceptance: examples are generated from the local fixtures, identify their
  bounded meaning, and introduce no patient data or fabricated clinical results.

- [ ] **[Custom allergen panel walkthrough (#6)](https://github.com/cnusrini/excipio/issues/6).** Add a complete
  limited teaching panel and show local YAML loading through the Python API and CLI.
  Acceptance: required schema fields, sources, versions, group behavior, and mapping
  limits are explained; examples run offline and the strict docs build passes.
- [ ] **[Active ingredient role coverage (#7)](https://github.com/cnusrini/excipio/issues/7).** Add synthetic
  ACTIB/ACTIM/ACTIR cases that preserve role, UNII, and quantities, plus a contrast
  showing that an active-only ingredient is excluded from inactive screening hits.
  Acceptance: focused regression tests pass without modifying public snapshots.

## Follow-on work

These issues include a problem statement, suggested files, acceptance criteria,
and the `help wanted` label. The compiler conflict issue is labeled `bug`; the
others are scoped enhancements. Creating an issue does not mean its capability
has been implemented.

| Issue | Area | Intended outcome |
| --- | --- | --- |
| [#8](https://github.com/cnusrini/excipio/issues/8) | Compiler correctness | Reject incompatible document-level product sets sharing the same label version. |
| [#9](https://github.com/cnusrini/excipio/issues/9) | Ontology schema | Model mixture components and explicit completeness before expanding fragrance screening. |
| [#10](https://github.com/cnusrini/excipio/issues/10) | Offline integration | Specify versioned local terminology and equivalence evidence with source provenance. |
| [#11](https://github.com/cnusrini/excipio/issues/11) | Query performance | Filter and screen formulation candidates in batches instead of loading every product. |
| [#12](https://github.com/cnusrini/excipio/issues/12) | Reproducibility | Include exact bundle and ontology content identifiers in exported screening results. |
| [#13](https://github.com/cnusrini/excipio/issues/13) | Benchmarks | Measure larger pinned workloads, cold/warm timings, and peak resident memory. |

- [ ] Review release metadata and follow the [archival checklist](release_checklist.md)
  before tagging a formal release or requesting a DOI.

## Local contributor checks

```bash
python -m pip install -e ".[dev,docs]"
pytest --cov=excipio
ruff check .
ruff format --check .
mypy --strict src/excipio
mkdocs build --strict
```

Dependency installation needs a prepared environment or network access. Once
installed, the fixture tests and query commands use local inputs only. A cold
installation is not promised to complete offline or within five seconds. The
small fixture suite has been measured locally below five seconds; CI and larger
workloads depend on the runner and dataset.

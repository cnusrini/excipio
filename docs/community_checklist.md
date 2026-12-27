# Community contributor checklist

Track the work in [Issue #1](https://github.com/cnusrini/excipio/issues/1).
The initial implementation is available on `dev`. Work on the existing feature
branch; completed work is integrated into `dev` for maintainer testing. Only the
maintainer promotes tested work to `main`. Read the repository's contributing
guide before starting, and use public or synthetic data only.

## Beginner-friendly tasks

These tasks are intended to be tracked individually with the `good first issue`
label so contributors can pick a bounded change.

- [ ] **[Document input-format errors (#2)](https://github.com/cnusrini/excipio/issues/2).** Add a tutorial example for an ambiguous
  bare NDC-10, its valid hyphenated form, and an unknown allergen name. Explain how
  to read stderr and exit code 2 without implying clinical clearance.
  Acceptance: examples match the existing CLI behavior and strict docs build passes.
- [ ] **[Test nested package containers (#3)](https://github.com/cnusrini/excipio/issues/3).** Add a synthetic SPL fixture containing
  two package levels and assert both package NDCs remain associated with their
  own product; a source-ingredient NDC must not become a package link.
  Acceptance: regression test runs offline without changing public source snapshots.
- [ ] **[Improve screening-result examples (#4)](https://github.com/cnusrini/excipio/issues/4).** Add JSON examples for `SAFE`,
  `FLAGGED`, and `UNKNOWN`, including ontology version and data-quality issues.
  Acceptance: examples are generated from the local fixtures, identify their
  bounded meaning, and introduce no patient data or fabricated clinical results.

## Follow-on work

- [ ] Review fragrance-mix component mappings using primary identity sources;
  preserve `UNKNOWN` behavior until coverage is explicit and reviewed.
- [ ] Define an offline RxNorm/Orange Book crosswalk contract before claiming
  therapeutic equivalence or AB-rated substitution.
- [ ] Benchmark a larger pinned label snapshot and document peak-memory behavior,
  hardware, versions, commands, and source hashes.
- [ ] Review release metadata and follow the archival checklist before tagging a
  formal release or requesting a DOI.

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

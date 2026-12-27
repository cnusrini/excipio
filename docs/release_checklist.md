# Release and reproducibility checklist

- [ ] Review scope, clinical vocabulary, dataset rights, and unresolved limitations.
- [ ] Run the offline quickstart and multi-OS CI; record dependency versions.
- [ ] Run Ruff, strict mypy, pytest with at least 95% branch-inclusive coverage,
      strict MkDocs build, package build, and fresh-wheel installation checks.
- [ ] Re-run `excipio bench` on the exact input snapshot and retain JSON metrics,
      source hashes, runtime versions, workload size, and machine details.
- [ ] Update CHANGELOG, CITATION.cff, and .zenodo.json with actual release details.
- [ ] Have the maintainer test `dev` and promote it to `main`.
- [ ] Build/tag an actual release.
- [x] Enable GitHub Pages via Actions; documentation is hosted at
      https://cnusrini.github.io/excipio/.
- [ ] Configure a Zenodo/GitHub connection and archive the exact released version;
      insert the real DOI only after assignment. No DOI or release is preclaimed.
- [ ] Verify current publication venue instructions independently before submission.

The sample benchmark covers three public labels and four NDC links. It is neither
a clinical evaluation nor a full-DailyMed scalability benchmark. Re-running against
updated labels is a new source snapshot and can change results. Source checksums,
label versions, ontology versions, Python/dependency versions, and build metadata
should travel with reported outputs. Build timestamps intentionally vary; artifact
hashes identify an exact build rather than promising cross-version byte identity.

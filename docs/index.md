# excipio

[Implementation on dev](https://github.com/cnusrini/excipio/tree/dev) ·
[Contributor checklist](https://github.com/cnusrini/excipio/issues/1)

Offline DailyMed SPL ingredient auditing with explained contact-allergen matches.

```bash
python -m pip install -e ".[dev]"
excipio compile data/sample excipio_bundle --release-date 2026-12-25
excipio screen 71297-0010-01 -a "propylene glycol" -b excipio_bundle
excipio inspect -b excipio_bundle --verify
pytest --cov=excipio
```

Run these commands from a checkout, inside a Python 3.10–3.12 virtual environment.
The sample lotion contains listed propylene glycol and is flagged. The fixtures
are public SPL snapshots; synthetic test products never represent marketed drugs.

`SAFE` is a bounded no-match result, not clinical clearance. `UNKNOWN` requires
review. This release does not establish clinical cross-reactivity or therapeutic
equivalence. The default ontology is an incomplete starter vocabulary.

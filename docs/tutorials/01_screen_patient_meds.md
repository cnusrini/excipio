# Screen a medication list

Use package NDCs and allergen names; no patient identifiers are needed.

```python
from excipio import AllergenProfile, ExcipioEngine

profile = AllergenProfile(allergens=["propylene glycol", "lanolin alcohols"])
with ExcipioEngine.load("excipio_bundle", verify_integrity=True) as engine:
    results = engine.screen_medication_list(
        ["71297-0010-01", "21922-0024-11", "99999-9999-99"], profile
    )
    for result in results:
        print(result.ndc, result.status, result.issues)
```

With the checked-in snapshots, the first product is flagged for propylene glycol,
the second for lanolin alcohols, and the nonexistent third NDC is `UNKNOWN`.
Duplicates and input ordering are preserved. Invalid/ambiguous NDC formats raise
an error rather than guessing. The batch uses one product lookup query.

Interpret hits alongside all data-quality issues. `FLAGGED` may coexist with
incomplete source data; it does not imply all ingredients were resolved. `SAFE`
means no listed match within the selected vocabulary, not an assurance against
all allergic or other adverse reactions.

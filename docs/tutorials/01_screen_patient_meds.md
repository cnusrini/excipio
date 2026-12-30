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

## Input errors on the command line

Build a bundle from the public sample labels in `data/sample`:

```bash
excipio compile data/sample excipio_bundle --release-date 2026-12-25
```

A bare ten-digit NDC is ambiguous, because it could split as 4-4-2, 5-3-2 or
5-4-1. The command refuses it rather than guess. It prints nothing to stdout,
writes the error to stderr and exits with code 2:

```console
$ excipio screen 7129701001 --allergen "propylene glycol" --bundle excipio_bundle
Error: Invalid or ambiguous package NDC: '7129701001'; use hyphens or NDC-11
$ echo $?
2
```

The same package with the hyphens printed on its label, `71297-010-01` (5-3-2),
is unambiguous. It is normalized to the NDC-11 `71297001001`, screened, and the
command exits 0. With the sample bundle it is `FLAGGED` for propylene glycol
(output shortened):

```console
$ excipio screen 71297-010-01 --allergen "propylene glycol" --bundle excipio_bundle
[
  {
    "ndc": "71297001001",
    "ontology_version": "2026.12.27-starter",
    "status": "FLAGGED",
...
$ echo $?
0
```

Exit code 0 only means the input was accepted. Read `status`, `hits` and `issues`
as described above. A `SAFE` result is not a clinical safety guarantee.

An allergen name that is not in the panel is an error, not a no-match result.
`unobtainium` below is a made-up name:

```console
$ excipio screen 71297-010-01 --allergen "unobtainium" --bundle excipio_bundle
Error: Unknown allergen: 'unobtainium'; supply a curated panel
$ echo $?
2
```

Check the spelling against the [allergen ontology](../allergen_ontology.md), or pass
a curated panel with `--ontology`. The Python API raises the same errors as
`InvalidNDCError` and `UnknownAllergenError` from `excipio.exceptions`.

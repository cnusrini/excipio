# API and CLI contracts

## Command line

All successful commands emit JSON to stdout. Input/build errors emit an actionable
message to stderr and exit with code 2. A successful `screen` exits 0 for every
clinical status; consumers must inspect `status`, `hits`, and `issues` in JSON.

```text
excipio compile SOURCE OUTPUT --release-date YYYY-MM-DD [--force]
excipio inspect --bundle PATH [--ndc NDC] [--verify]
excipio screen NDC [NDC ...] --allergen NAME [--allergen NAME ...] --bundle PATH
               [--no-cross-reactors] [--ontology YAML]
excipio alternatives NDC --allergen NAME --bundle PATH [--no-cross-reactors]
                     [--ontology YAML]
excipio bench SOURCE --release-date YYYY-MM-DD [--iterations 20]
```

`SOURCE` is a file or directory of XML/ZIP inputs. No command performs a download.
No HTTP API server is included: the Python API and Streamlit demo are the initial
interfaces. The engine context manager closes its read-only database connection.
Use one engine per calling thread. Bundle loading defaults to metadata/footer
validation; `verify_integrity=True` is the full artifact checksum mode.

Two input errors, with the bundle built from the public sample labels in `data/sample`:

```console
$ excipio screen 7129701001 --allergen "propylene glycol" --bundle excipio_bundle
Error: Invalid or ambiguous package NDC: '7129701001'; use hyphens or NDC-11
$ echo $?
2
$ excipio screen 71297-010-01 --allergen "unobtainium" --bundle excipio_bundle
Error: Unknown allergen: 'unobtainium'; supply a curated panel
$ echo $?
2
```

Nothing is written to stdout in either case. Pass a ten-digit NDC with its original
hyphens (`71297-010-01`) or as NDC-11 (`71297001001`). The
[screening tutorial](tutorials/01_screen_patient_meds.md) walks through each case.

## Status and identity

`SAFE`: no matched listed inactive ingredients and no known blocking data issue.
`FLAGGED`: at least one exact or configured group hit, possibly with other issues.
`UNKNOWN`: no hit but missing/ambiguous/incomplete data prevents a no-match result.
An empty allergen profile or unknown allergen raises an error. Each result records
the ontology version. The bundle manifest records source labels and build metadata.
These are auditable screening results, not diagnoses or substitution approvals.

## Public objects

::: excipio.engine.ExcipioEngine

::: excipio.compiler.compile_bundle

::: excipio.compiler.parse_spl

::: excipio.models

::: excipio.ontology.AllergenOntology

::: excipio.substitution.find_alternatives

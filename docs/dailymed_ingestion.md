# DailyMed ingestion

Download SPL XML or ZIP archives separately from query execution. See the
[NLM web services](https://dailymed.nlm.nih.gov/dailymed/app-support-web-services.cfm)
and [FDA SPL implementation and validation rules](https://www.fda.gov/media/84201/download).
The service `/dailymed/services/v2/spls/{SETID}.xml` returns a current label.
For a pinned label version use DailyMed's `getFile.cfm?type=zip&setid=…&version=…`.
Record the exact version and SHA-256; current-label URLs can change.

```bash
excipio compile /path/to/xml-or-zip excipio_bundle --release-date 2026-12-25
excipio inspect --bundle excipio_bundle --verify
```

The date is user-supplied provenance, not a download or independent validation.
The compiler parses HL7 `urn:hl7-org:v3`, scoped manufactured products,
ACTIB/ACTIM/ACTIR versus IACT, ingredient UNII OIDs, quantities, package NDCs,
names, form, route, setId, effectiveTime, version, and marketing status. Product
NDCs and source-ingredient NDCs are not mistaken for package NDCs. Null/invalid
UNIIs and undisclosed inactive lists create visible issues.

`lxml.iterparse` clears completed elements while retaining one product subtree.
Inputs are spooled to disk for hashing. SQLite stages deduplication and version
selection; Arrow writes Parquet in bounded row batches. RAM is bounded by an
individual product plus a write batch, not by total archive size. No ZIP member
is extracted by path. DTDs/entities are rejected, XML external resources are
unavailable, and individual ZIP XML members over 256 MiB are rejected. Malformed
XML fails the build; the previous output remains intact.

The greatest `(versionNumber, effectiveTime)` per setId is retained. Duplicate
identical product rows collapse; conflicting equal-version rows fail. This is a
label snapshot compiler, not a historical label database. Input archives should
represent an intentional source snapshot. Package NDCs use original hyphenated
10-digit or 11-digit layouts; unhyphenated 10-digit values cannot be guessed.

A bundle contains `products.parquet`, `ingredients.parquet`, `ndc_links.parquet`,
a read-only DuckDB catalog, and `manifest.json`. Parquet schemas and build metadata
are validated on load; `verify_integrity=True` also checks artifact SHA-256s.
Product metadata is a typed JSON payload; ingredient/link rows provide normalized
relationships. Query paths are supplied at runtime so bundles remain relocatable.

`--force` replaces only recognized bundles without additional files. Source and
output directories must not contain one another. Builds use a staging directory
and restore the prior bundle if replacement fails; stop concurrent readers before
replacing bundles, particularly on Windows. Checksums detect accidental changes;
they are not signatures or proof of source authenticity.

# `excipio` — Detailed Software Requirements & Architecture Specification

**Package Name:** `excipio`  
**Repository:** `cnusrini/excipio`  
**Version Target:** `v0.1.0` (Initial Public Release)  
**Primary Domain:** Dermatopharmacology / Medication Safety / Cheminformatics  
**Runtime Stack:** Python 3.10–3.12, `lxml`, Apache Arrow (`pyarrow`), DuckDB, Pydantic v2, Typer, Rich  
**License:** Apache License 2.0 (`SPDX-License-Identifier: Apache-2.0`)  
**Repository Visibility:** **Public**

> Specification status: The initial implementation and its tested contracts are recorded in Section 5. This document also preserves the supplied requirements. The supplied detailed functional requirements end at FR-08. Detailed substitution behavior, CLI/API contracts, and archival/reproducibility checklists remain to be specified. Performance figures below are acceptance targets, not measured results. Clinical mappings and public fixture provenance require verification before implementation or release.

---

## 1. Purpose & Architectural Scope

### 1.1 Problem Statement
Commercial topical and systemic medications contain both **active pharmaceutical ingredients** and **inactive excipients** (preservatives, emulsifiers, vehicles, fragrances, and stabilizers). In clinical dermatology and pharmacy practice, patients with **Allergic Contact Dermatitis (ACD)** frequently experience paradoxical worsening of skin lesions when prescribed topical medications containing inactive excipients to which they are sensitized (such as propylene glycol, parabens, lanolin, formaldehyde releasers, or cocamidopropyl betaine).

Existing clinical and open-source tools fail to prevent excipient-induced reactions due to three structural gaps:
1. **Active-Only EHR Allergy Screening:** Standard electronic health record (EHR) drug-allergy modules check only active drug molecules (`RxNorm` ingredients) and ignore inactive product excipients.
2. **Unstructured XML Label Bottlenecks:** While the U.S. Food and Drug Administration (FDA) publishes complete active and inactive ingredient lists for all marketed drugs via **DailyMed Structured Product Labeling (SPL)**, these labels are distributed across hundreds of thousands of deeply nested HL7 SPL XML files that cannot be queried interactively by excipient or allergy profile.
3. **Lack of Cross-Reactor & Allergen-Free Substitution Resolution:** Even when an excipient is identified, clinicians lack an automated tool to resolve synonymous chemical names to canonical **FDA UNII (Unique Ingredient Identifier)** codes, flag chemical cross-reactors, and surface allergen-free generic equivalents (`NDC` / `RxCUI`).

`excipio` solves all three gaps with a high-speed streaming FDA DailyMed SPL XML parser, a Zstandard-compressed **Apache Arrow / DuckDB** ingredient graph, and a deterministic **patch-test allergen & cross-reactor screening engine**.

### 1.2 Architectural Boundaries
* **In Scope:** Streaming parsing of FDA DailyMed SPL XML archives, canonicalization of active/inactive ingredients to FDA UNII codes, mapping UNIIs to standardized contact-allergen panels (e.g., North American Contact Dermatitis Group [NACDG] core series and cross-reactors), per-product excipient screening, allergen-free generic/vehicle substitution queries, and reproducible local benchmarks.
* **Out of Scope:** Live external network calls during query execution, Protected Health Information (PHI) storage, and definitive clinical diagnosis. `excipio` is a deterministic offline ingredient-auditing and decision-support library.

---

## 2. Repository Directory Structure

```text
excipio/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.md
│   │   ├── feature_request.md
│   │   ├── good_first_issue.md
│   │   └── allergen_panel_update.md
│   └── workflows/
│       ├── ci.yml                    # Linux/macOS/Win matrix pytest + coverage (>=95%) + ruff + mypy
│       └── docs.yml                  # Auto-deploy MkDocs Material site to GitHub Pages
├── benchmarks/
│   ├── bench_spl_throughput.py       # XML parsing throughput (labels/sec) & Parquet query latency
│   └── results_sample.json           # Recorded baseline benchmark metrics
├── data/
│   ├── sample/                       # 100% public FDA DailyMed SPL XML fixtures for offline CI (<5s)
│   │   ├── sample_triamcinolone_cream.xml
│   │   ├── sample_triamcinolone_ointment.xml
│   │   └── sample_hydrocortisone_lotion.xml
│   └── ontologies/
│       └── nacdg_core_allergens.yaml # Curated UNII mappings & chemical cross-reactor groups
├── docs/
│   ├── index.md                      # Hero overview, pip install & 5-line quickstart
│   ├── dailymed_ingestion.md         # Guide to downloading & compiling public FDA DailyMed SPL sets
│   ├── allergen_ontology.md          # UNII normalization, NACDG panels & cross-reactor rules
│   ├── tutorials/
│   │   ├── 01_screen_patient_meds.md
│   │   └── 02_find_allergen_free_generics.md
│   └── api_reference.md              # Auto-generated mkdocstrings API reference
├── paper/
│   ├── paper.tex                     # Elsevier SoftwareX OSP LaTeX manuscript (3–6 pages)
│   ├── refs.bib                      # BibTeX citations (DailyMed SPL, UNII, NACDG, Arrow, DuckDB)
│   └── figures/
│       └── excipio_architecture.png
├── src/
│   └── excipio/
│       ├── __init__.py               # Public API exports (ExcipioEngine, AllergenProfile) & __version__
│       ├── cli.py                    # Typer CLI (compile, inspect, screen, alternatives, bench)
│       ├── compiler.py               # Streaming lxml SPL XML -> Zstd Parquet bundle compiler
│       ├── engine.py                 # DuckDB/Arrow memory-mapped query & screening engine
│       ├── exceptions.py             # Custom XML parsing, UNII & bundle validation exceptions
│       ├── models.py                 # Pydantic v2 models (DrugProduct, IngredientEntry, ScreeningHit)
│       ├── ontology.py               # UNII resolver, NACDG allergen panel & cross-reactor expander
│       └── substitution.py           # Allergen-free generic & vehicle alternative resolver
├── tests/
│   ├── conftest.py                   # Compiles temporary Arrow bundle from data/sample/ XMLs
│   ├── test_cli.py
│   ├── test_compiler.py
│   ├── test_engine.py
│   ├── test_ontology.py
│   └── test_substitution.py
├── .zenodo.json                      # Archival DOI metadata configuration
├── CHANGELOG.md                      # Version release history
├── CITATION.cff                      # Machine-readable citation metadata
├── CODE_OF_CONDUCT.md                # Contributor Covenant v2.1
├── CONTRIBUTING.md                   # Dev setup, ruff/mypy/pytest instructions & PR guide
├── LICENSE                           # Apache License 2.0
├── mkdocs.yml                        # MkDocs Material + mkdocstrings config
├── pyproject.toml                    # Hatchling build config, dependencies, Ruff & Pytest settings
├── README.md                         # Hero description, badges, quickstart & benchmark summary
└── REQUIREMENTS.md                   # Detailed software requirements specification
```

---

## 3. Detailed Functional Requirements

### 3.1 Streaming FDA DailyMed SPL XML Compiler (`excipio.compiler`)
* **FR-01 (Iterative Zero-DOM XML Parsing):**
  * Stream-parse FDA DailyMed HL7 SPL XML files (`iterparse` with element clearing via `lxml`) from directories or `.zip` archives without loading full XML trees into RAM.
  * Extract document `setId`, `effectiveTime`, proprietary/nonproprietary product names, dosage form, route of administration, marketing status, and all package **NDC-10 / NDC-11** codes.
* **FR-02 (Active vs. Inactive Ingredient & UNII Extraction):**
  * Parse `<ingredient classCode="ACTIB|ACTIM|ACTIR">` (active moieties/ingredients) and `<ingredient classCode="IACT">` (inactive excipients), capturing canonical substance names, **FDA 10-character UNII codes** (`codeSystem="2.16.840.1.113883.4.9"`), and quantitative strength/numerator-denominator units where disclosed.
* **FR-03 (Columnar Bundle Serialization & Provenance):**
  * Write normalized, deduplicated Parquet tables (`products.parquet`, `ndc_links.parquet`, `ingredients.parquet`) using **Zstandard (`zstd`)** compression.
  * Embed `dailymed_release_date`, `schema_version`, `parsed_xml_count`, and `build_timestamp` in Parquet key-value metadata, refusing to overwrite existing bundles unless `--force` is passed.

### 3.2 Patch-Test Allergen Ontology & Cross-Reactor Engine (`excipio.ontology`)
* **FR-04 (Curated Allergen Panel & UNII Synonym Resolution):**
  * Map common clinical patch-test allergens (e.g., *Propylene Glycol*, *Methylparaben/Propylparaben*, *Lanolin Alcohols*, *Quaternium-15*, *DMDM Hydantoin*, *Bronopol*, *Sorbitan Sesquioleate*, *Benzyl Alcohol*, *Fragrance Mix I/II*) to all corresponding **FDA UNII codes** and chemical synonyms.
* **FR-05 (Chemical Cross-Reactor Expansion):**
  * Support configurable cross-reactivity expansion (`include_cross_reactors=True`)—for example, automatically flagging all formaldehyde-releasing preservatives (*quaternium-15, diazolidinyl urea, imidazolidinyl urea, DMDM hydantoin, bronopol*) when a patient tests positive for *formaldehyde* or any single releaser, and flagging ester variants across *parabens*.

### 3.3 Screening & Allergen-Free Substitution Engine (`excipio.engine` & `excipio.substitution`)
* **FR-06 (Instant Bundle Initialization):**
  * Initialize `ExcipioEngine.load("./excipio_bundle")` in **`< 50 ms`** using memory-mapped Arrow tables and an embedded read-only DuckDB connection.
* **FR-07 (Product & Medication-List Allergen Screening):**
  * `screen_ndc(ndc_code, allergens, include_cross_reactors=True)` → inspects a specific commercial product and returns a structured `ScreeningResult` listing `SAFE` vs. `FLAGGED` status, exact matched inactive UNIIs, matched allergen group, and cross-reactor rationale.
  * `screen_medication_list(ndc_list, allergens)` → batch-audits a patient's full topical and systemic medication profile in `< 5 ms`.
* **FR-08 (Allergen-Free Therapeutic Alternative Finder — `excipio.substitution`):**
  * [demo] Interactive Streamlit Excipient & Allergy Screener: Build a lightweight browser demo where clinicians and pharmacists paste a medication list, select patch-test allergens, and view flagged excipients and safe generic alternatives.

---

## 4. Repository Setup Metadata

* **Repository Name:** `excipio`
* **Visibility:** **Public**
* **License:** `Apache License 2.0`
* **GitHub About Description:** `Streaming FDA DailyMed SPL XML parser & Apache Arrow graph linking drug inactive excipients (UNII) to patch-test contact allergens for dermatology and pharmacy safety.`
* **Topics:** `dailymed` `fda-spl` `unii` `dermatology` `contact-dermatitis` `pharmacy` `apache-arrow` `duckdb` `rxnorm` `python`


## 5. Initial implementation contracts and traceability

The package is implemented at version `0.1.0` for local evaluation. This is not a
clinical validation claim or a published release announcement.

| Requirement | Implemented behavior and limits |
| --- | --- |
| FR-01 | Namespace-aware `iterparse`, directory/XML/ZIP ingestion, product subtree clearing, product/package and label metadata extraction. |
| FR-02 | Active/inactive classification, UNII validation, disclosed quantities and explicit data-quality issues. |
| FR-03 | Zstd Parquet, disk-backed deduplication, latest label selection, per-file hashes, schema/build metadata, guarded transactional replacement. |
| FR-04 | Versioned starter YAML with exact identifiers and synonyms; not a complete or endorsed NACDG series. Fragrance Mix I/II component coverage remains incomplete. |
| FR-05 | Configurable, explained conservative paraben and formaldehyde-releaser avoidance groups. These are policy flags, not universal clinical cross-reactivity claims. |
| FR-06 | Relocatable lazy Parquet queries through a read-only DuckDB connection; memory-mapped Arrow footer validation. Compressed Parquet arrays are not zero-copy mapped. Sample timings are recorded; full-DailyMed targets remain unvalidated. |
| FR-07 | Single/batch screening, typed JSON output, order/duplicate preservation, exact/group rationale, ontology version, and additional `UNKNOWN` status for incomplete or ambiguous inputs. |
| FR-08 | Same-active/strength/form/route candidate finder and local Streamlit demo. RxCUI integration, Orange Book AB evidence, and interchangeable vehicle alternatives are not yet supplied. No therapeutic-equivalence approval is inferred. |

### 5.1 Screening and substitution contracts

- `AllergenProfile(allergens=[...], include_cross_reactors=True)` accepts curated
  names, aliases, or UNIIs. Empty and unresolvable profiles fail explicitly.
- `ExcipioEngine.load(path, ontology=None, verify_integrity=False)` validates file
  inventory, Parquet schemas and metadata. Full SHA-256 verification is optional.
  Use the engine as a context manager, with one instance per calling thread.
- Package NDCs accept unambiguous original hyphenation or 11 digits. Bare 10-digit
  values fail instead of guessing their segmentation.
- `SAFE` means no detected listed match and no blocking data issue; it is not
  clinical clearance. `FLAGGED` means at least one hit (issues can still coexist).
  `UNKNOWN` covers absent products, ambiguous mappings, missing ingredient data,
  and incomplete selected allergen mappings.
- `find_alternatives(engine, ndc_code, allergens, include_cross_reactors=True)`
  requires one uniquely identified source and complete active quantities, form,
  and routes. Candidates match all these constraints and require `SAFE` screening.
  Therapeutic equivalence is explicitly not established.
- CLI contracts and the public Python reference are in `docs/api_reference.md`.
  Commands emit JSON; errors exit 2. Screening statuses are data, not exit codes.

### 5.2 Verification and archival

`tests/` exercises real public label snapshots and explicitly synthetic product
variants offline. `benchmarks/` records sample timing and environment data;
`data/sample/PROVENANCE.json` pins source identifiers, label versions and hashes.
CI is configured for Python 3.10–3.12 on Linux, macOS and Windows with a >=95%
branch-inclusive coverage gate. Local checks do not by themselves establish that
all remote matrix jobs passed; consult the Actions run for the pushed commit.

See `docs/release_checklist.md` for build, validation, documentation hosting,
citation and archival tasks. GitHub Pages documentation is enabled at https://cnusrini.github.io/excipio/ and
Issue #1 tracks the community checklist with linked beginner tasks and the follow-on contributor backlog.
Clinical validation, full-scale benchmarks, external terminology crosswalks, a
formal tagged release, and Zenodo DOI assignment remain separate integration work.

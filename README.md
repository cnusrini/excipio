# excipio

[Documentation](https://cnusrini.github.io/excipio/) ·
[Contributor checklist](https://github.com/cnusrini/excipio/issues/1) ·
[Good first issues](https://github.com/cnusrini/excipio/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22) ·
[CI status](https://github.com/cnusrini/excipio/actions/workflows/ci.yml?query=branch%3Adev)

Offline Python library that turns FDA DailyMed labels into searchable ingredient data and screens medications for listed contact allergens.

**Merry Christmas 2026!** This project began with the ecosystem planning context recorded below.

**Status: v0.1.0 implementation for local evaluation.** Streaming XML/ZIP ingestion,
versioned Parquet bundles, read-only DuckDB queries, explained screening, formulation
candidate queries, a JSON CLI, and a local Streamlit demo are implemented. The
bundled vocabulary is a starter panel, not a complete or endorsed NACDG series.
Fragrance Mix I/II component mappings remain incomplete and yield `UNKNOWN` when
no exact match is found. Candidate alternatives do not establish AB equivalence.

## Quickstart

Python 3.10–3.12 is supported. From a checkout of `dev` or the feature branch:

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
excipio compile data/sample excipio_bundle --release-date 2026-12-25
excipio screen 71297-0010-01 --allergen "propylene glycol" --bundle excipio_bundle
excipio inspect --bundle excipio_bundle --verify
pytest --cov=excipio
```

The real hydrocortisone lotion fixture above returns `FLAGGED` for propylene glycol.
Queries use only the compiled bundle. `--release-date` records the supplied source
snapshot date; it does not download or verify a release. No PyPI release is claimed.

```python
from excipio import AllergenProfile, ExcipioEngine
from excipio.substitution import find_alternatives

profile = AllergenProfile(allergens=["propylene glycol"])
with ExcipioEngine.load("excipio_bundle", verify_integrity=True) as engine:
    result = engine.screen_ndc("71297-0010-01", profile)
    print(result.model_dump_json(indent=2))
    candidates = find_alternatives(engine, "71297-0010-01", profile)
    # This small fixture bundle may contain no comparable alternatives.
```

`SAFE` means no listed ingredient matched the specified starter vocabulary.
`FLAGGED` includes exact matches and configured avoidance-group matches with their
rationale. `UNKNOWN` covers missing products, unresolved ingredients, ambiguous
NDC mappings, and incomplete selected allergen mappings. A bare ten-digit NDC is
ambiguous: supply its original hyphens or an eleven-digit package NDC.

### Browser demo and benchmarks

```bash
python -m pip install -e ".[demo]"
streamlit run demo/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
excipio bench data/sample --release-date 2026-12-25 --iterations 20
```

Use package NDCs and allergen names only in the demo. The demo does not persist
medication lists. See [fixture provenance](data/sample/PROVENANCE.json),
[recorded sample timings](benchmarks/results_sample.json), and the
[API/CLI contracts](docs/api_reference.md). Sample-scale timings do not establish
full-DailyMed performance. Parquet reads are lazy; compressed Parquet data is not
zero-copy Arrow memory.

## Repository structure

The main directories and files are listed below, with a one-line description of
what each does.

```text
excipio/
├── src/excipio/                    # Installable Python package and public API.
│   ├── __init__.py                 # Exports ExcipioEngine, AllergenProfile, and the version.
│   ├── compiler.py                 # Streams SPL XML/ZIP inputs into versioned Parquet bundles.
│   ├── engine.py                   # Queries bundles and screens product NDCs or medication lists.
│   ├── ontology.py                 # Resolves allergen names/UNIIs and expands avoidance groups.
│   ├── substitution.py             # Finds screened candidates with matching strength, form, and route.
│   ├── models.py                   # Defines typed products, profiles, screening hits, and results.
│   ├── ndc.py                      # Normalizes unambiguous package NDCs to eleven digits.
│   ├── cli.py                      # Provides compile, inspect, screen, alternatives, and bench commands.
│   ├── benchmark.py                # Measures local compilation, loading, and screening performance.
│   ├── exceptions.py               # Defines actionable parsing, bundle, allergen, and NDC errors.
│   ├── py.typed                    # Marks the installed package as providing Python type information.
│   └── resources/                  # Ships the versioned starter allergen YAML with the package.
├── data/
│   ├── sample/                     # Contains three public DailyMed XML snapshots and provenance hashes.
│   └── ontologies/                 # Holds a reviewable copy of the packaged starter allergen vocabulary.
├── tests/                          # Tests parsing, screening, alternatives, CLI, provenance, and the demo.
├── demo/
│   └── app.py                      # Runs the local Streamlit ingredient-screening interface.
├── benchmarks/
│   ├── bench_spl_throughput.py      # Runs the reproducible benchmark from the command line.
│   └── results_sample.json         # Records sample timings, dependency versions, and source hashes.
├── docs/                           # Contains ingestion, ontology, API, contributor, and release guides.
│   ├── index.md                    # Introduces the package and its offline quickstart.
│   └── tutorials/                  # Walks through medication screening and candidate alternatives.
├── .github/
│   ├── workflows/ci.yml            # Checks tests, coverage, lint, typing, documentation, and packaging.
│   ├── workflows/docs.yml          # Builds and deploys documentation to GitHub Pages.
│   └── ISSUE_TEMPLATE/             # Guides bug reports, feature requests, and ontology contributions.
├── pyproject.toml                  # Configures packaging, dependencies, CLI entry point, and checks.
├── mkdocs.yml                      # Configures the documentation site and API reference generation.
├── REQUIREMENTS.md                 # Records requirements, implemented contracts, and known limitations.
├── CONTRIBUTING.md                 # Explains contributor setup, verification, and the branch workflow.
├── CODE_OF_CONDUCT.md              # Defines community participation and conduct expectations.
├── SECURITY.md                     # Explains sensitive security reporting and input-handling boundaries.
├── CITATION.cff                    # Supplies machine-readable software citation metadata.
├── .zenodo.json                    # Supplies metadata for a future archived release.
├── CHANGELOG.md                    # Tracks implemented changes and release limitations.
├── AGENTS.md                       # Records the repository's feature-to-dev development workflow.
├── LICENSE                         # Provides the Apache License 2.0 terms for the software.
└── README.md                       # Explains the project, quickstart, architecture, and collaboration.
```

## Why excipio

Medications contain active ingredients and inactive excipients, including preservatives, emulsifiers, vehicles, fragrances, and stabilizers. For a person sensitized to a contact allergen, an excipient in a topical treatment can be relevant to a worsening rash even when the active ingredient is appropriate.

The motivating use case is a clinician checking a cream, ointment, lotion, or systemic medication against a patch-test allergen profile. Active-ingredient allergy checks alone may leave excipient-related questions unanswered. Public DailyMed Structured Product Labeling (SPL) XML provides ingredient information that excipio aims to make easier to inspect across products.

The engine provides:

- Stream SPL XML from directories and ZIP archives, extracting active and inactive ingredients with FDA Unique Ingredient Identifier (UNII) codes and product/package National Drug Codes (NDCs).
- Compile normalized, Zstandard-compressed Parquet tables for local Apache Arrow and DuckDB queries, preserving source and build provenance.
- Match inactive ingredients against curated patch-test allergen mappings, with configurable, explained expansion rules for related substances.
- Identify candidate products without matches to a supplied allergen profile, requiring matching disclosed active strength, dosage form, and route; equivalence is not inferred.
- Support offline Python and CLI workflows, plus a lightweight Streamlit demo for medication-list screening and candidate alternatives.

See [REQUIREMENTS.md](REQUIREMENTS.md) for the proposed architecture, repository structure, and functional requirements.

## Intended screening workflow

A motivating question is: “Does this triamcinolone cream list propylene glycol or parabens?” A follow-up is: “Which comparable products have no listed ingredients matching this allergen profile?”

```mermaid
flowchart LR
    SPL["Public DailyMed SPL XML"] --> COMPILER["Streaming ingredient compiler"]
    COMPILER --> BUNDLE["Parquet / Arrow / DuckDB bundle"]
    PANEL["Curated UNII and patch-test mappings"] --> SCREEN["Explained excipient screening"]
    BUNDLE --> SCREEN
    PROFILE["Allergen profile and medication NDCs"] --> SCREEN
    SCREEN --> HITS["Ingredient matches and rationale"]
    SCREEN --> CANDIDATES["Candidate alternatives for review"]
    CROSSWALK["Verified NDC / RxCUI and equivalence data"] -.-> CANDIDATES
```

The core compiler and screening path is implemented; external equivalence crosswalks remain proposed integrations. RxNorm and Orange Book equivalence data would require separate, verified crosswalks; SPL ingredient extraction alone does not establish therapeutic equivalence. A product with no detected match is not a guarantee of clinical safety or suitability. Missing ingredients, unresolved identifiers, incomplete labels, and the limits of panel mappings must remain visible in screening results.

The project is intended for offline ingredient auditing and decision support, with no PHI storage or live network calls during query execution. Clinical diagnosis and prescribing decisions remain outside its scope.

## Proposed EMR and e-prescribing integration

The following workflow describes an integration goal, rather than a shipped EMR
connector or a validated prescribing workflow:

1. **Allergen profile alongside drug allergies.** The clinic maintains the
   patient's patch-test contact-allergen profile alongside their existing drug
   allergies. The integration supplies excipio with the selected package NDC and
   relevant allergen identifiers; patient names and record identifiers are not
   required by the screening library.
2. **Real-time e-prescribing check.** When a dermatologist selects a topical
   cream, cleanser, or oral medication in the EMR, the proposed integration runs
   excipio locally on the clinic server and highlights detected excipient
   conflicts in red before the prescription is sent to the pharmacy. The design
   target is fully offline screening, with no patient data leaving the clinic
   through this screening path. The proposed **< 1 ms** screening target requires
   deployment-specific benchmarking; the existing sample benchmark does not
   establish end-to-end EMR latency. Missing product or ingredient information
   must remain visibly `UNKNOWN` rather than being presented as cleared.
3. **One-click candidate swap and ecosystem handoff.** If a conflict is flagged,
   the proposed EMR interface displays candidates with no detected matches to
   the supplied allergen profile. A planned `derm-rx` handoff would check that a
   topical corticosteroid candidate retains the same Class I–VII potency;
   a planned `rx_arrow` handoff would check applicable FDA Orange Book AB-rated
   generic-equivalence evidence. These integrations require verified source
   mappings and are not implemented in excipio. Matching potency alone does not
   establish interchangeability, and the final substitution requires clinical
   and pharmacy review.

**Packaging and collaboration context:** Keep excipio as an open-source
Apache-2.0 library consumed by the EMR. The maintainer's stated H-1B planning
scope is limited to unpaid open-source/research collaboration; this records an
intended role, not a determination of work authorization or immigration compliance.

## Broader ecosystem context

The supplied planning material describes two overlapping groups: five core medication-informatics projects and five additional candidate use cases. `fhir-derm-pa` appears in both groups. The catalog below captures their proposed roles without asserting that the other repositories are released, integrated, or available for installation.

### Core medication-informatics projects

| Project / proposed repository name | Proposed role | README tagline |
| --- | --- | --- |
| `rx_arrow` | Local RxNorm, FDA NDC, Orange Book, and WHO ATC terminology graph using Arrow and DuckDB. | Drug terminology graphs on your laptop. No database server required. |
| `derm-rx` | Topical corticosteroid potency classification, vehicle comparisons, and anatomic-site prescribing checks. | Deterministic topical corticosteroid potency classification, vehicle bioequivalence, and dermatology prescribing safety in Python. |
| `rx-embed-align` | Contrastive drug entity resolution with ontology hard-negative mining, vector search, and proposed ONNX CPU inference. | Contrastive ML drug entity resolution and RxNorm ontology matching on CPU, designed for offline use. |
| `sig-seq2seq` | Prescription instruction parsing, UCUM dose validation, and FHIR Dosage export using a proposed ByT5/ONNX pipeline. | Neuro-symbolic prescription parsing and UCUM medication safety validation for structured FHIR workflows. |
| `fhir-derm-pa` | Offline FHIR R4/R5 bundle compilation, terminology validation, and declarative YAML step-therapy evaluation. | HL7 FHIR R4/R5 dermatology bundle compilation, ontology validation, and step-therapy evaluation. |

A companion project, `formulary-audit-pdf-vs-machine-readable`, is described in the planning context as a DuckDB/Arrow reconciliation tool comparing formulary PDFs, machine-readable `drugs.json` feeds, and prior-authorization policies by RxNorm identifier. Its release status is not verified here.

### Additional candidate use cases

| Project | Proposed scope | README tagline |
| --- | --- | --- |
| `excipio` | DailyMed SPL ingredient extraction and UNII-to-contact-allergen mapping. | High-speed FDA DailyMed inactive ingredient and contact-allergen resolution engine powered by Apache Arrow. |
| `biopsy-reconcile` | Biopsy-to-pathology reconciliation using SNOMED CT anatomy hierarchies and overdue follow-up flags. | Closed-loop skin biopsy and dermatopathology reconciliation powered by SNOMED CT anatomic hierarchies and DuckDB. |
| `telederm-qc` | Image quality checks for blur, glare, lighting, and framing, with retake guidance. | Fast, deterministic image quality auditing and retake diagnostics for clinical teledermatology workflows. |
| `ucum-labguard` | LOINC/UCUM laboratory normalization and longitudinal rate-of-change monitoring. | Unit-normalized longitudinal lab trajectory and rate-of-change safety monitoring for systemic therapies. |
| `fhir-derm-pa` | Dermatology FHIR bundle compilation, terminology validation, and step-therapy rules. | HL7 FHIR R4/R5 dermatology bundle compilation, ontology validation, and step-therapy evaluation. |

### Proposed suite composition

The original context proposes a separate index repository named `open-rx-derm-suite` or `med-rx-ecosystem`, maintained by Srinivas Babu Ratnam ([cnusrini](https://github.com/cnusrini)). That hub could connect the projects through this conceptual flow:

```mermaid
flowchart LR
    PUBLIC["Public terminology data"] --> ARROW["rx_arrow"]
    TEXT["Medication text"] --> ALIGN["rx-embed-align"]
    TEXT --> SIG["sig-seq2seq"]
    ARROW --> DERM["derm-rx"]
    ALIGN --> DERM
    DERM --> FHIR["fhir-derm-pa"]
    SIG --> FHIR
    ARROW -.-> EXCIPIO["excipio"]
    SPL["DailyMed SPL"] --> EXCIPIO
    EXCIPIO -.-> FHIR
    ARROW -.-> AUDIT["formulary-audit"]
    CMS["Formulary PDFs and machine-readable feeds"] --> AUDIT
    AUDIT -.-> FHIR
```

Arrows show proposed data relationships. They do not establish existing APIs or validated integrations. In that design, excipio could reuse terminology crosswalks from `rx_arrow` and compare potency and vehicle information from `derm-rx`, subject to explicit integration contracts.

## Proposed build sequence and evaluation

The supplied prioritization places **excipio first**, followed by **biopsy-reconcile**, **ucum-labguard**, and **telederm-qc**. The rationale is to start with public drug-label data and potentially reusable columnar compilation patterns, then pursue synthetic clinical reconciliation fixtures, synthetic longitudinal laboratory panels, and appropriately licensed public image subsets.

For excipio, a proposed dermatologist collaboration would evaluate approximately **200–300 medication lists associated with positive patch tests**, comparing ingredient-level findings with the existing screening workflow. This is a study idea, not a completed or approved pilot. Any clinical evaluation needs a separate protocol, appropriate data governance, clinician review, and defined endpoints. Patient-level data does not belong in this public repository.

Potential evaluation questions include ingredient extraction completeness, identifier resolution quality, agreement with expert-reviewed allergen mappings, and the usefulness of candidate alternatives. Claims about missed EHR alerts, improved outcomes, or clinical performance require evidence from such evaluation.

## Reproducibility and release goals

The planning material proposes the following engineering artifacts for an initial release:

- Small public or synthetic fixtures with documented provenance and permitted redistribution, supporting an offline quickstart and tests.
- Re-runnable benchmarks with recorded hardware, dataset versions, commands, and results for every performance claim.
- Linux, macOS, and Windows CI; Ruff, strict mypy checks, and the coverage target defined in the requirements.
- Clean Python packaging through `pyproject.toml`, with fresh-environment build and installation checks.
- Hosted API documentation and tutorials, plus contribution, conduct, and security guidance.
- Versioned releases, citation metadata, archival metadata, and a persistent archive identifier when available.

The local package, fixtures, benchmark runner, CI configuration, documentation sources, and governance files are included. [Hosted documentation](https://cnusrini.github.io/excipio/) is live through GitHub Pages. Archive DOI assignment and external release publication still require maintainer setup. The `< 50 ms` initialization, `< 5 ms` medication-list screening, and fast offline test targets in the planning material are measured only on the small fixture workload in the benchmark artifact; full-scale validation remains outstanding.

SoftwareX, JOSS, and JMLR MLOSS are mentioned in the supplied context as possible publication venues. Assertions of “100% novelty,” absence of competing tools, journal-specific mandatory artifacts, publication fees, and submission timing have not been independently verified and are not established project facts. A literature review and current venue guidance are needed before making publication claims. Public data availability also does not by itself establish redistribution rights for every terminology, ontology, or image dataset.

## Repository metadata

**Suggested GitHub About description:**

> Offline DailyMed SPL ingredient parsing and UNII-to-contact-allergen mapping for dermatology and pharmacy ingredient auditing.

**Suggested topics:** `dailymed` `fda-spl` `unii` `dermatology` `contact-dermatitis` `pharmacy` `apache-arrow` `duckdb` `rxnorm` `python`

The original ecosystem context also suggests topics covering `snomed-ct`, `pathology`, `teledermatology`, `computer-vision`, `loinc`, `ucum`, `pharmacovigilance`, `hl7-fhir`, `prior-authorization`, `clinical-nlp`, and `open-science` for the corresponding projects. Repository metadata and separate ecosystem repositories are not configured by this README.

## Contributing tasks

Join our [Discord community](https://discord.gg/DfKbAwmNG) to collaborate,
ask open questions, and discuss ideas with other contributors.

See the [community contributor checklist](docs/community_checklist.md) for three
bounded starter tasks and the larger ontology, integration, benchmark, and release
work. The [GitHub checklist issue](https://github.com/cnusrini/excipio/issues/1) tracks ownership and links to `good first issue`
tasks. Install dependencies once; fixture tests and queries then run offline. Cold
dependency installation requires network access or a prepared local package cache.

## Development workflow

Start feature branches from `dev`, develop and review the work there, then integrate completed changes into `dev` for the maintainer to test. The maintainer promotes tested work from `dev` to `main`. See [AGENTS.md](AGENTS.md).

## License

[Apache License 2.0](LICENSE). Separate data and documentation licensing should be recorded explicitly when those assets are added.

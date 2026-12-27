# Allergen vocabulary and avoidance groups

The packaged `excipio.resources/nacdg_core_allergens.yaml` is the runtime source.
`data/ontologies/nacdg_core_allergens.yaml` is an identical, reviewable copy, checked
by tests. It is a starter vocabulary inspired by the requested use cases, not a
complete or endorsed NACDG series. Every entry records its source and panel version.

Names and synonyms normalize case and punctuation. FDA UNIIs remain exact
10-character identifiers. Disclosed UNII identity takes precedence over names;
name lookup is used only when the source lacks a valid UNII. Missing identifiers
still produce data-quality issues even if a name match is found.

Two configurable groups implement the requested conservative expansion:

- Paraben esters: methyl-, ethyl-, propyl-, and butylparaben.
- Formaldehyde and listed releasers: quaternium-15, DMDM hydantoin, bronopol,
  diazolidinyl urea, and imidazolidinyl urea (imidurea).

These group flags express an avoidance policy, not a universal biological
cross-reactivity assertion. Disable them with `include_cross_reactors=False` or
`--no-cross-reactors`. Each hit distinguishes an exact match from group expansion.

Fragrance Mix I/II are selectable but lack complete component mappings. Selecting
one makes a no-hit result `UNKNOWN`; it cannot establish fragrance absence. The
vocabulary is not exhaustive for all chemical variants or mixtures. Add a reviewed
custom YAML with the same schema through `--ontology` or `ExcipioEngine.load`.
Reject unknown allergen names rather than silently ignoring spelling errors.

UNII identity references are in the YAML and the
[FDA UNII search service](https://precision.fda.gov/uniisearch).
The [FDA inactive-ingredient FAQ](https://www.fda.gov/drugs/drug-approvals-and-databases/inactive-ingredients-approved-drug-products-search-frequently-asked-questions)
describes why ingredient role depends on formulation. A preserved active ingredient
is not screened as an inactive excipient.

Review grouping policies separately from identifiers. A primary characterization
of imidazolidinyl/diazolidinyl urea is
[Lehmann et al., Contact Dermatitis, 2006](https://pubmed.ncbi.nlm.nih.gov/16426294/).
The [BSCA leaflet](https://cutaneousallergy.org/pils/diazolidinyl-urea-or-imidazolidinyl-urea/)
emphasizes checking current product labels. No automated match replaces review of
the current label and a clinician's interpretation of patch testing.

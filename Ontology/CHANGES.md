# AFL-MSF changes

## 1.0.0 (2026-12-17)

DOI [10.5281/zenodo.25341125](https://doi.org/10.5281/zenodo.25341125). First stable version. Model, shapes, examples and test results are those of 0.5.0.

- **Namespace:** `https://agrifooddata.github.io/AgriFoodLoop/msf#` (ontology IRI without
  `#`) in the ontology, shapes, examples, test cases, scripts and the v0.4.1 files, which
  are otherwise unchanged. The IRIs are identifiers; they need not resolve.
- **Citation:** `CITATION.cff` in the repository root.
- **English:** every term has an English label and, where it has one, an English definition
  and comment; German texts remain as translations (`@de`). Shape messages, file comments and
  the labels in the examples and test cases are in English.
- **Version:** `owl:versionInfo` 1.0.0; version labels in shapes, examples, scripts and
  results updated.

## 0.5.0 — changes since 0.4.1

The v0.4.1 files are kept in `ttl/v0.4.1/`.

### Ontology (`agrifoodloop-msf.ttl`)

- **Authors:** the five authors of the GIL 2027 paper are listed as `dcterms:creator` with
  their ORCID iDs (each with an `rdfs:label`), alongside Bonn Systems GmbH; the former
  `dcterms:contributor` entry is dropped. Annotations only, no logical change.
- **Release defect fixed:** 12 annotation properties (Dublin Core, VANN, SKOS) and
  `skos:Concept` are declared. ROBOT 1.9.10 now finds the ontology in the OWL 2 DL profile
  instead of reporting 98 profile violations.
- **Stocks:** `msf:openingStock` and `msf:closingStock` (subproperties of
  `msf:storesPortion`). They yield the stock change per substance and, through
  `msf:derivedFrom`, the origin of the remaining stock.
- **Composition:** `msf:containedInSubstance` (overlapping analytes, e.g. nitrogen within dry
  matter), `msf:compositionComplete` (complete, non-overlapping decomposition), and
  `msf:FractionBasis` with `msf:FreshMassBasis`, `msf:DryMassBasis` and `msf:fractionBasis`.
- **Tolerance:** `msf:substanceToleranceKg` per process node (previously hard-coded in the
  shape).
- **Core substances:** `msf:water`, `msf:dryMatter` and `msf:nitrogen` (previously defined only
  in the examples).
- **FLW:** tenth destination `msf:RefuseDiscardsLitter`; `msf:EnergyRecovery` is commented as
  controlled combustion.
- **Modelling assumptions stated as comments:** a production step is a completed occurrence
  without stock change; identity rule for `msf:Batch` and `msf:BulkPortion`; topology classes
  refer to the system that has the flow as a direct part.

### Shapes (`agrifoodloop-msf-shapes.ttl`, 24 instead of 12 node shapes)

- Severity is declared on the node shapes throughout. In v0.4.1 it sat inside the SPARQL
  constraints, where SHACL ignores it, so info-level checks were reported as violations
  (test N11).
- Balances are evaluated only after a data-sufficiency check: a missing mass or content
  yields `sh:Warning` (insufficient data) instead of a zero in the sum.
- The substance balance (S) includes the stock term Δ_s from opening and closing stock;
  tolerances are read from the graph.
- New checks: coefficients against documented outputs (T), coverage of missing coefficients,
  coupling of flow, step, storage and portion (including mass and contents), a witnessing
  node for every derivation, acyclicity, stock consistency, overlapping analytes, the basis of
  mass fractions, topology relative to the system, and a visible exclusion of reactive steps
  (`sh:Info`).
- Role checks refer to the system or step in which the role is realised.

### Examples

- **Apple juice:** marked as a hypothetical, didactic scenario; plausible contents (juice 12 %,
  pomace 24 % dry matter); coefficients with eight decimals; coefficients at S2; explicit
  dry-matter content 0 in the vapour; declared tolerances; basis of mass fractions.
- **Photobioreactor:** explicit zero contents, complete compositions, coefficients at
  preparation and harvest. The values are not stoichiometrically reconciled (CO2 supply, O2
  release, water); there is no element balance.

### Test cases (new)

Six small test cases in `ttl/fixtures/`: two lots, split and merge, storage with opening and
closing stock, nitrogen within dry matter, the pomace in two systems (pectin product with 9 kg
dry matter, 15 % of the pomace dry matter), and tolerance boundaries.

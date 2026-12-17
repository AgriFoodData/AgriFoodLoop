# AFL-MSF ontology

AFL-MSF is the material and substance flow ontology of the AgriFoodLoop project
(namespace `https://agrifooddata.github.io/AgriFoodLoop/msf#`, prefix `msf:`). It represents flow-level
balances and batch genealogy over the same material portions and checks mass and substance
conservation with SHACL. This folder holds version 1.0.0 with examples, test cases, the
validation harness and the results of its reference run. Labels, definitions and comments are
in English, with German translations (`@de`).

## Contents

| Path | Content |
|---|---|
| `ttl/agrifoodloop-msf.ttl` | ontology (OWL 2 DL, aligned with BFO 2020) |
| `ttl/agrifoodloop-msf-shapes.ttl` | 24 SHACL node shapes: balances, data sufficiency, coupling, roles |
| `ttl/agrifoodloop-msf-example.ttl` | hypothetical apple juice line |
| `ttl/agrifoodloop-msf-example-algae.ttl` | microalgae photobioreactor |
| `ttl/fixtures/` | six small test cases: two lots, split and merge, storage with stock, nitrogen within dry matter, the pomace in two systems, tolerance boundaries |
| `ttl/v0.4.1/` | previous version 0.4.1 for the profile and shape comparison, changed only in its namespace |
| `run_all.sh` | runs everything below; ROBOT profile check and metrics → `results_robot.txt` |
| `shacl_tests.py` | 42 tests with expected results fixed in advance → `results_shacl.txt`, `results_shacl.tsv` |
| `attribution.py` | batch-resolved attribution to source lots → `results_attribution.txt` |
| `cq.py` | eleven competency questions against fixed answers → `results_cq.txt` |
| `reasoning.py` | HermiT consistency, classification time, mutation test of the 33 disjoint class pairs → `results_reasoning.txt` |
| `imports_check.sh` | consistency with BFO 2020, RO, PROV-O and SOSA instead of the MIREOT stubs → `results_imports.txt` |
| `metrics.py` | inventory of ontology, shapes and test cases → `results_metrics.txt` |
| `results_*` | output of the reference run |
| `CHANGES.md` | changes in versions 1.0.0 and 0.5.0 |

## Reproducing the results

Run from this folder with Python 3.13 and Java 17 or later; `imports_check.sh` needs network access:

    pip install -r requirements.txt          # rdflib 7.6.0, pySHACL 0.31.0, owlready2 0.51 (bundles HermiT)
    curl -L -o robot.jar https://github.com/ontodev/robot/releases/download/v1.9.10/robot.jar
    ROBOT="java -jar robot.jar" JAVA=java ./run_all.sh

The reference run used Python 3.13.12 and Java 21.0.13 on an Apple M5 Pro (macOS, arm64).
Timings in `results_reasoning.txt` depend on the machine and its load.

## Notes on validation

- Ontology and data are validated as one graph. pySHACL's `ont_graph` option copies only
  class and property axioms, not facts about individuals of the ontology such as
  `msf:nitrogen msf:containedInSubstance msf:dryMatter`; with `ont_graph` alone,
  `SubstanceSumShape` reports false violations.
- SHACL 1.0 sets `sh:conforms` to true only if there is no result at all. The test matrix
  therefore reports the severity, the flag in strict mode and with `allow_warnings=True`, and
  the domain outcome (satisfied, violated, not evaluable) separately.
- No reported number depends on live sensor data; the OGC Connected Systems API references in
  the photobioreactor example are not resolved.

## License

CC BY 4.0, as declared in the ontology (`dcterms:license`).

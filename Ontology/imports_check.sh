#!/bin/bash
# Consistency of AFL-MSF v0.5.0 under full upper-level imports instead of the MIREOT stubs.
# Run from Ontology/:  ROBOT="java -jar robot.jar" ./imports_check.sh   -> results_imports.txt
# Imported in full: BFO 2020 core, RO core (release 2026-09-04), PROV-O (2013-04-30), SOSA.
# Not checked: FoodOn, OBI and QUDT (too large for this harness).
set -u
ROBOT=${ROBOT:-"java -jar robot.jar"}
D=imports; mkdir -p "$D"
fetch() { [ -s "$D/$2" ] || curl -sSL -H 'Accept: text/turtle, application/rdf+xml;q=0.9' -o "$D/$2" "$1"; }
fetch http://purl.obolibrary.org/obo/bfo/2020/bfo-core.owl bfo-core.owl
fetch http://purl.obolibrary.org/obo/ro/releases/2026-09-04/core.owl ro-core.owl
fetch http://www.w3.org/ns/prov-o-20130430 prov-o.ttl
fetch https://www.w3.org/ns/sosa/ sosa.ttl
IMP=(--input "$D/bfo-core.owl" --input "$D/ro-core.owl" --input "$D/prov-o.ttl" --input "$D/sosa.ttl")
printf '@prefix msf: <https://agrifooddata.github.io/AgriFoodLoop/msf#> .\n<urn:x#p> a msf:PortionOfMatter , msf:MaterialFlow .\n' > "$D/clash.ttl"
{
  echo "Full-import configuration (sha256 of the downloaded files):"
  for f in bfo-core.owl ro-core.owl prov-o.ttl sosa.ttl; do echo "   $(shasum -a 256 "$D/$f" | cut -c1-16)  $f"; done
  check() {  # label, expected outcome, inputs...
    local label=$1; shift
    if $ROBOT merge "$@" reason --reasoner HermiT --output "$D/out.owl" > "$D/log.txt" 2>&1; then r="consistent, no unsatisfiable classes"
    else r="REJECTED: $(grep -m1 -o -E 'inconsistent|unsatisfiable' "$D/log.txt")"; fi
    echo "   $label: $r"
  }
  check "TBox + full imports" --input ttl/agrifoodloop-msf.ttl "${IMP[@]}"
  check "TBox + full imports + apple juice" --input ttl/agrifoodloop-msf.ttl "${IMP[@]}" --input ttl/agrifoodloop-msf-example.ttl
  check "TBox + full imports + microalgae PBR" --input ttl/agrifoodloop-msf.ttl "${IMP[@]}" --input ttl/agrifoodloop-msf-example-algae.ttl
  echo "Cross-category error (an individual typed PortionOfMatter and MaterialFlow):"
  check "with MIREOT stubs only" --input ttl/agrifoodloop-msf.ttl --input "$D/clash.ttl"
  check "with full imports" --input ttl/agrifoodloop-msf.ttl "${IMP[@]}" --input "$D/clash.ttl"
} | tee results_imports.txt

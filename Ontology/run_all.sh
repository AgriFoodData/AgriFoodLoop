#!/bin/bash
# Regenerates every results_* file. Run from Ontology/:
#   pip install -r requirements.txt
#   ROBOT="java -jar robot.jar" JAVA=java ./run_all.sh
# Needs Java 17 or later (ROBOT 1.9.10) and network access for imports_check.sh.
set -eu
ROBOT=${ROBOT:-"java -jar robot.jar"}
PY=${PY:-python3}
{
  echo "ROBOT $($ROBOT --version 2>/dev/null | tail -1)"
  for v in ttl/v0.4.1/agrifoodloop-msf.ttl ttl/agrifoodloop-msf.ttl; do
    if $ROBOT validate-profile --input "$v" --profile DL --output profile.txt > /dev/null 2>&1; then
      echo "OWL 2 DL profile, $v: in profile"
    else
      echo "OWL 2 DL profile, $v: $(grep -c '^Use of' profile.txt) violations"
      grep -o -E '^Use of undeclared [a-z ]+' profile.txt | sort | uniq -c | sed 's/^/   /'
    fi
  done
  rm -f profile.txt
  $ROBOT measure --input ttl/agrifoodloop-msf.ttl --metrics extended --format tsv --output measure.tsv > /dev/null 2>&1
  echo "ROBOT measure, v1.0.0:"
  grep -E '^(class_count|obj_property_count|dataproperty_count|annotation_property_count|individual_count|logical_axiom_count|tbox_axiom_count|rbox_axiom_count|abox_axiom_count|signature_entity_count)\b' measure.tsv | cut -f1,2 | sed 's/^/   /'
  rm -f measure.tsv
} | tee results_robot.txt
$PY metrics.py > /dev/null
$PY shacl_tests.py > /dev/null
$PY attribution.py > /dev/null
$PY cq.py > /dev/null
$PY reasoning.py > /dev/null
./imports_check.sh > /dev/null
grep -h -E 'tests match|competency questions return|TOTAL:' results_shacl.txt results_cq.txt results_reasoning.txt

"""Inventory of the v1.0.0 TBox, shapes and examples (complements ROBOT measure).

Run from Ontology/:  python metrics.py   -> results_metrics.txt (ROBOT output is appended by run_all.sh)
"""
from rdflib import Graph, RDF, RDFS, OWL, URIRef, Namespace
from rdflib.collection import Collection
MSF = Namespace("https://agrifooddata.github.io/AgriFoodLoop/msf#")
SH  = Namespace("http://www.w3.org/ns/shacl#")
out = []
g = Graph().parse("ttl/agrifoodloop-msf.ttl")
out.append(f"TBox triples: {len(g)}")
ours = lambda xs: sorted(x for x in xs if str(x).startswith(str(MSF)))
cls, objp, datp = (set(g.subjects(RDF.type, t)) for t in (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty))
out.append(f"declared classes: {len(cls)} ({len(ours(cls))} AFL-MSF, {len(cls) - len(ours(cls))} external stubs)")
out.append(f"object properties: {len(objp)} ({len(ours(objp))} AFL-MSF); datatype properties: {len(datp)} ({len(ours(datp))} AFL-MSF)")
alldisj = list(g.subjects(RDF.type, OWL.AllDisjointClasses))
pairs = sum(len(m) * (len(m) - 1) // 2 for m in (list(Collection(g, g.value(s, OWL.members))) for s in alldisj))
out.append(f"AllDisjointClasses axioms: {len(alldisj)}, inducing {pairs} disjoint pairs")
out.append(f"functional: {[str(x).split('#')[-1] for x in g.subjects(RDF.type, OWL.FunctionalProperty)]}")
out.append(f"irreflexive: {[str(x).split('#')[-1] for x in g.subjects(RDF.type, OWL.IrreflexiveProperty)]}")
out.append(f"FLW destinations: {len(set(g.subjects(RDF.type, MSF.FLWDestination)))}; "
           f"core substances: {sorted(str(x).split('#')[-1] for x in g.subjects(RDF.type, MSF.Substance))}")

s = Graph().parse("ttl/agrifoodloop-msf-shapes.ttl")
shapes = sorted(set(s.subjects(RDF.type, SH.NodeShape)))
sev = {}
for sh in shapes:
    v = s.value(sh, SH.severity)
    for p in s.objects(sh, SH.property):
        v = s.value(p, SH.severity) or v
    sev.setdefault(str(v or SH.Violation).split('#')[-1], []).append(str(sh).split('#')[-1])
sparql = [sh for sh in shapes if list(s.objects(sh, SH.sparql))]
out.append(f"\nSHACL node shapes: {len(shapes)} ({len(sparql)} SPARQL-based, {len(shapes) - len(sparql)} SHACL Core); "
           f"sh:sparql constraints: {len(list(s.triples((None, SH.sparql, None))))}; "
           f"property shapes: {len(list(s.triples((None, SH.property, None))))}; triples: {len(s)}")
for k in sorted(sev): out.append(f"   {k:9s} {len(sev[k]):2d}  {', '.join(sev[k])}")

for f in ["agrifoodloop-msf-example.ttl", "agrifoodloop-msf-example-algae.ttl"]:
    a = Graph().parse("ttl/" + f)
    out.append(f"\n{f}: {len(a)} triples")
for f in ["two-lots", "split-merge", "storage", "nitrogen", "two-systems", "boundary"]:
    a = Graph().parse(f"ttl/fixtures/fixture-{f}.ttl")
    out.append(f"fixture-{f}.ttl: {len(a)} triples")
open("results_metrics.txt", "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out))

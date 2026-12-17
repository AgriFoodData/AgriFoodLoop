"""Competency questions B1-B4, R1-R5, K1-K2 against the published v0.5.0 examples.

Run from Ontology/:  python cq.py   -> results_cq.txt

The expected answers in EXPECTED were derived by hand from the example data before the
queries were run; the script compares each answer with them. K1 uses attribution.py,
since aggregation inside recursion lies outside SPARQL 1.1.
"""
from decimal import Decimal
from rdflib import Graph, Namespace
from attribution import attribute, content

MSF = Namespace("https://agrifooddata.github.io/AgriFoodLoop/msf#")
def G(*f):
    g = Graph()
    for x in ("ttl/agrifoodloop-msf.ttl",) + f: g.parse(x)
    return g
apple = G("ttl/agrifoodloop-msf-example.ttl")
algae = G("ttl/agrifoodloop-msf-example-algae.ttl")
P = ("PREFIX msf: <https://agrifooddata.github.io/AgriFoodLoop/msf#>\nPREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"
     "PREFIX obo: <http://purl.obolibrary.org/obo/>\n")
def s(x): return str(x).split('#')[-1] if x is not None else "-"
def num(x): return format(Decimal(str(x)).normalize(), "f") if x is not None else "-"

EXPECTED = {
    "B1": {("S1_pressing", "0"), ("tank_juice", "0"), ("S2_pasteurisation", "0")},
    "B2": {(n, sub, "0") for n in ("S1_pressing", "tank_juice", "S2_pasteurisation") for sub in ("water", "dryMatter")},
    "B3": {(n, sub, "1") for n in ("S1_pressing", "S2_pasteurisation") for sub in ("water", "dryMatter")},
    "B4": set(),
    "R1": {"JUC-2026-0007", "APP-2026-0007"},
    "R2": {"p_juiceRaw", "p_pomace", "p_juicePasteurised", "p_vapour"},
    "R3": {"JUC-2026-0007"},
    "R4": {("F2_pomace", "AnimalFeed"), ("F4_vapour", "-")},
    "R5": {("p_juicePasteurised", "MainProductRole"), ("p_pomace", "ByProductRole"), ("p_vapour", "ResidualRole")},
    "K1": {("APP-2026-0007", "90")},
    "K2": {"pbr"},
}

Q = {
"B1": ("Mass residual per process node (incl. stock change)", apple, """
SELECT ?node ((?in - ?out - COALESCE(?d, 0)) AS ?r) WHERE {
  ?node a/rdfs:subClassOf* msf:ProcessNode .
  { SELECT ?node (SUM(?mi) AS ?in)  WHERE { ?fi msf:entersInto ?node ; msf:massKg ?mi } GROUP BY ?node }
  { SELECT ?node (SUM(?mo) AS ?out) WHERE { ?fo msf:originatesFrom ?node ; msf:massKg ?mo } GROUP BY ?node }
  OPTIONAL { ?node msf:stockChangeKg ?d } }""", lambda r: (s(r[0]), num(r[1]))),
"B2": ("Substance residual per (node, substance)", apple, """
SELECT ?node ?sub ((SUM(?i) - SUM(?o)) AS ?r) WHERE {
  ?node a/rdfs:subClassOf* msf:ProcessNode .
  { ?f msf:entersInto ?node . BIND(1 AS ?d) } UNION { ?f msf:originatesFrom ?node . BIND(0 AS ?d) }
  ?f msf:hasSubstanceContent ?c . ?c msf:ofSubstance ?sub ; msf:massKg ?m .
  BIND(IF(?d = 1, ?m, 0) AS ?i) BIND(IF(?d = 0, ?m, 0) AS ?o)
} GROUP BY ?node ?sub""", lambda r: (s(r[0]), s(r[1]), num(r[2]))),
"B3": ("Transfer-coefficient sum per (step, substance)", apple, """
SELECT ?step ?sub (SUM(?v) AS ?sum) WHERE {
  ?step msf:hasTransferCoefficient ?tc . ?tc msf:ofSubstance ?sub ; msf:coefficientValue ?v } GROUP BY ?step ?sub""",
  lambda r: (s(r[0]), s(r[1]), num(r[2]))),
"B4": ("Nodes beyond their declared mass tolerance", apple, """
SELECT ?node WHERE {
  ?node a/rdfs:subClassOf* msf:ProcessNode .
  { SELECT ?node (SUM(?mi) AS ?in)  WHERE { ?fi msf:entersInto ?node ; msf:massKg ?mi } GROUP BY ?node }
  { SELECT ?node (SUM(?mo) AS ?out) WHERE { ?fo msf:originatesFrom ?node ; msf:massKg ?mo } GROUP BY ?node }
  OPTIONAL { ?node msf:stockChangeKg ?d } OPTIONAL { ?node msf:balanceToleranceKg ?t }
  FILTER( ABS(?in - ?out - COALESCE(?d, 0)) > COALESCE(?t, 0.001) ) }""", lambda r: s(r[0])),
"R1": ("Ancestors of finished batch JUP-2026-0007", apple, """
SELECT ?lot WHERE { ?b msf:lotIdentifier "JUP-2026-0007" ; msf:derivedFrom+ ?a . ?a msf:lotIdentifier ?lot }""",
  lambda r: str(r[0])),
"R2": ("Descendants of delivery lot APP-2026-0007 (recall)", apple, """
SELECT DISTINCT ?d WHERE { ?a msf:lotIdentifier "APP-2026-0007" . ?d msf:derivedFrom+ ?a }""", lambda r: s(r[0])),
"R3": ("Intermediates (main product of one step, feedstock of the next)", apple, """
SELECT DISTINCT ?lot WHERE { ?p msf:bearsRole ?r1 , ?r2 ; msf:lotIdentifier ?lot .
  ?r1 a msf:MainProductRole . ?r2 a msf:PrimaryFeedstockRole }""", lambda r: str(r[0])),
"R4": ("Residual flows and their FLW destination", apple, """
SELECT ?f ?dest WHERE { ?f a/rdfs:subClassOf* msf:ResidualFlow . OPTIONAL { ?f msf:hasDestination ?dest } }""",
  lambda r: (s(r[0]), s(r[1]))),
"R5": ("Boundary classification of portions (roles realised in the system)", apple, """
SELECT ?p ?cls WHERE { ?p msf:bearsRole ?r . ?r msf:roleRealizedIn ?sys ; a ?cls .
  ?sys a msf:ProductionSystem . FILTER(STRSTARTS(STR(?cls), STR(msf:))) }""", lambda r: (s(r[0]), s(r[1]))),
"K2": ("Steps whose substance balance is not verifiable", algae, """
SELECT ?step WHERE { ?step a/rdfs:subClassOf* msf:ReactiveStep }""", lambda r: s(r[0])),
}

if __name__ == "__main__":
    out, ok = [], 0
    for cid in ["B1", "B2", "B3", "B4", "R1", "R2", "R3", "R4", "R5", "K1", "K2"]:
        if cid == "K1":
            title = "Batch-resolved dry-matter load of JUP-2026-0007"
            tgt = next(p for p, _, o in apple.triples((None, MSF.lotIdentifier, None)) if str(o) == "JUP-2026-0007")
            roots, unresolved, _, _ = attribute(apple, tgt, MSF.dryMatter)
            got = {(str(apple.value(r, MSF.lotIdentifier)), num(sh * content(apple, r, MSF.dryMatter)))
                   for r, sh in roots.items()} if not unresolved else {("INCOMPLETE", "")}
        else:
            title, g, q, fmt = Q[cid]
            got = {fmt(r) for r in g.query(P + q)}
        match = got == EXPECTED[cid]; ok += match
        out.append(f"{cid}  {title}\n    answer   {sorted(got)}\n    expected {sorted(EXPECTED[cid])}  -> {'OK' if match else 'MISMATCH'}")
    out.append(f"\n{ok}/11 competency questions return the expected answer")
    open("results_cq.txt", "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out))

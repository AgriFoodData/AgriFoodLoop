"""HermiT consistency, classification timing and the disjointness mutation test (v0.5.0).

Run from Ontology/:  JAVA=/path/to/java python reasoning.py   -> results_reasoning.txt
owlready2 bundles HermiT; JAVA selects the Java runtime (default: java on PATH).

Mutation test: for every pair of an owl:AllDisjointClasses axiom, an individual asserted
to belong to both classes must make the ontology inconsistent, and must go undetected
once that axiom is removed (the axiom is effective and not redundant).
"""
import itertools, os, platform, statistics, subprocess, tempfile, time
from rdflib import Graph, Namespace, RDF, OWL, URIRef
from rdflib.collection import Collection
import owlready2

owlready2.JAVA_EXE = os.environ.get("JAVA", "java")
TMP = tempfile.mkdtemp()
ONT = "ttl/agrifoodloop-msf.ttl"
DATA = {"apple juice": ["ttl/agrifoodloop-msf-example.ttl"], "microalgae PBR": ["ttl/agrifoodloop-msf-example-algae.ttl"],
        "two lots": ["ttl/fixtures/fixture-two-lots.ttl"], "split and merge": ["ttl/fixtures/fixture-split-merge.ttl"],
        "storage": ["ttl/fixtures/fixture-storage.ttl"],
        "nitrogen": ["ttl/agrifoodloop-msf-example.ttl", "ttl/fixtures/fixture-nitrogen.ttl"],
        "two systems": ["ttl/agrifoodloop-msf-example.ttl", "ttl/fixtures/fixture-two-systems.ttl"],
        "boundary": ["ttl/fixtures/fixture-boundary.ttl"]}

def reason(g, name="t"):
    path = os.path.join(TMP, f"{name}.owl"); g.serialize(path, format="xml")
    w = owlready2.World(); o = w.get_ontology("file://" + path).load()
    t0 = time.perf_counter()
    try:
        with o: owlready2.sync_reasoner(w, infer_property_values=False, debug=0)
        return True, len(list(w.inconsistent_classes())), time.perf_counter() - t0
    except owlready2.OwlReadyInconsistentOntologyError:
        return False, None, time.perf_counter() - t0

def merged(*files):
    g = Graph().parse(ONT)
    for f in files: g.parse(f)
    return g

def strip(g, axiom):
    h = Graph(); [h.add(t) for t in g]
    cur = h.value(axiom, OWL.members); cells = []
    while cur and cur != RDF.nil: cells.append(cur); cur = h.value(cur, RDF.rest)
    for c in cells: h.remove((c, None, None))
    h.remove((axiom, None, None)); return h

if __name__ == "__main__":
    java = subprocess.run([owlready2.JAVA_EXE, "-version"], capture_output=True, text=True).stderr.splitlines()[0]
    cpu = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip() \
          if platform.system() == "Darwin" else platform.processor()
    out = [f"owlready2 {owlready2.VERSION} (bundled HermiT), {java}, {cpu}, {platform.system()} {platform.machine()}", ""]

    out.append("Consistency and unsatisfiable classes (HermiT); classification time median of 3 runs:")
    for label, files in [("TBox only", [])] + list(DATA.items()):
        runs = [reason(merged(*files), "c") for _ in range(3 if label in ("TBox only", "apple juice", "microalgae PBR") else 1)]
        cons, unsat, _ = runs[0]
        out.append(f"   {label:18s} consistent={cons} unsatisfiable={unsat} time={statistics.median(r[2] for r in runs):.2f} s"
                   + (f" (min/max {min(r[2] for r in runs):.2f}/{max(r[2] for r in runs):.2f})" if len(runs) > 1 else ""))

    base = Graph().parse(ONT)
    axioms = sorted(((s, list(Collection(base, base.value(s, OWL.members)))) for s in base.subjects(RDF.type, OWL.AllDisjointClasses)),
                    key=lambda a: str(a[1][0]))
    out.append(f"\nDisjointness mutation test: {len(axioms)} AllDisjointClasses axioms")
    total = effective = 0
    for i, (s, members) in enumerate(axioms, 1):
        good = 0; pairs = list(itertools.combinations(members, 2))
        for j, (a, b) in enumerate(pairs):
            prov = Graph(); [prov.add(t) for t in base]
            ind = URIRef(f"http://test.org/p{i}_{j}")
            prov.add((ind, RDF.type, a)); prov.add((ind, RDF.type, b)); prov.add((ind, RDF.type, OWL.NamedIndividual))
            detected = not reason(prov, "m")[0]
            undetected_without = reason(strip(prov, s), "m")[0]
            good += detected and undetected_without
        total += len(pairs); effective += good
        names = " / ".join(str(x).split('#')[-1] for x in members)
        out.append(f"   {i:2d} {names[:60]:60s} pairs={len(pairs):2d} effective={good}")
    out.append(f"\nTOTAL: {effective}/{total} pairs caught by their own axiom and undetected once it is removed")
    open("results_reasoning.txt", "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out))

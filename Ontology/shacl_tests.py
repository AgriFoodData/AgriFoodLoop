"""SHACL test matrix for AFL-MSF v1.0.0 (42 tests).

Run from Ontology/:  python shacl_tests.py
Writes results_shacl.txt (readable) and results_shacl.tsv (one row per test).

Every test is a published example or fixture, optionally with one documented edit.
Expected results were fixed before the first run and are compared as sets of shape
names per severity. Severity, the returned sh:conforms flag and the domain status are
reported separately: strict pySHACL (SHACL 1.0: conforms only without any result) and
pySHACL with allow_warnings=True (Warning and Info shapes do not falsify conforms).
"""
import hashlib, platform, sys
from decimal import Decimal
import rdflib, pyshacl
from rdflib import Graph, Namespace, RDF, Literal, XSD
from pyshacl import validate

MSF = Namespace("https://agrifooddata.github.io/AgriFoodLoop/msf#")
SH  = Namespace("http://www.w3.org/ns/shacl#")
OBO = Namespace("http://purl.obolibrary.org/obo/")
EXA = Namespace("https://example.org/agrifoodloop/apfelsaft#")
EXG = Namespace("https://example.org/agrifoodloop/algae#")
EXS = Namespace("https://example.org/agrifoodloop/fixtures/storage#")
EXB = Namespace("https://example.org/agrifoodloop/fixtures/boundary#")

ONT, SHAPES, OLD_SHAPES = "ttl/agrifoodloop-msf.ttl", "ttl/agrifoodloop-msf-shapes.ttl", "ttl/v0.4.1/agrifoodloop-msf-shapes.ttl"
APPLE, ALGAE = "ttl/agrifoodloop-msf-example.ttl", "ttl/agrifoodloop-msf-example-algae.ttl"
FIX = lambda n: f"ttl/fixtures/fixture-{n}.ttl"

OG = Graph().parse(ONT)
SG = {"v1.0.0": Graph().parse(SHAPES), "v0.4.1": Graph().parse(OLD_SHAPES)}
D = lambda v: Literal(str(v), datatype=XSD.decimal)

def owners(sg):
    own = {}
    for ns in sg.subjects(RDF.type, SH.NodeShape):
        for p in list(sg.objects(ns, SH.property)) + list(sg.objects(ns, SH.sparql)):
            own[p] = ns
    return own
OWN = {k: owners(v) for k, v in SG.items()}

def short(x): return str(x).split('#')[-1]

def run(g, version="v1.0.0"):
    # Ontology and data are validated as one graph. pySHACL's ont_graph option only copies
    # class and property axioms ("inoculation"), not facts about ontology individuals such
    # as msf:nitrogen msf:containedInSubstance msf:dryMatter, which the shapes rely on.
    sg, g = SG[version], g + OG
    c_strict, rg, _ = validate(g, shacl_graph=sg, inference="rdfs", advanced=True)
    c_lenient, _, _ = validate(g, shacl_graph=sg, inference="rdfs", advanced=True, allow_warnings=True)
    res = {"Violation": set(), "Warning": set(), "Info": set()}
    where = []
    for r in rg.subjects(RDF.type, SH.ValidationResult):
        src = rg.value(r, SH.sourceShape); src = OWN[version].get(src, src)
        nm = short(src).replace("Shape", ""); sev = short(rg.value(r, SH.resultSeverity))
        res[sev].add(nm); where.append(f"{nm}@{short(rg.value(r, SH.focusNode))}")
    return res, c_strict, c_lenient, sorted(set(where))

def load(*files):
    g = Graph()
    for f in files: g.parse(f)
    return g

def mut(files, fn=None):
    g = load(*files)
    if fn: fn(g)
    return g

def status(res):
    if res["Violation"]: return "violated"
    if res["Warning"]:   return "insufficient data"
    return "accepted"

TESTS = []   # (id, group, description, graph builder, expected {V,W,I}, compare with v0.4.1?)
def T(tid, group, desc, files, fn=None, V=(), W=(), I=(), old=False):
    TESTS.append((tid, group, desc, lambda: mut(files, fn), {"Violation": set(V), "Warning": set(W), "Info": set(I)}, old))

# ---------------------------------------------------------------- positive cases
def p7(g):
    g.remove((EXA.F2_pomace, MSF.hasDestination, MSF.AnimalFeed))
    g.add((EXA.F2_pomace, MSF.hasDestination, MSF.BioMaterialProcessing))
T("P1", "positive", "apple juice line, as published", [APPLE])
T("P2", "positive", "microalgae PBR, as published", [ALGAE], I=["ReactiveExclusion"])
T("P3", "positive", "two delivery lots with different dry-matter contents", [FIX("two-lots")])
T("P4", "positive", "split into two pressings, merged again", [FIX("split-merge")])
T("P5", "positive", "storage with opening stock and stock change +20 kg", [FIX("storage")], old=True)
T("P6", "positive", "water, dry matter and nitrogen contained in dry matter", [APPLE, FIX("nitrogen")], old=True)
T("P7", "positive", "pomace: by-product of juice line, feedstock of pectin line", [APPLE, FIX("two-systems")], p7)
T("P8", "positive", "boundary fixture, unperturbed", [FIX("boundary")])

# ---------------------------------------------------------------- balances and data sufficiency
def n1(g):  g.set((EXA.F1a_toTank, MSF.massKg, D(712)))
T("N1", "balance", "flow F1a mass 750 -> 712 kg", [APPLE], n1, V=["MassBalance", "FlowCoupling"])
def n2(g):
    g.set((EXA.sc_juiceRaw_water, MSF.massKg, D(680))); g.set((EXA.sc_juiceRaw_dm, MSF.massKg, D(70)))
T("N2", "balance", "raw juice water 660 -> 680, dry matter 90 -> 70 kg", [APPLE], n2,
  V=["SubstanceBalance", "TransferCoefficientConsistency"])
def n5(g):  g.remove((EXA.F2_pomace, MSF.massKg, None))
T("N5", "data", "pomace flow F2 without mass", [APPLE], n5, V=["MaterialFlow"], W=["MassBalanceData"], old=True)
def n5b(g):
    g.remove((EXA.F1a_toTank, MSF.massKg, None)); g.remove((EXA.F1b_toS2, MSF.massKg, None))
T("N5b", "data", "masses missing on both sides of the tank", [APPLE], n5b,
  V=["MaterialFlow"], W=["MassBalanceData"], old=True)
def n5c(g): g.remove((EXA.F2_pomace, MSF.hasSubstanceContent, EXA.sc_pomace_dm))
T("N5c", "data", "pomace flow F2 without its dry-matter content", [APPLE], n5c, W=["SubstanceBalanceData"])
def n13(g): g.set((EXA.tank_juice, MSF.stockChangeKg, D(30)))
T("N13", "balance", "tank stock change 0 -> 30 kg, no stock portions", [APPLE], n13,
  V=["MassBalance"], W=["SubstanceBalanceData"])
def n14(g):
    g.remove((EXG.pbr, RDF.type, MSF.ReactiveStep)); g.add((EXG.pbr, RDF.type, MSF.TransformationStep))
T("N14", "balance", "PBR retyped from ReactiveStep to TransformationStep", [ALGAE], n14,
  V=["SubstanceBalance"], W=["TransferCoefficientCoverage"])
def n15(g): g.set((EXG.F_o2, MSF.massKg, D(60)))
T("N15", "balance", "PBR oxygen export 100 -> 60 kg (flow only)", [ALGAE], n15,
  V=["MassBalance", "FlowCoupling"], I=["ReactiveExclusion"])
def n16(g):
    g.add((EXG.F_extra, RDF.type, MSF.ExportFlow)); g.add((EXG.F_extra, MSF.originatesFrom, EXG.src_water))
    g.add((EXG.F_extra, MSF.massKg, D(5)))
T("C16", "control", "extra 5 kg leaving a MaterialSource (boundary nodes are not balanced)", [ALGAE], n16,
  I=["ReactiveExclusion"])

# ---------------------------------------------------------------- coefficients
def n3(g):  g.set((EXA.tc_dm_pomace, MSF.coefficientValue, D("0.2333")))
T("N3", "coefficients", "dry-matter coefficients at S1 sum to 0.8333", [APPLE], n3,
  V=["TransferCoefficientSum", "TransferCoefficientConsistency"])
def n3b(g):
    g.set((EXA.tc_dm_juice, MSF.coefficientValue, D("0.5"))); g.set((EXA.tc_dm_pomace, MSF.coefficientValue, D("0.5")))
T("N3b", "coefficients", "dry-matter coefficients 0.5/0.5: sum one, outputs 90/60 kg", [APPLE], n3b,
  V=["TransferCoefficientConsistency"], old=True)
def n7(g):  g.remove((EXA.tc_water_juice, MSF.tcTargetFlow, None))
T("N7", "coefficients", "coefficient without target flow", [APPLE], n7,
  V=["TransferCoefficient"], W=["TransferCoefficientCoverage"])
def n7b(g):
    for tc in (EXA.tc2_dm_juice, EXA.tc2_dm_vapour):
        g.remove((EXA.S2_pasteurisation, MSF.hasTransferCoefficient, tc)); g.remove((tc, None, None))
T("N7b", "coefficients", "S2 without dry-matter coefficients", [APPLE], n7b,
  W=["TransferCoefficientCoverage"], old=True)

# ---------------------------------------------------------------- coupling and genealogy (C1)
def n17(g): g.set((EXA.F3_juice, MSF.transfersPortion, EXA.p_juiceRaw))
T("N17", "coupling", "product flow F3 transfers the raw juice instead of the pasteurised batch", [APPLE], n17,
  V=["FlowCoupling", "StepCoupling"])
def n18(g): g.add((EXA.p_pomace, MSF.derivedFrom, EXA.p_juiceRaw))
T("N18", "coupling", "pomace derived from raw juice (no node witnesses it)", [APPLE], n18, V=["Genealogy"])
def n19(g): g.add((EXA.p_apples, MSF.derivedFrom, EXA.p_juicePasteurised))
T("N19", "coupling", "apples derived from the finished juice (cycle)", [APPLE], n19, V=["Genealogy"])
def n11(g): g.remove((EXA.p_juiceRaw, MSF.derivedFrom, EXA.p_apples))
T("N11", "coupling", "genealogy link raw juice -> apples removed", [APPLE], n11, I=["RoleTraceabilityMain"])

# ---------------------------------------------------------------- composition
def n4(g):  g.set((EXA.sc_apples_dm, MSF.massKg, D(400)))
T("N4", "composition", "apple dry matter 150 -> 400 kg", [APPLE], n4,
  V=["SubstanceSum", "SubstanceBalance", "TransferCoefficientConsistency", "MassFraction"])
def n6(g):  g.set((EXA.sc_apples_water, MSF.massFraction, D("1.4")))
T("N6", "composition", "water mass fraction 0.85 -> 1.4", [APPLE], n6, V=["SubstanceContent", "MassFraction"])
def n6b(g): g.remove((EXA.sc_apples_water, MSF.fractionBasis, None))
T("N6b", "composition", "mass fraction without basis", [APPLE], n6b, V=["MassFraction"])
def n21(g): g.set((EXA.sc_pomace_n, MSF.massKg, D(70)))
T("N21", "composition", "pomace nitrogen 0.36 -> 70 kg (exceeds dry matter)", [APPLE, FIX("nitrogen")], n21,
  V=["NestedContent", "SubstanceBalance", "TransferCoefficientConsistency"])

# ---------------------------------------------------------------- storage (C4)
def n22(g): g.set((EXS.T, MSF.stockChangeKg, D(25)))
T("N22", "storage", "stock change 20 -> 25 kg against stock portions", [FIX("storage")], n22, V=["Stock", "MassBalance"])
def n23(g):
    g.set((EXS.R_d, MSF.massKg, D("12.5"))); g.set((EXS.R_w, MSF.massKg, D("57.5")))
T("N23", "storage", "closing stock dry matter 10.5 -> 12.5 kg (mass kept)", [FIX("storage")], n23, V=["SubstanceBalance"])

# ---------------------------------------------------------------- roles and topology (C3)
def n8(g):  g.remove((EXA.F2_pomace, MSF.hasDestination, None))
T("N8", "roles", "residual flow without FLW destination", [APPLE], n8, I=["ResidualDestination"])
def n9(g):
    g.remove((EXA.role_pomace, RDF.type, MSF.ByProductRole)); g.add((EXA.role_pomace, RDF.type, MSF.MainProductRole))
T("N9", "roles", "pomace role by-product -> main product", [APPLE], n9, V=["RoleCoherenceMain"])
def n10(g):
    g.remove((EXA.role_saft, RDF.type, MSF.MainProductRole)); g.add((EXA.role_saft, RDF.type, MSF.ResidualRole))
T("N10", "roles", "juice role main product -> residual", [APPLE], n10, V=["RoleCoherenceResidual"])
def n12(g): g.remove((EXA.role_pomace, MSF.roleRealizedIn, None))
T("N12", "roles", "role without roleRealizedIn", [APPLE], n12, V=["MaterialRole"])
def n24(g):
    p7(g); g.add((EXA.pectinLine, OBO.BFO_0000117, EXA.F2_pomace))
T("N24", "roles", "F2 (export of the juice line) also asserted part of the pectin line", [APPLE, FIX("two-systems")], n24,
  V=["Topology"])

# ---------------------------------------------------------------- tolerance boundaries
def bm(x):
    def f(g):
        g.set((EXB.Fout, MSF.massKg, D(Decimal("100.000") - Decimal(x))))
        g.set((EXB.pout, MSF.massKg, D(Decimal("100.000") - Decimal(x))))
    return f
def bs(y):
    def f(g): g.set((EXB.qout_w, MSF.massKg, D(Decimal("50.0000") - Decimal(y))))
    return f
T("B1", "boundary", "mass deviation 0.009 kg at tau = 0.010 kg", [FIX("boundary")], bm("0.009"))
T("B2", "boundary", "mass deviation 0.010 kg at tau = 0.010 kg", [FIX("boundary")], bm("0.010"))
T("B3", "boundary", "mass deviation 0.011 kg at tau = 0.010 kg", [FIX("boundary")], bm("0.011"), V=["MassBalance"])
T("B4", "boundary", "water deviation 0.0009 kg at tau_s = 0.001 kg", [FIX("boundary")], bs("0.0009"))
T("B5", "boundary", "water deviation 0.0010 kg at tau_s = 0.001 kg", [FIX("boundary")], bs("0.0010"))
T("B6", "boundary", "water deviation 0.0011 kg at tau_s = 0.001 kg", [FIX("boundary")], bs("0.0011"), V=["SubstanceBalance"])

# ---------------------------------------------------------------- run
def fmt(res):
    return "; ".join(f"{k[0]}={','.join(sorted(v))}" for k, v in res.items() if v) or "-"

if __name__ == "__main__":
    lines, rows, ok_all = [], [], 0
    lines.append(f"AFL-MSF v1.0.0 SHACL test matrix -- Python {platform.python_version()}, "
                 f"rdflib {rdflib.__version__}, pySHACL {pyshacl.__version__}, inference=rdfs")
    for f in [ONT, SHAPES, APPLE, ALGAE] + [FIX(n) for n in ("two-lots", "split-merge", "storage", "nitrogen", "two-systems", "boundary")]:
        lines.append(f"  sha256 {hashlib.sha256(open(f, 'rb').read()).hexdigest()[:16]}  {f}")
    lines.append("")
    rows.append("\t".join(["id", "group", "edit", "expected", "observed", "match", "status",
                           "conforms_strict", "conforms_allow_warnings", "results", "v0.4.1_observed", "v0.4.1_status"]))
    for tid, group, desc, build, exp, old in TESTS:
        res, cs, cl, where = run(build())
        match = res == exp; ok_all += match
        oldtxt, oldst = "", ""
        if old:
            ores, _, _, owhere = run(build(), "v0.4.1")
            oldtxt, oldst = f"{fmt(ores)} [{', '.join(owhere) or '-'}]", status(ores)
        lines.append(f"{tid:4s} {desc[:70]:70s} {'OK' if match else 'MISMATCH'}")
        lines.append(f"     expected {fmt(exp)}")
        lines.append(f"     observed {fmt(res)}  | status: {status(res)} | conforms strict={cs} allow_warnings={cl}")
        lines.append(f"     results  {', '.join(where) or '-'}")
        if old: lines.append(f"     v0.4.1 shapes: {oldtxt} | status: {oldst}")
        rows.append("\t".join([tid, group, desc, fmt(exp), fmt(res), str(match), status(res), str(cs), str(cl),
                               ", ".join(where), oldtxt, oldst]))
    lines.append(f"\n{ok_all}/{len(TESTS)} tests match their expected result")
    open("results_shacl.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    open("results_shacl.tsv", "w", encoding="utf-8").write("\n".join(rows) + "\n")
    print("\n".join(lines))

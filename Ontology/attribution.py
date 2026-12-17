"""Batch-resolved substance attribution (K1 and the multi-lot cases).

Run from Ontology/:  python attribution.py   -> results_attribution.txt

Walks msf:derivedFrom backwards from a target portion. Each derivation child <- parent is
witnessed by the process node that takes the parent in and gives the child out; the share
of the parent's substance mass that reaches the child is
  - at a production step: the declared transfer coefficient of the flow carrying the child;
    without one, 1 only if that flow is the step's single output carrying the substance,
    otherwise the derivation is unresolved and the attribution incomplete (no default);
  - at a storage: ideal mixing, m_s(child) / (inputs + opening stock of the period);
  - at a reactive step: unresolved for every substance.
Shares multiply along paths and add up at root portions (no msf:derivedFrom). Genealogies
are acyclic (msf:GenealogyShape), so the transfer matrix is nilpotent and the iteration is
the finite Neumann series sum_k T^k; it stops after the longest path. The global check
compares the attributed loads with the substance mass declared on the target.
"""
from decimal import Decimal
from rdflib import Graph, Namespace, RDF
from rdflib.namespace import XSD

MSF = Namespace("https://agrifooddata.github.io/AgriFoodLoop/msf#")
ONT = "ttl/agrifoodloop-msf.ttl"
APPLE = "ttl/agrifoodloop-msf-example.ttl"
FIX = lambda n: f"ttl/fixtures/fixture-{n}.ttl"
TOL = Decimal("0.001")

def load(*files):
    g = Graph().parse(ONT)
    for f in files: g.parse(f)
    return g

def short(x): return str(x).split('#')[-1]

def is_a(g, x, cls):
    sub = {cls} | set(g.transitive_subjects(Namespace("http://www.w3.org/2000/01/rdf-schema#").subClassOf, cls))
    return any((x, RDF.type, c) in g for c in sub)

def content(g, p, s):
    for c in g.objects(p, MSF.hasSubstanceContent):
        if (c, MSF.ofSubstance, s) in g:
            return Decimal(str(g.value(c, MSF.massKg)))
    return None

def inputs(g, n):
    ins = {g.value(f, MSF.transfersPortion) for f in g.subjects(MSF.entersInto, n)}
    return ins | set(g.objects(n, MSF.openingStock)) | set(g.objects(n, MSF.stepConsumes))

def outputs(g, n):
    outs = {g.value(f, MSF.transfersPortion) for f in g.subjects(MSF.originatesFrom, n)}
    return outs | set(g.objects(n, MSF.closingStock)) | set(g.objects(n, MSF.stepProduces))

def witness(g, child, parent):
    for n in set(g.subjects(MSF.entersInto, None)) | set(g.subjects(MSF.stepConsumes, None)) | \
             {g.value(f, MSF.entersInto) for f in g.subjects(MSF.entersInto, None)} | \
             set(g.subjects(MSF.openingStock, None)):
        if n is not None and is_a(g, n, MSF.ProcessNode) and parent in inputs(g, n) and child in outputs(g, n):
            return n
    return None

def share(g, child, parent, s):
    n = witness(g, child, parent)
    if n is None: return None, "no witnessing node"
    if is_a(g, n, MSF.ReactiveStep): return None, f"{short(n)} is reactive"
    if is_a(g, n, MSF.Storage):
        avail = sum((content(g, q, s) or Decimal(0)) for q in
                    {g.value(f, MSF.transfersPortion) for f in g.subjects(MSF.entersInto, n)} |
                    set(g.objects(n, MSF.openingStock)))
        return content(g, child, s) / avail, f"{short(n)} ideal mixing"
    flows = [f for f in g.subjects(MSF.originatesFrom, n) if g.value(f, MSF.transfersPortion) == child]
    for tc in g.objects(n, MSF.hasTransferCoefficient):
        if (tc, MSF.ofSubstance, s) in g and g.value(tc, MSF.tcTargetFlow) in flows:
            return Decimal(str(g.value(tc, MSF.coefficientValue))), f"{short(n)} declared"
    carriers = [f for f in g.subjects(MSF.originatesFrom, n)
                if any((c, MSF.ofSubstance, s) in g for c in g.objects(f, MSF.hasSubstanceContent))]
    if len(carriers) == 1 and carriers[0] in flows:
        return Decimal(1), f"{short(n)} single output"
    return None, f"{short(n)} coefficient missing"

def attribute(g, target, s):
    frontier, roots, unresolved, rounds, paths = {target: Decimal(1)}, {}, [], 0, []
    stack = [(target, Decimal(1), [short(target)])]
    while stack:                                   # path enumeration, for reporting only
        p, sh, path = stack.pop()
        parents = list(g.objects(p, MSF.derivedFrom))
        if not parents: paths.append((path, sh)); continue
        for q in parents:
            f, _ = share(g, p, q, s)
            if f is not None: stack.append((q, sh * f, path + [short(q)]))
    while frontier:                                # the fixpoint iteration
        rounds += 1; nxt = {}
        for p, sh in frontier.items():
            parents = list(g.objects(p, MSF.derivedFrom))
            if not parents:
                roots[p] = roots.get(p, Decimal(0)) + sh; continue
            for q in parents:
                f, why = share(g, p, q, s)
                if f is None: unresolved.append(f"{short(p)} <- {short(q)} ({why})"); continue
                nxt[q] = nxt.get(q, Decimal(0)) + sh * f
        frontier = nxt
    return roots, unresolved, rounds, paths

def label(g, p): return str(g.value(p, MSF.lotIdentifier) or short(p))

CASES = [
    ("K1", "apple juice line, finished batch", [APPLE], "JUP-2026-0007", MSF.dryMatter, None),
    ("K1w", "apple juice line, finished batch (water)", [APPLE], "JUP-2026-0007", MSF.water, None),
    ("K1-N7b", "as K1, S2 without dry-matter coefficients", [APPLE], "JUP-2026-0007", MSF.dryMatter, "n7b"),
    ("P3", "two delivery lots", [FIX("two-lots")], "JUC-AB", MSF.dryMatter, None),
    ("P4", "split and merge", [FIX("split-merge")], "JUC-C", MSF.dryMatter, None),
    ("P5-out", "storage: output batch", [FIX("storage")], "JUC-O", MSF.dryMatter, None),
    ("P5-stock", "storage: closing stock", [FIX("storage")], "R", MSF.dryMatter, None),
    ("P7", "pectin from the juice line's pomace", [APPLE, FIX("two-systems")], "PEC-2026-0007", MSF.dryMatter, None),
]

if __name__ == "__main__":
    out = []
    for cid, desc, files, tgt, s, edit in CASES:
        g = load(*files)
        if edit == "n7b":
            S2 = Namespace("https://example.org/agrifoodloop/apfelsaft#")
            for tc in (S2.tc2_dm_juice, S2.tc2_dm_vapour):
                g.remove((S2.S2_pasteurisation, MSF.hasTransferCoefficient, tc)); g.remove((tc, None, None))
        target = next((p for p, _, o in g.triples((None, MSF.lotIdentifier, None)) if str(o) == tgt), None) \
                 or next(p for p in g.subjects(RDF.type, None) if short(p) == tgt)
        roots, unresolved, rounds, paths = attribute(g, target, s)
        declared = content(g, target, s)
        out.append(f"{cid:8s} {desc} -- {short(s)} of {tgt} (declared {declared} kg), {rounds} rounds")
        total = Decimal(0)
        for r, sh in sorted(roots.items(), key=lambda kv: label(g, kv[0])):
            load_ = sh * content(g, r, s); total += load_
            out.append(f"         from {label(g, r):14s} share {sh.normalize()}  load {load_.quantize(Decimal('0.000001'))} kg")
        for path, sh in sorted(paths):
            out.append(f"         path {' <- '.join(path)}  share {sh.normalize()}")
        if unresolved:
            out.append(f"         INCOMPLETE: unresolved {'; '.join(sorted(set(unresolved)))}")
        else:
            res = abs(total - declared)
            out.append(f"         sum {total.quantize(Decimal('0.000001'))} kg, residual {res.quantize(Decimal('0.000001'))} kg"
                       f" -> {'consistent' if res <= TOL else 'INCONSISTENT'} (tolerance {TOL} kg)")
    open("results_attribution.txt", "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out))

"""Independent recount of the measured headline from runs/<run>/grades.json verdicts only: no substitute imports,
no labels, prints counts and exact sign-test p values, never answer values. Usage: python tests/recount.py pilot-g31"""
import json, sys
from math import comb
from collections import defaultdict, Counter
run = sys.argv[1]
g = json.load(open(f"runs/{run}/grades.json", encoding="utf-8"))["grades"]
cell = defaultdict(dict); dup = Counter()
for tid, x in g.items():
    if x.get("arm") in (None, "REMOVED_WEB"): continue
    k = (x["arm"], x["condition"]); cid = x["company_id"]
    if cid in cell[k]: dup[k] += 1
    cell[k][cid] = bool(x.get("verified"))
companies = sorted({c for v in cell.values() for c in v})
print(run, "companies", len(companies), "duplicates", dict(dup) or 0)
for k in sorted(cell): print(" ", "/".join(k), sum(cell[k].values()), "/", len(companies))
def sign_p(b, c):
    n = b + c; k = min(b, c)
    num = 2 * sum(comb(n, i) for i in range(k + 1)); den = 2 ** n
    from math import gcd
    num = min(num, den); q = gcd(num, den); return f"{num//q}/{den//q}"
def paired(a, b):
    A, B = cell[a], cell[b]
    rr = sum(1 for c in companies if A.get(c) and B.get(c)); rw = sum(1 for c in companies if A.get(c) and not B.get(c))
    wr = sum(1 for c in companies if not A.get(c) and B.get(c)); ww = len(companies) - rr - rw - wr
    print(f"  {'/'.join(a)} vs {'/'.join(b)}: RR {rr} RW {rw} WR {wr} WW {ww}  p {sign_p(rw, wr)}")
paired(("VENDOR_A","NEUTRAL"),("AGENT_WEB","NEUTRAL"))
paired(("CHOICE","EVIDENCE+PRAISE"),("CHOICE","PRAISE"))
paired(("CHOICE","EVIDENCE"),("CHOICE","NEUTRAL"))

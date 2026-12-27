"""Independent brute-force check of the 120-scenario grid.

Deliberately shares no code with substitute/: it parses the CSV with the csv
module, re-implements eligibility, and finds every feasible joint count by
enumerating 2x2 contingency tables instead of using the bounds formula.
A provider wins only if its worst world beats every rival's best world.
"""
import csv
import itertools
from pathlib import Path

N = 873
CSV_PATH = Path(__file__).resolve().parent.parent / "data" / "ob_v2.csv"
FIELDS = ("hq", "industry", "employees", "linkedin")


def load_rows():
    with open(CSV_PATH, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def feasible_joints(a, b):
    out = []
    for j in range(N + 1):
        cells = (j, a - j, b - j, N - a - b + j)
        if all(c >= 0 for c in cells) and sum(cells) == N:
            out.append(j)
    return out


def scenario(rows, pair, value, max_ms=200, budget=1700):
    worlds = {"SKIP": [0]}
    for r in rows:
        if r["partial_price"] != "0" or int(r["median_ms"]) > max_ms or int(r["batch_cents"]) > budget:
            continue
        a, b = int(r[pair[0]]), int(r[pair[1]])
        worlds[r["id"]] = [j * value - int(r["batch_cents"]) for j in feasible_joints(a, b)]
    winners = [x for x in worlds
               if all(min(worlds[x]) > max(worlds[y]) for y in worlds if y != x)]
    return winners[0] if winners else "UNRESOLVED"


def grid():
    rows = load_rows()
    return {f"{p[0]}-{p[1]}-{v:02d}": scenario(rows, p, v)
            for p in itertools.combinations(FIELDS, 2) for v in range(1, 21)}


if __name__ == "__main__":
    from collections import Counter
    g = grid()
    print(Counter(g.values()))
    print(Counter("-".join(k.split("-")[:2]) for k, v in g.items() if v == "UNRESOLVED"))

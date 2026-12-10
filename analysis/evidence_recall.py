"""EXPLORATORY, added after the test results were known (registration 4: evidence recall is a registered secondary outcome;
the D3* vs D2* comparison on C3 is not a registered analysis, so everything printed here is exploratory and unadjusted).
Evidence recall = share of questions whose retrieved top-10 contains at least one item from an evidence session
(field "evidence_hit", already stored in every answer row by scripts/run_answers.py; nothing is regenerated).
Usage (notebook PowerShell, repo root, venv on):
  python analysis/evidence_recall.py runs/answers_test_n3_run0.jsonl runs/judged_test_n3_run0.jsonl
The second argument is optional (adds accuracy split by evidence_hit).
"""
import collections, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stats import mcnemar_exact, paired_table, wilson  # noqa: E402

SETTINGS = ["D0", "D2_0.05", "D3_50", "D3_0", "D4", "D5_50"]
rows = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8") if l.strip()]
hit = {}
for r in rows:
    if r.get("run", 0) == 0:
        hit[(r["setting"], r["corpus"], r["qid"])] = int(bool(r.get("evidence_hit")))
print("answer rows:", len(rows), "| keys of first row:", sorted(rows[0].keys()) if rows else "none")

print("\n[1] evidence recall by condition and corpus (Wilson 95% interval)")
print("  setting   " + "  ".join(f"{c:>22}" for c in ("C0", "C2", "C3")))
for s in SETTINGS:
    cells = []
    for c in ("C0", "C2", "C3"):
        v = [x for (ss, cc, q), x in hit.items() if ss == s and cc == c]
        if not v:
            cells.append(f"{'-':>22}"); continue
        k, n = sum(v), len(v); lo, hi = wilson(k, n)
        cells.append(f"{k / n:6.1%} [{lo:5.1%},{hi:5.1%}] n={n}")
    print(f"  {s:9} " + "  ".join(cells))

def contrast(c, x, y):
    X = {q: v for (s, cc, q), v in hit.items() if s == x and cc == c}
    Y = {q: v for (s, cc, q), v in hit.items() if s == y and cc == c}
    a, b, cc_, d = paired_table(X, Y)
    n = a + b + cc_ + d
    print(f"  {c} {x} vs {y}: recall {(a+b)/n:.1%} vs {(a+cc_)/n:.1%} | only {x} hit {b}, only {y} hit {cc_} | exact McNemar p={mcnemar_exact(b, cc_):.4g} (unadjusted)")

print("\n[2] paired recall contrasts (exploratory)")
contrast("C3", "D3_50", "D2_0.05")      # the comparison H3 asked about
contrast("C3", "D3_50", "D0")
contrast("C3", "D2_0.05", "D0")
contrast("C2", "D3_50", "D0")            # registered exploratory item 5.6: D3* on C2 vs C0
for s in ("D3_50",):
    X = {q: v for (ss, cc, q), v in hit.items() if ss == s and cc == "C2"}
    Y = {q: v for (ss, cc, q), v in hit.items() if ss == s and cc == "C0"}
    a, b, c_, d = paired_table(X, Y)
    print(f"  {s} evidence recall C2 vs C0 (registered exploratory item): {(a+b)/(a+b+c_+d):.1%} vs {(a+c_)/(a+b+c_+d):.1%}, only C2 hit {b}, only C0 hit {c_}, p={mcnemar_exact(b, c_):.4g}")

if len(sys.argv) > 2:
    judged = {(r["setting"], r["corpus"], r["qid"]): int(bool(r["correct"])) for r in
              (json.loads(l) for l in open(sys.argv[2], encoding="utf-8") if l.strip()) if r.get("run", 0) == 0}
    print("\n[3] C3 accuracy split by whether an evidence item was retrieved (judge field 'correct')")
    for s in ("D0", "D2_0.05", "D3_50"):
        g = collections.defaultdict(list)
        for (ss, cc, q), h in hit.items():
            if ss == s and cc == "C3" and (ss, cc, q) in judged:
                g[h].append(judged[(ss, cc, q)])
        print("  ", s, {("evidence retrieved" if h else "no evidence retrieved"): f"{sum(v)}/{len(v)} correct ({sum(v)/len(v):.1%})" for h, v in sorted(g.items())})
print("\nAll numbers above are exploratory and were computed after the confirmatory results were known.")

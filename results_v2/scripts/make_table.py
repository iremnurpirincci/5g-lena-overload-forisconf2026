#!/usr/bin/env python3
"""Table I rows (LaTeX) from y2 (+ o6_sat) summaries. Mean +- 95% CI; CI < 0.005 in the printed unit omitted."""
import csv, os
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # results_v2/
rows = [r for n in ("y2", "o6_sat") for r in csv.DictReader(open(f"{B}/{n}/summary.csv")) if r["type"] == "BE"]
rows.sort(key=lambda r: (int(r["ue"]), int(r["lam"])))
def f(r, m, scale=1, nd=2):
    mu, ci = float(r[f"{m}_mean"]) * scale, float(r[f"{m}_ci"]) * scale
    s = f"{mu:.{nd}f}"
    if round(ci, nd) > 0:
        s += f"$\\pm${ci:.{nd}f}"
    return s
out = []
prev = None
for r in rows:
    if prev and prev != r["ue"]:
        out.append("\\midrule")
    prev = r["ue"]
    lam = int(r["lam"]); laml = f"{lam//1000}\\,000" if lam >= 10000 else str(lam)
    out.append(" & ".join([r["ue"], laml, f"{float(r['G_mean']):.1f}", f(r, "S"), f(r, "U", 100),
                           f(r, "Dr", 100), f(r, "D")]) + " \\\\")
open(os.path.join(os.path.dirname(B), "paper", "table_be_rows.tex"), "w").write("\n".join(out) + "\n")
print("\n".join(out))

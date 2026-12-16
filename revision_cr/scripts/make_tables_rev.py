#!/usr/bin/env python3
"""LaTeX rows of Tables III and IV (camera-ready) from revision_cr/results/<exp>/summary.csv
and results_v2 (baseline). Mean +- 95% CI; CI that rounds to 0 is omitted.
Usage: make_tables_rev.py <results_v2_dir> <revision_results_dir> <paper_dir>"""
import csv, sys, statistics
import pandas as pd
from scipy import stats
V2, REV, PAPER = sys.argv[1:4]


def S(exp):
    return {(r["type"], int(r["ue"]), int(r["lam"])): r for r in csv.DictReader(open(f"{REV}/{exp}/summary.csv"))}


def base_summary():
    df = pd.read_csv(f"{V2}/y2/runs.csv").rename(columns={"Dr": "Ud"})
    out = {}
    for (t, ue, lam), g in df.groupby(["type", "ue", "lam"]):
        n = len(g); tq = stats.t.ppf(0.975, n - 1)
        r = {}
        for m in ("G", "S", "U", "D", "Ud"):
            r[f"{m}_mean"] = g[m].mean(); r[f"{m}_ci"] = tq * g[m].std(ddof=1) / n ** 0.5
        out[(t, ue, lam)] = r
    return out


def f(r, m, scale=1, nd=2):
    mu, ci = float(r[f"{m}_mean"]) * scale, float(r[f"{m}_ci"]) * scale
    s = f"{mu:.{nd}f}"
    if ci == ci and round(ci, nd) > 0:
        s += f"$\\pm${ci:.{nd}f}"
    return s


B = base_summary()
rows3 = [
    ("Baseline (Table~\\ref{tab:be})", B[("BE", 2, 40000)]),
    ("Non-GBR (PDB 300 ms)", S("e1_ngbr_w06")[("BE", 2, 40000)]),
    ("$T_\\mathrm{w}=3$ s", S("e1_gbr_w30")[("BE", 2, 40000)]),
    ("Non-GBR, $T_\\mathrm{w}=3$ s", S("e1_ngbr_w30")[("BE", 2, 40000)]),
    ("BWP switch off", S("e4_noswitch")[("BE", 2, 40000)]),
    ("BWP switch off, 4 UEs", S("e4_noswitch")[("BE", 4, 20000)]),
    ("8 UEs (4 BE UEs)", S("e5_ue8")[("BE", 8, 10000)]),
    ("100 m, LOS", S("e3_los100")[("BE", 2, 40000)]),
    ("100 m, NLOS", S("e3_nlos100")[("BE", 2, 40000)]),
    ("100 m, NLOS, fading", S("e3_nlos100_fad")[("BE", 2, 40000)]),
]
out = []
for lab, r in rows3:
    out.append(" & ".join([lab, f(r, "S"), f(r, "U", 100), f(r, "Ud", 100), f(r, "D")]) + " \\\\")
open(f"{PAPER}/table_ext_rows.tex", "w").write("\n".join(out) + "\n")
print("\n".join(out))

rows4 = []
for lab, exp, key in [("RR, $\\le$4.2 m", "e2_rr_asym", 40000), ("PF, $\\le$4.2 m", "e2_pf_asym", 40000),
                      ("RR, NLOS", "e2b_rr_asym_nlos", 40000), ("PF, NLOS", "e2b_pf_asym_nlos", 40000),
                      ("MR, NLOS", "e2b_mr_asym_nlos", 40000)]:
    s = S(exp)
    v, a = s[("BEvic", 4, key)], s[("BEatk", 4, key)]
    runs = [r for r in csv.DictReader(open(f"{REV}/{exp}/runs.csv")) if r["type"] == "BEvic" and int(r["lam"]) == key]
    harmed = sum(float(r["U"]) > 0.01 for r in runs)
    rows4.append(" & ".join([lab, f(v, "S"), f(v, "U", 100), f"{harmed}/{len(runs)}", f(a, "S"), f(a, "Ud", 100)]) + " \\\\")
open(f"{PAPER}/table_asym_rows.tex", "w").write("\n".join(rows4) + "\n")
print("\n".join(rows4))

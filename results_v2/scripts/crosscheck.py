#!/usr/bin/env python3
"""Cross-check every number quoted in main.tex against the raw-derived CSVs."""
import csv, glob, json, os, re, statistics, sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # results_v2/
sys.path.insert(0, B + "/scripts")
from analyze import parse
def load(n, f="summary.csv"): return list(csv.DictReader(open(f"{B}/{n}/{f}")))
S = {(r["type"], int(r["ue"]), int(r["lam"])): r for n in ("y2", "o6_sat") for r in load(n)}
RUNS = load("y2", "runs.csv") + load("o6_sat", "runs.csv")
g = lambda t, u, l, m: float(S[(t, u, l)][m])
ok = 0; bad = 0
def chk(desc, val, lo, hi):
    global ok, bad
    st = lo <= val <= hi
    ok += st; bad += (not st)
    print(("OK  " if st else "FAIL"), f"{desc}: {val:.4f}  (claim range {lo}..{hi})")
# saturation, plateau
for u, l in [(2, 20000), (2, 40000), (4, 10000), (4, 20000), (4, 40000)]:
    chk(f"plateau S ue{u} lam{l}", g("BE", u, l, "S_mean"), 184.3, 186.55)
chk("163.8 Mbps delivered (U<=0.17%) all seeds", max(float(r["U"]) for r in RUNS if r["type"]=="BE" and r["ue"]=="2" and r["lam"]=="16000")*100, 0, 0.175)
r18 = [r for r in RUNS if r["type"]=="BE" and r["ue"]=="2" and r["lam"]=="18000"]
hi = [r for r in r18 if float(r["S"]) > 180]; lo = [r for r in r18 if float(r["S"]) < 180]
chk("184.3: #seeds high plateau", len(hi), 8, 8)
chk("184.3: high U %", max(100*float(r["U"]) for r in hi), 0.165, 0.185)
chk("184.3: high D ms", statistics.mean(float(r["D"]) for r in hi), 1.045, 1.055)
chk("184.3: low U %", statistics.mean(100*float(r["U"]) for r in lo), 5.65, 5.75)
chk("184.3: low D ms", statistics.mean(float(r["D"]) for r in lo), 18.35, 18.45)
pl = [float(r["S"]) for r in RUNS if r["type"]=="BE" and r["lam"] in ("40000",) ]
chk("plateau low group min", min(pl), 173.0, 174.0)
chk("plateau high group max", max(pl), 189.0, 190.0)
lows = sorted({(r["ue"], r["seed"]) for r in RUNS if r["type"]=="BE" and r["lam"]=="40000" and float(r["S"]) < 180})
print("    low-plateau seeds:", lows)
# sub-saturation
sub = [(2,1000),(2,2500),(2,5000),(2,10000),(2,12000),(2,14000),(2,16000),(4,1000),(4,2500),(4,5000)]
chk("sub-sat max U %", max(100*g("BE",u,l,"U_mean") for u,l in sub), 0, 0.17)
chk("sub-sat min D", min(g("BE",u,l,"D_mean") for u,l in sub), 0.82, 0.83)
chk("sub-sat max D", max(g("BE",u,l,"D_mean") for u,l in sub), 0.985, 0.995)
# U values and composition
chk("U 204.8 2UE %", 100*g("BE",2,20000,"U_mean"), 8.9, 9.0); chk("U 204.8 4UE %", 100*g("BE",4,10000,"U_mean"), 9.95, 10.0)
chk("U 409.6 %", 100*g("BE",2,40000,"U_mean"), 54.4, 55.1); chk("U 409.6 4UE %", 100*g("BE",4,20000,"U_mean"), 54.4, 55.1)
chk("U 819.2 %", 100*g("BE",4,40000,"U_mean"), 77.45, 77.55)
for u,l in [(2,40000),(4,20000),(4,40000)]:
    G = g("BE",u,l,"G_mean"); Sv = g("BE",u,l,"S_mean")
    chk(f"U ~ 1-S/G ue{u} lam{l} (diff %)", abs(100*g("BE",u,l,"U_mean") - 100*(1-Sv/G)), 0, 0.2)
chk("no discards at 204.8", g("BE",2,20000,"Dr_mean")+g("BE",4,10000,"Dr_mean"), 0, 0)
chk("Ud 409.6 % (~38)", 100*g("BE",2,40000,"Dr_mean"), 37.5, 39); chk("Ud 409.6 4UE % (~38)", 100*g("BE",4,20000,"Dr_mean"), 37.5, 39)
chk("Ud/U 409.6 (~70%)", g("BE",2,40000,"Dr_mean")/g("BE",2,40000,"U_mean")*100, 69.5, 70.6)
chk("Ud/U 409.6 4UE (~70%)", g("BE",4,20000,"Dr_mean")/g("BE",4,20000,"U_mean")*100, 69.5, 70.6)
chk("Ud 819.2 % (74)", 100*g("BE",4,40000,"Dr_mean"), 74.0, 74.5)
chk("Ud/U 819.2 (96%)", g("BE",4,40000,"Dr_mean")/g("BE",4,40000,"U_mean")*100, 95.5, 96.5)
# delays
chk("D 204.8 2UE", g("BE",2,20000,"D_mean"), 27.95, 28.05); chk("D 204.8 4UE", g("BE",4,10000,"D_mean"), 31.15, 31.25)
chk("D 409.6 2UE", g("BE",2,40000,"D_mean"), 93.0, 94.5); chk("D 409.6 4UE", g("BE",4,20000,"D_mean"), 93.0, 94.5)
chk("D 819.2", g("BE",4,40000,"D_mean"), 216.5, 217.5)
fl = lambda u,l: 0.5*600*(1-g("BE",u,l,"S_mean")/g("BE",u,l,"G_mean"))
chk("fluid 204.8 2UE", fl(2,20000), 26.75, 26.85); chk("fluid 204.8 4UE", fl(4,10000), 29.95, 30.05)
chk("fluid 409.6 (~164)", fl(2,40000), 162, 166); chk("fluid 409.6 4UE (~164)", fl(4,20000), 162, 166)
chk("2 orders: D819/unloaded", g("BE",4,40000,"D_mean")/g("BE",4,1000,"D_mean"), 100, 1000)
chk("per-UE overload ratio 819.2 (>4)", 409.6/(g("BE",4,40000,"S_mean")/2), 4, 5)
# n of users
chk("S 204.8 2UE 186.5", g("BE",2,20000,"S_mean"), 186.45, 186.55); chk("S 204.8 4UE 184.4", g("BE",4,10000,"S_mean"), 184.3, 184.4)
# ULL
ull = [S[k] for k in S if k[0]=="ULL"]
chk("ULL max U %", max(100*float(r["U_mean"]) for r in ull), 0, 0.06 + 1e-9)  # 1e-9: float rounding
chk("ULL discards", sum(float(r["Dr_mean"]) for r in ull), 0, 0)
chk("ULL min D", min(float(r["D_mean"]) for r in ull), 0.355, 0.365); chk("ULL max D", max(float(r["D_mean"]) for r in ull), 0.415, 0.425)
ullr = [r for r in load("y2","runs.csv") if r["type"]=="ULL"]
chk("ULL per-run max D 2UE", max(float(r["D"]) for r in ullr if r["ue"]=="2"), 0.975, 0.985)
chk("ULL per-run max D 4UE", max(float(r["D"]) for r in ullr if r["ue"]=="4"), 0.625, 0.635)
chk("ULL S 2UE", g("ULL",2,1000,"S_mean"), 10.225, 10.235); chk("ULL S 4UE", g("ULL",4,1000,"S_mean"), 20.465, 20.475)
# 4UE flow split seed 1
r = [x for x in load("y2","runs.csv") if x["type"]=="BE" and x["ue"]=="4" and x["lam"]=="40000" and x["seed"]=="1"][0]
print("    seed1 split:", r["per_flow_S"])
# buffer full never
bf = sum(sum(json.load(open(f))["buffer_full"].values()) for n in ("y2","o6_sat","y1_asym") for f in glob.glob(f"{B}/{n}/raw/*.drops.json"))
chk("buffer-full drops (all runs)", bf, 0, 0)
nruns = {n: len(glob.glob(f"{B}/{n}/raw/*.drops.json")) for n in ("y2","o6_sat","y1_asym")}
print("    runs:", nruns)
# TS 38.306 clause 4.1.2, OH = 0.18 for FR2 DL (BWP 1 at 28.2 GHz)
r306 = 1*6*1*(948/1024)*66*12/(1e-3/(14*2**2))*(1-0.18)/1e6
chk("TS38.306 estimate", r306, 201.5, 202.5)
chk("plateau/estimate %", 185/r306*100, 91.5, 92.5)
# asymmetric
vic=[]; att={}
for f in glob.glob(f"{B}/y1_asym/raw/*.txt"):
    lam = int(re.search(r"lam(\d+)", f).group(1))
    fl_ = [x for x in parse(f) if x["type"]=="BE"]
    v = [x for x in fl_ if x["Tx Packets"]==600][0]; a = [x for x in fl_ if x is not v][0]
    vic.append((8*v["Rx Bytes"]/0.6/1e6, v["Tx Packets"]-v["Rx Packets"], v["Mean delay"]))
    att.setdefault(lam, []).append((8*a["Rx Bytes"]/0.6/1e6, (a["Tx Packets"]-a["Rx Packets"])/a["Tx Packets"]*100, a["Mean delay"]))
    dr = json.load(open(f[:-4]+".drops.json"))["hol"]
    if dr: assert len(dr)==1, dr
chk("victim min S", min(v[0] for v in vic), 10.24, 10.24); chk("victim undelivered", max(v[1] for v in vic), 0, 0)
chk("victim D min", min(v[2] for v in vic), 0.9245, 0.9255); chk("victim D max", max(v[2] for v in vic), 0.9245, 0.9255)
for lam, L in att.items():
    print(f"    attacker lam{lam}: S={statistics.mean(x[0] for x in L):.2f} U={statistics.mean(x[1] for x in L):.2f} D={statistics.mean(x[2] for x in L):.2f}")
print(f"\n{ok} OK, {bad} FAIL")

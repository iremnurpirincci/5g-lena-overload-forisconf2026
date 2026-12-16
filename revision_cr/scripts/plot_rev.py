#!/usr/bin/env python3
"""Figures of the camera-ready version.
Figs. 1-3: aggregate BE metrics vs aggregate BE offered load for 2 and 4 UEs (results_v2/y2,
o6_sat: the original sweep, unchanged) and 8 UEs (revision_cr/results/e5_ue8).
Fig. 4: per-seed BE plateau (S at G = 409.6 Mbps, 2 UEs) for the baseline and the
revision configurations. Error bars: 95% CI of the mean over seeds (t distribution).
Usage: plot_rev.py <results_v2_dir> <revision_results_dir> <outdir>"""
import sys, statistics
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["pdf.fonttype"] = 42
matplotlib.rcParams["ps.fonttype"] = 42
import matplotlib.pyplot as plt

plt.rcParams.update({"font.size": 8, "axes.labelsize": 8, "legend.fontsize": 7.5,
                     "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
                     "font.family": "serif", "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
                     "savefig.bbox": "tight", "savefig.pad_inches": 0.02})
V2, REV, OUT = sys.argv[1:4]

runs = pd.concat([pd.read_csv(f"{V2}/y2/runs.csv"), pd.read_csv(f"{V2}/o6_sat/runs.csv")])
runs = runs.rename(columns={"Dr": "Ud"})
e5 = pd.read_csv(f"{REV}/e5_ue8/runs.csv")
allr = pd.concat([runs[["lam", "ue", "seed", "type", "G", "S", "U", "D", "Ud"]],
                  e5[["lam", "ue", "seed", "type", "G", "S", "U", "D", "Ud"]]])


def summ(df):
    out = []
    for (ue, lam), g in df.groupby(["ue", "lam"]):
        r = dict(ue=ue, lam=lam)
        n = len(g)
        tq = stats.t.ppf(0.975, n - 1)
        for m in ("G", "S", "U", "D", "Ud"):
            r[f"{m}_mean"] = g[m].mean()
            r[f"{m}_ci"] = tq * g[m].std(ddof=1) / n ** 0.5
        out.append(r)
    return pd.DataFrame(out)


be = summ(allr[allr.type == "BE"])
STY = {2: dict(marker="o", color="#1f77b4", ls="-", label="2 UEs (1 BE UE)"),
       4: dict(marker="s", color="#d62728", ls="--", label="4 UEs (2 BE UEs)", mfc="none"),
       8: dict(marker="^", color="#e69f00", ls="-.", label="8 UEs (4 BE UEs)", mfc="none")}
XT = [10, 20, 50, 100, 200, 400, 800]


def ax_setup(ax, ylabel):
    ax.set_xscale("log")
    ax.set_xticks(XT)
    ax.set_xticklabels([str(x) for x in XT])
    ax.minorticks_off()
    ax.set_xlabel("Aggregate BE offered load (Mbps)")
    ax.set_ylabel(ylabel)
    ax.grid(alpha=0.3)


def series(ax, data, m, scale=1.0):
    for ue, g in data.groupby("ue"):
        g = g.sort_values("G_mean")
        ax.errorbar(g["G_mean"], g[f"{m}_mean"] * scale, yerr=g[f"{m}_ci"] * scale, capsize=2.5,
                    ms=4, lw=1.1, zorder={2: 4, 4: 3, 8: 2}[ue], **STY[ue])


fig, ax = plt.subplots(figsize=(3.45, 2.3))
series(ax, be, "S")
ax.plot([10, 820], [10, 820], ls=":", color="gray", lw=1, label="Throughput = offered load")
ax.set_yscale("log"); ax.set_yticks(XT[:-1]); ax.set_yticklabels([str(x) for x in XT[:-1]])
ax_setup(ax, "Aggregate BE throughput (Mbps)")
ax.set_ylim(8, 500)
ax.legend(loc="upper left")
fig.savefig(f"{OUT}/throughput_be.pdf"); plt.close(fig)

fig, ax = plt.subplots(figsize=(3.45, 2.3))
series(ax, be, "U", 100)
for ue, g in be.groupby("ue"):
    g = g.sort_values("G_mean")
    ax.plot(g["G_mean"], g["Ud_mean"] * 100, ls=":", lw=1, marker=STY[ue]["marker"], ms=3,
            color=STY[ue]["color"], mfc="none")
ax.plot([], [], ls=":", color="gray", marker="o", ms=3, mfc="none", label="RLC-discarded part")
ax_setup(ax, "BE undelivered fraction (%)")
ax.legend(loc="upper left")
fig.savefig(f"{OUT}/undelivered_be.pdf"); plt.close(fig)

fig, ax = plt.subplots(figsize=(3.45, 2.3))
series(ax, be, "D")
ax.set_yscale("log")
ax_setup(ax, "BE mean delay (ms)")
ax.legend(loc="upper left")
fig.savefig(f"{OUT}/delay_be.pdf"); plt.close(fig)

# Fig. 4: per-seed plateau
cfgs = [("Baseline\n(≤4.2 m)", runs[(runs.ue == 2) & (runs.lam == 40000)], {2, 8}),
        ("Switch\noff", pd.read_csv(f"{REV}/e4_noswitch/runs.csv").query("ue == 2 and lam == 40000"), set()),
        ("100 m\nLOS", pd.read_csv(f"{REV}/e3_los100/runs.csv").query("lam == 40000"), None),
        ("100 m\nNLOS", pd.read_csv(f"{REV}/e3_nlos100/runs.csv").query("lam == 40000"), None),
        ("100 m NLOS\n+fading", pd.read_csv(f"{REV}/e3_nlos100_fad/runs.csv").query("lam == 40000"), None)]
fig, ax = plt.subplots(figsize=(3.45, 2.2))
for i, (lab, df, sw) in enumerate(cfgs):
    d = df[df.type == "BE"].sort_values("seed")
    xs = [i + (k - 4.5) * 0.045 for k in range(len(d))]
    col = ["#d62728" if (sw and s in sw) else "#1f77b4" for s in d.seed]
    ax.scatter(xs, d.S, s=16, c=col, edgecolors="white", linewidths=0.5, zorder=3)
    mu = d.S.mean(); ci = stats.t.ppf(0.975, len(d) - 1) * d.S.std(ddof=1) / len(d) ** 0.5
    ax.errorbar(i + 0.33, mu, yerr=ci, fmt="_", color="black", ms=8, capsize=2.5, lw=1, zorder=2)
ax.scatter([], [], s=16, c="#1f77b4", label="one seed")
ax.scatter([], [], s=16, c="#d62728", label="seed with ULL UE switched to BWP 1")
ax.errorbar([], [], yerr=[], fmt="_", color="black", label="mean ± 95% CI")
ax.set_xticks(range(len(cfgs)))
ax.set_xticklabels([c[0] for c in cfgs], fontsize=7)
ax.set_ylabel("BE throughput at 409.6 Mbps (Mbps)")
ax.set_ylim(0, 215)
ax.set_xlim(-0.5, len(cfgs) - 0.4)
ax.grid(alpha=0.3, axis="y")
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=6.5, frameon=False,
          handletextpad=0.3, columnspacing=0.8)
fig.savefig(f"{OUT}/plateau_seeds.pdf"); plt.close(fig)
print("ok")

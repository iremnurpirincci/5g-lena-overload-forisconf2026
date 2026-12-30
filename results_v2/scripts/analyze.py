#!/usr/bin/env python3
"""
Aggregates raw cttc-nr-demo outputs (results_v2/<name>/raw/*.txt + *.drops.json).

Per run and traffic type (BE: port 1235, ULL: port 1234), summing all flows of that type:
  S  = 8 * sum(RxBytes) / T_w                (Mbps, T_w = 0.6 s)          eq. (1)
  U  = sum(Tx - Rx) / sum(Tx)                 (undelivered fraction)       eq. (2)
  D  = sum(delaySum) / sum(Rx), delaySum_k = meanDelay_k * Rx_k   (ms)     eq. (3)
  Dr = RLC discards / sum(Tx)                 (discarded fraction)
  G  = 8 * sum(TxBytes) / T_w                 (offered load at the IP layer, Mbps)
Across seeds: mean, sample SD, and 95% CI half-width = t_{0.975,n-1} * SD / sqrt(n).

Usage: python3 analyze.py <name> [--seeds 1-3]
Writes <name>/runs.csv and <name>/summary[_tag].csv
"""
import csv, glob, json, os, re, statistics, sys
from scipy import stats

T_W = 0.6
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # results_v2/
FLOW = re.compile(r"Flow\s+\d+\s+\(([\d.]+):\d+\s*->\s*([\d.]+):(\d+)\)")
KV = re.compile(r"^\s*(Tx Packets|Tx Bytes|Rx Bytes|Mean delay|Rx Packets):\s*([-\d.eE+]+)")
TYPE = {1234: "ULL", 1235: "BE"}


def parse(path):
    flows, cur = [], None
    for line in open(path):
        m = FLOW.search(line)
        if m:
            cur = {"dst": m.group(2), "type": TYPE.get(int(m.group(3)), "OTHER")}
            flows.append(cur)
            continue
        m = KV.match(line)
        if m and cur is not None:
            cur[m.group(1)] = float(m.group(2))
    return flows


def per_run(name):
    rows = []
    for f in sorted(glob.glob(f"{BASE}/{name}/raw/*.txt")):
        tag = os.path.basename(f)[:-4]
        m = re.match(r"lam(\d+)_ue(\d+)_seed(\d+)", tag)
        lam, ue, seed = map(int, m.groups())
        dj = f"{BASE}/{name}/raw/{tag}.drops.json"
        drops = json.load(open(dj)) if os.path.exists(dj) else None
        flows = parse(f)
        for typ in ("BE", "ULL"):
            fl = [x for x in flows if x["type"] == typ]
            if not fl:
                continue
            tx = sum(x["Tx Packets"] for x in fl)
            rx = sum(x.get("Rx Packets", 0) for x in fl)
            dsum = sum(x.get("Mean delay", 0) * x.get("Rx Packets", 0) for x in fl)
            nd = None
            if drops is not None:
                nd = sum(v for k, v in drops["hol"].items() if k.startswith(typ)) + \
                     sum(v for k, v in drops["buffer_full"].items() if k.startswith(typ))
            rows.append(dict(lam=lam, ue=ue, seed=seed, type=typ, n_flows=len(fl), tx=tx, rx=rx,
                             G=8 * sum(x["Tx Bytes"] for x in fl) / T_W / 1e6,
                             S=8 * sum(x.get("Rx Bytes", 0) for x in fl) / T_W / 1e6,
                             U=(tx - rx) / tx, D=dsum / rx if rx else float("nan"),
                             drops=nd, Dr=(nd / tx) if nd is not None else float("nan"),
                             per_flow_S=";".join(f"{8*x.get('Rx Bytes',0)/T_W/1e6:.3f}" for x in fl)))
    return rows


def summarize(rows, seeds=None):
    groups = {}
    for r in rows:
        if seeds and r["seed"] not in seeds:
            continue
        groups.setdefault((r["type"], r["ue"], r["lam"]), []).append(r)
    out = []
    for (typ, ue, lam), g in sorted(groups.items()):
        n = len(g)
        row = dict(type=typ, ue=ue, lam=lam, n=n)
        tq = stats.t.ppf(0.975, n - 1) if n > 1 else float("nan")
        for m in ("G", "S", "U", "D", "Dr"):
            v = [x[m] for x in g]
            mu = statistics.mean(v)
            sd = statistics.stdev(v) if n > 1 else 0.0
            row[f"{m}_mean"], row[f"{m}_sd"], row[f"{m}_ci"] = mu, sd, tq * sd / n ** 0.5
            row[f"{m}_min"], row[f"{m}_max"] = min(v), max(v)
        out.append(row)
    return out


def write(path, rows):
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    name = sys.argv[1]
    seeds = None
    if "--seeds" in sys.argv:
        a, b = map(int, sys.argv[sys.argv.index("--seeds") + 1].split("-"))
        seeds = set(range(a, b + 1))
    rows = per_run(name)
    write(f"{BASE}/{name}/runs.csv", rows)
    s = summarize(rows, seeds)
    tag = f"_seeds{min(seeds)}-{max(seeds)}" if seeds else ""
    write(f"{BASE}/{name}/summary{tag}.csv", s)
    for r in s:
        print(f"{r['type']:3} ue={r['ue']} lam={r['lam']:5} n={r['n']:2} G={r['G_mean']:6.1f} "
              f"S={r['S_mean']:7.2f}±{r['S_ci']:.2f} U={100*r['U_mean']:6.2f}±{100*r['U_ci']:.2f}% "
              f"Dr={100*r['Dr_mean']:6.2f}% D={r['D_mean']:8.3f}±{r['D_ci']:.3f} ms "
              f"[D {r['D_min']:.2f}-{r['D_max']:.2f}]")

#!/usr/bin/env python3
"""Aggregates revision_cr/results/<exp>/raw/* with the metric definitions of the paper.

Per run and traffic class (BE: port 1235, ULL: port 1234), summed over the flows of that class:
  G  = 8 sum(TxBytes)/T_w,  S = 8 sum(RxBytes)/T_w                 (Mbps)   eq. (1)
  U  = sum(Tx-Rx)/sum(Tx)                                                    eq. (2)
  D  = sum(meanDelay_k * Rx_k)/sum(Rx)                              (ms)     eq. (3)
  Ud = RLC discards / sum(Tx)
T_w = simTime - 0.4 s (0.6 s by default, 3.0 s with --simTime=3400ms).
For experiments with --lambdaBeVictim the BE class is split into BEatk (even BE index, lambdaBe)
and BEvic (odd BE index, lambdaBeVictim); BE UEs get IPs 7.0.0.(2+nULL+i).
Across seeds: mean, sample SD, 95% CI half-width t_{0.975,n-1} SD/sqrt(n).
Usage: analyze_rev.py <results_dir> <exp> [<exp> ...]   -> <exp>/runs.csv, <exp>/summary.csv
"""
import csv, glob, json, os, re, statistics, sys
from scipy import stats

FLOW = re.compile(r"Flow\s+\d+\s+\(([\d.]+):\d+\s*->\s*([\d.]+):(\d+)\)")
KV = re.compile(r"^\s*(Tx Packets|Tx Bytes|Rx Bytes|Mean delay|Rx Packets):\s*([-\d.eE+]+)")


def parse(path):
    flows, cur = [], None
    for line in open(path):
        m = FLOW.search(line)
        if m:
            cur = {"dst": m.group(2), "port": int(m.group(3))}
            flows.append(cur)
            continue
        m = KV.match(line)
        if m and cur is not None:
            cur[m.group(1)] = float(m.group(2))
    return flows


def tw_of(args):
    for a in args:
        if a.startswith("--simTime="):
            v = a.split("=")[1]
            ms = float(v[:-2]) if v.endswith("ms") else float(v.rstrip("s")) * 1000
            return (ms - 400) / 1000
    return 0.6


def per_run(base, exp):
    meta = json.load(open(f"{base}/{exp}/experiment.json"))
    tw = tw_of(meta["args"])
    asym = any(a.startswith("--lambdaBeVictim") for a in meta["args"])
    rows = []
    for f in sorted(glob.glob(f"{base}/{exp}/raw/*.txt")):
        tag = os.path.basename(f)[:-4]
        lam, ue, seed = map(int, re.match(r"lam(\d+)_ue(\d+)_seed(\d+)", tag).groups())
        dj = f"{base}/{exp}/raw/{tag}.drops.json"
        if not os.path.exists(dj):
            continue
        drops = json.load(open(dj))
        flows = parse(f)
        null = ue - ue // 2  # ULL UEs: even grid index
        pos = {}
        pf = f + ".pos"
        if os.path.exists(pf):
            for line in open(pf).read().split("\n")[1:]:
                if line.strip():
                    parts = line.split()
                    pos[parts[1]] = (float(parts[5]), int(parts[6]) if len(parts) > 6 else None)
        rnti_of = {}  # rnti = order of attachment: ULL UEs first, then BE UEs (1-based)
        for fl in flows:
            last = int(fl["dst"].split(".")[-1])
            idx = last - 2
            fl["rnti"] = idx + 1
            if fl["port"] == 1234:
                fl["type"] = "ULL"
            else:
                fl["type"] = "BE"
                if asym:
                    fl["type"] = "BEatk" if (idx - null) % 2 == 0 else "BEvic"
            d2d, rnti = pos.get(fl["dst"], (float("nan"), None))
            fl["d2D"] = d2d
            fl["rnti_pos"] = rnti
        classes = ["BE", "ULL"] + (["BEatk", "BEvic"] if asym else [])
        for typ in classes:
            fl = [x for x in flows if x["type"] == typ or (typ == "BE" and x["type"].startswith("BE"))]
            if not fl:
                continue
            tx = sum(x["Tx Packets"] for x in fl)
            rx = sum(x.get("Rx Packets", 0) for x in fl)
            dsum = sum(x.get("Mean delay", 0) * x.get("Rx Packets", 0) for x in fl)
            # RLC discards are attributed to a class by the PDCP PDU size (as in results_v2);
            # within the BE class of the asymmetric runs, to the overloading UE (BEatk): the victim
            # cannot trigger the discard rule while its delay stays far below the PDB (checked).
            cls = "ULL" if typ == "ULL" else "BE"
            if all(x["rnti_pos"] is not None for x in fl):
                # exact per-UE attribution with the RNTIs written by nr-load-ext (.pos file)
                rn = {x["rnti_pos"] for x in fl}
                nd = sum(v for kind in ("hol", "buffer_full") for k, v in drops[kind].items()
                         if k.startswith(cls + "_") and int(k.split("_rnti")[1]) in rn)
            else:
                nd = sum(v for kind in ("hol", "buffer_full") for k, v in drops[kind].items()
                         if k.startswith(cls + "_"))
                if typ == "BEvic":
                    vd = dsum / rx if rx else 0.0
                    assert vd < 50.0, (f, vd)
                    nd = 0
            rows.append(dict(exp=exp, lam=lam, ue=ue, seed=seed, type=typ, Tw=tw, n_flows=len(fl),
                             tx=tx, rx=rx, G=8 * sum(x["Tx Bytes"] for x in fl) / tw / 1e6,
                             S=8 * sum(x.get("Rx Bytes", 0) for x in fl) / tw / 1e6,
                             U=(tx - rx) / tx, D=dsum / rx if rx else float("nan"),
                             drops=nd, Ud=nd / tx,
                             d2D=";".join(f"{x['d2D']:.2f}" for x in fl),
                             per_flow_S=";".join(f"{8*x.get('Rx Bytes',0)/tw/1e6:.3f}" for x in fl)))
    return rows


def summarize(rows):
    groups = {}
    for r in rows:
        groups.setdefault((r["exp"], r["type"], r["ue"], r["lam"]), []).append(r)
    out = []
    for (exp, typ, ue, lam), g in sorted(groups.items()):
        n = len(g)
        row = dict(exp=exp, type=typ, ue=ue, lam=lam, n=n)
        tq = stats.t.ppf(0.975, n - 1) if n > 1 else float("nan")
        for m in ("G", "S", "U", "D", "Ud"):
            v = [x[m] for x in g if x[m] == x[m]]  # D is undefined (NaN) when nothing is received
            row[f"{m}_n"] = len(v)
            n = len(v)
            tq = stats.t.ppf(0.975, n - 1) if n > 1 else float("nan")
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
    base = sys.argv[1]
    for exp in sys.argv[2:]:
        rows = per_run(base, exp)
        write(f"{base}/{exp}/runs.csv", rows)
        s = summarize(rows)
        write(f"{base}/{exp}/summary.csv", s)
        for r in s:
            print(f"{exp:15} {r['type']:5} ue={r['ue']} lam={r['lam']:5} n={r['n']:2} G={r['G_mean']:6.1f} "
                  f"S={r['S_mean']:7.2f}±{r['S_ci']:.2f} U={100*r['U_mean']:6.2f}±{100*r['U_ci']:.2f}% "
                  f"Ud={100*r['Ud_mean']:6.2f}% D={r['D_mean']:8.2f}±{r['D_ci']:.2f} ms "
                  f"[S {r['S_min']:.1f}-{r['S_max']:.1f}]")

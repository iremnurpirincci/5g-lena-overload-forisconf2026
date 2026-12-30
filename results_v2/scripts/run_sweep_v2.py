#!/usr/bin/env python3
"""
Stage-2 sweep for the ForisConf paper (results_v2).

Runs the UNMODIFIED 5G-LENA example cttc-nr-demo (ns-3.49 + nr v5.3) for every
(lambdaBe, ueNumPergNb, RngRun) combination and stores
  * the raw FlowMonitor text output of every run   -> raw/<tag>.txt
  * the number of RLC SDUs discarded by the RLC UM PDCP-discard rule, per RNTI and
    per traffic type, read from the NrRlcUm log      -> raw/<tag>.drops.json
The discard is detected from the log line
  "Tx HOL is higher than this packet can allow. RLC SDU discarded"
and attributed to the preceding DoTransmitPdcpPdu(this, rnti, lcid, size) call.
PDCP PDU size >= 1000 B -> BE (1280 B IP packet + 2 B PDCP header), else ULL.
Also counts "Tx Buffer is full" drops (should be 0, MaxTxBufferSize = 999999999 B).

Usage: python3 run_sweep_v2.py --name y2 --lams 1000,2500,... --ues 2,4 --seeds 1-10
"""
import argparse, itertools, json, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # results_v2/
# ns-3-dev next to this repository by default; override with the NS3_DIR environment variable
NS3 = os.environ.get("NS3_DIR", os.path.join(os.path.dirname(BASE), "ns-3-dev"))
BIN = NS3 + "/build/contrib/nr/examples/ns3.49-cttc-nr-demo-default"
FUNC_RE = re.compile(r"NrRlcUm:DoTransmitPdcpPdu\(0x[0-9a-f]+, (\d+), (\d+), (\d+)\)")


def seeds(s):
    if "-" in s:
        a, b = map(int, s.split("-"))
        return list(range(a, b + 1))
    return [int(x) for x in s.split(",")]


def run_one(args):
    lam, ue, seed, outdir, binary, extra = args
    tag = f"lam{lam}_ue{ue}_seed{seed}"
    if os.path.exists(f"{outdir}/raw/{tag}.drops.json"):
        return tag, "cached"
    env = dict(os.environ, NS_LOG="NrRlcUm=level_function|level_info")
    cmd = [binary, f"--lambdaBe={lam}", f"--ueNumPergNb={ue}", f"--RngRun={seed}",
           f"--simTag={tag}.txt", f"--outputDir={outdir}/raw/"] + extra
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, env=env)
    last = None
    drops = {"hol": {}, "buffer_full": {}}
    for line in p.stderr:
        m = FUNC_RE.search(line)
        if m:
            last = (int(m.group(1)), int(m.group(3)))
            continue
        kind = "hol" if "Tx HOL is higher" in line else ("buffer_full" if "Tx Buffer is full" in line else None)
        if kind and last:
            rnti, size = last
            typ = "BE" if size >= 1000 else "ULL"
            key = f"{typ}_rnti{rnti}"
            drops[kind][key] = drops[kind].get(key, 0) + 1
    rc = p.wait()
    drops["returncode"] = rc
    drops["cmd"] = " ".join(cmd)
    with open(f"{outdir}/raw/{tag}.drops.json", "w") as fh:
        json.dump(drops, fh, indent=1)
    return tag, rc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--lams", required=True)
    ap.add_argument("--ues", required=True)
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--binary", default=BIN)
    ap.add_argument("--extra", default="")
    ap.add_argument("--jobs", type=int, default=7)
    a = ap.parse_args()
    outdir = f"{BASE}/{a.name}"
    os.makedirs(outdir + "/raw", exist_ok=True)
    combos = [(l, u, s, outdir, a.binary, a.extra.split() if a.extra else [])
              for l, u, s in itertools.product([int(x) for x in a.lams.split(",")],
                                               [int(x) for x in a.ues.split(",")], seeds(a.seeds))]
    print(f"{len(combos)} runs -> {outdir}", flush=True)
    with ThreadPoolExecutor(a.jobs) as ex:
        for tag, rc in ex.map(run_one, combos):
            print(tag, rc, flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Runner for the camera-ready revision experiments (revision_cr).

Runs scratch/nr-load-ext (cttc-nr-demo + opt-in options; with default options it is
bit-identical to cttc-nr-demo, see README) for every (lambdaBe, ueNumPergNb, RngRun) of an
experiment and stores, exactly as results_v2/scripts/run_sweep_v2.py does,
  raw/<tag>.txt         FlowMonitor output of the example
  raw/<tag>.txt.pos     UE positions (type ip x y z d2D) at the end of the run
  raw/<tag>.drops.json  RLC discards per RNTI and traffic type, from the NrRlcUm log
Runs whose drops.json exists are skipped, so the script can be restarted at any time.

Usage: run_rev.py <experiment> [--jobs 4] [--bin PATH] [--out DIR] [--budget SECONDS]
"""
import argparse, itertools, json, os, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor, as_completed

FUNC_RE = re.compile(r"NrRlcUm:DoTransmitPdcpPdu\(0x[0-9a-f]+, (\d+), (\d+), (\d+)\)")

L4 = [5000, 10000, 20000, 40000]
EXPERIMENTS = {
    # E0: bit-exactness check of the Linux build against results_v2 (default options)
    "e0_repro":     dict(lams=[1000, 18000, 40000], ues=[2, 4], seeds=range(1, 11), args=[]),
    # E1: QoS flow type of the BE flow and measurement window
    "e1_ngbr_w06":  dict(lams=L4, ues=[2], seeds=range(1, 11), args=["--beQos=NGBR_VIDEO_TCP_DEFAULT"]),
    "e1_gbr_w30":   dict(lams=L4, ues=[2], seeds=range(1, 11), args=["--simTime=3400ms"]),
    "e1_ngbr_w30":  dict(lams=L4, ues=[2], seeds=range(1, 11),
                         args=["--beQos=NGBR_VIDEO_TCP_DEFAULT", "--simTime=3400ms"]),
    # E2: proportional-fair scheduler (NrMacSchedulerTdmaPF, default attributes)
    "e2_pf_sym":    dict(lams=L4, ues=[2, 4], seeds=range(1, 11), args=["--scheduler=PF"]),
    "e2_pf_asym":   dict(lams=[10000, 20000, 40000], ues=[4], seeds=range(1, 11),
                         args=["--scheduler=PF", "--lambdaBeVictim=1000"]),
    "e2_rr_asym":   dict(lams=[10000, 20000, 40000], ues=[4], seeds=range(1, 11),
                         args=["--lambdaBeVictim=1000"]),
    # E2b: asymmetric overload with heterogeneous channels (NLOS, 100 m, shadowing), RR/PF/MR;
    # lambdaBe = 100 is the reference (victim practically alone)
    **{f"e2b_{sc.lower()}_asym_nlos": dict(lams=[100, 10000, 40000], ues=[4], seeds=range(1, 11),
        args=[f"--scheduler={sc}", "--lambdaBeVictim=1000", "--ueOffsetX=100", "--condition=NLOS",
              "--shadowing=1"]) for sc in ("RR", "PF", "MR")},
    # E3: distance, channel condition, shadowing, time-varying fading (2 UEs, RR, GBR, 0.6 s)
    "e3_los100":    dict(lams=L4, ues=[2], seeds=range(1, 11),
                         args=["--ueOffsetX=100", "--condition=LOS", "--shadowing=1"]),
    "e3_nlos100":   dict(lams=L4, ues=[2], seeds=range(1, 11),
                         args=["--ueOffsetX=100", "--condition=NLOS", "--shadowing=1"]),
    "e3_nlos100_fad": dict(lams=L4, ues=[2], seeds=range(1, 11),
                         args=["--ueOffsetX=100", "--condition=NLOS", "--shadowing=1",
                               "--ueSpeed=3", "--chUpdateMs=10"]),
    # E4: ULL delay coupling (positions of all seeds; NR PHY traces for selected runs)
    "e4_ull_pos":   dict(lams=[1000, 40000], ues=[2], seeds=range(1, 11), args=[]),
    # E5: a third UE count (8 UEs = 4 BE UEs) at the same aggregate loads
    "e5_ue8":       dict(lams=[1250, 2500, 5000, 10000], ues=[8], seeds=range(1, 11), args=[]),
    # E4 control: same-cell primary-BWP switch disabled (hysteresis 1000 dB, default 3 dB)
    "e4_noswitch":  dict(lams=[1000, 20000, 40000], ues=[2, 4], seeds=range(1, 11),
                         args=["--ns3::NrUeRrc::BwpSwitchHysteresis=1000"]),
    "e4_ull_nobe":  dict(lams=[1], ues=[2], seeds=range(1, 11), args=[]),
}


def run_one(binary, outdir, lam, ue, seed, extra):
    tag = f"lam{lam}_ue{ue}_seed{seed}"
    if os.path.exists(f"{outdir}/raw/{tag}.drops.json"):
        return tag, "cached", 0.0
    t0 = time.time()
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
            key = f"{'BE' if size >= 1000 else 'ULL'}_rnti{rnti}"
            drops[kind][key] = drops[kind].get(key, 0) + 1
    rc = p.wait()
    drops["returncode"] = rc
    drops["cmd"] = " ".join(os.path.basename(c) if i == 0 else c for i, c in enumerate(cmd))
    if rc == 0:
        with open(f"{outdir}/raw/{tag}.drops.json", "w") as fh:
            json.dump(drops, fh, indent=1)
    return tag, rc, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exp")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--bin", default=os.path.expanduser("~/lx/build/scratch/ns3.49-nr-load-ext-default"))
    ap.add_argument("--out", default=os.path.expanduser("~/mnt/ns3-5g/revision_cr/results"))
    ap.add_argument("--budget", type=float, default=1e9, help="stop submitting after this many s")
    a = ap.parse_args()
    e = EXPERIMENTS[a.exp]
    outdir = f"{a.out}/{a.exp}"
    os.makedirs(outdir + "/raw", exist_ok=True)
    with open(f"{outdir}/experiment.json", "w") as fh:
        json.dump(dict(e, seeds=list(e["seeds"]), binary=os.path.basename(a.bin)), fh, indent=1)
    combos = [(l, u, s) for l, u, s in itertools.product(e["lams"], e["ues"], e["seeds"])]
    # longest (highest-load) runs first
    combos.sort(key=lambda c: -c[0] * c[1])
    t0 = time.time()
    done = pending = 0
    with ThreadPoolExecutor(a.jobs) as ex:
        futs = []
        for c in combos:
            if os.path.exists(f"{outdir}/raw/lam{c[0]}_ue{c[1]}_seed{c[2]}.drops.json"):
                done += 1
                continue
            futs.append(ex.submit(run_one, a.bin, outdir, c[0], c[1], c[2], e["args"]))
        for f in as_completed(futs):
            if f.cancelled():
                continue
            tag, rc, dt = f.result()
            print(tag, rc, f"{dt:.1f}s", flush=True)
            if time.time() - t0 > a.budget:
                for g in futs:
                    g.cancel()
    left = sum(not os.path.exists(f"{outdir}/raw/lam{l}_ue{u}_seed{s}.drops.json") for l, u, s in combos)
    print(f"{a.exp}: {len(combos) - left}/{len(combos)} done", flush=True)


if __name__ == "__main__":
    main()

# Reproducibility package — ForisConf December 2026, Paper 50

*Impact of Offered Load on Throughput, Undelivered Traffic and Delay in a 5G NR Cell Simulated with ns-3 5G-LENA* (camera-ready version)

This folder (`revision_cr/`) holds everything needed to reproduce the additional experiments of the camera-ready
version (Section III-D, Tables III and IV, Fig. 4) and the updated Figs. 1–3. The paper source is in `../paper/`. The original sweeps of the submitted
version (Table II, Figs. 1–3 for 2 and 4 UEs, asymmetric experiment) are in `../results_v2/` with their own README.

## Software

| Item | Version |
|---|---|
| ns-3 | ns-3.49 (`ns-3-dev`, tag ns-3.49) |
| 5G-LENA `nr` | v5.3 (tag v5.3, commit `54a4bfa`, no local changes) |
| Build profile | `default` (`./ns3 configure --build-profile=default --enable-modules=nr,flow-monitor`) |
| Eigen3 | 3.4.0 (ON, as in the macOS build) |
| Platforms | macOS / Apple clang 17.0.0 (original sweeps); Ubuntu 22.04 / GCC 11.4 and Ubuntu 24.04 / GCC 13.3 (revision) |
| Python | ≥ 3.10 with `scipy`, `pandas`, `matplotlib` (`requirements.txt`) |

Cross-platform check: re-running 50 of the macOS runs on Linux gave identical packet and byte counts in all 50;
47 output files are byte-identical, 3 differ in the 6th significant digit of one mean delay.

## Layout

```
revision_cr/
  README.md                 this file
  requirements.txt
  scripts/
    make_ext.py             generates scratch/nr-load-ext.cc from the unmodified cttc-nr-demo.cc
    nr-load-ext.cc          the generated program (for reference)
    run_rev.py              runner; defines every experiment (EXPERIMENTS dict)
    analyze_rev.py          eqs. (1)-(3) + RLC discards -> runs.csv, summary.csv (mean, SD, 95% CI)
    make_tables_rev.py      LaTeX rows of Tables III and IV
    plot_rev.py             Figs. 1-4
    check_bwp_switch.sh     RRC-log and PHY-trace evidence for the primary-BWP switch
  results/<experiment>/
    experiment.json         loads, UE counts, seeds and command-line options of the experiment
    raw/<tag>.txt           FlowMonitor output of the example (tag = lam<λBE>_ue<N>_seed<RngRun>)
    raw/<tag>.txt.pos       UE type, IP, position, 2D distance (and RNTI, where available) at the end of the run
    raw/<tag>.drops.json    RLC discards per RNTI and traffic class, counted from the NrRlcUm log
    runs.csv, summary.csv   processed data
  figures/                  PDF figures of the camera-ready version
  tables/                   generated LaTeX table rows
```

## The extended example (`nr-load-ext`)

`make_ext.py` copies `contrib/nr/examples/cttc-nr-demo.cc` and adds only command-line options. With default
options the program is the reference example (outputs equal, checked on the main and asymmetric sweeps).

| Option | Default | Meaning |
|---|---|---|
| `--lambdaBeVictim` | 0 | packets/s of BE UEs with odd index (0 = `lambdaBe`) |
| `--beQos` | `GBR_CONV_VOICE` | or `NGBR_VIDEO_TCP_DEFAULT` (5QI 9, PDB 300 ms; mapped to BWP 1) |
| `--scheduler` | `RR` | `RR`, `PF`, `MR` → `ns3::NrMacSchedulerTdma{RR,PF,MR}` |
| `--ueOffsetX` | 0 | shift of the 3 m × 3 m UE area along x (m); same random draws |
| `--condition` | `Default` | `Default`, `LOS`, `NLOS` (`NrChannelHelper::ConfigureFactories`) |
| `--shadowing` | false | `ShadowingEnabled` of the pathloss model |
| `--ueSpeed` | 0 | UE speed along +y (m/s), ConstantVelocity mobility (Doppler → time-varying fading) |
| `--chUpdateMs` | 0 | `ns3::ThreeGppChannelModel::UpdatePeriod` (ms) |
| `--appStart`, `--simTime` | 400 ms, 1000 ms | application start and simulation end |
| `--nrTraces` | false | `NrHelper::EnableTraces()` |

Any ns-3 attribute default can also be set, e.g. `--ns3::NrUeRrc::BwpSwitchHysteresis=1000` (experiment `e4_noswitch`).

## Build

```bash
cd ns-3-dev
python3 ../revision_cr/scripts/make_ext.py contrib/nr/examples/cttc-nr-demo.cc scratch/nr-load-ext.cc
./ns3 configure --build-profile=default --enable-modules=nr,flow-monitor --disable-tests --disable-examples
./ns3 build
# binary: build/scratch/ns3.49-nr-load-ext-default
```

## Experiments (all with RngRun 1–10)

| Name | What | Loads λBE (pkt/s) × UEs | Runs |
|---|---|---|---|
| `e1_ngbr_w06` | non-GBR BE flow, Tw = 0.6 s | {5k,10k,20k,40k} × 2 | 40 |
| `e1_gbr_w30` | GBR, `--simTime=3400ms` (Tw = 3 s) | same | 40 |
| `e1_ngbr_w30` | non-GBR, Tw = 3 s | same | 40 |
| `e2_pf_sym` | PF scheduler, symmetric | {5k,…,40k} × {2,4} | 80 |
| `e2_rr_asym` / `e2_pf_asym` | asymmetric (victim 1000 pkt/s), RR / PF, near gNB | {10k,20k,40k} × 4 | 30 + 30 |
| `e2b_{rr,pf,mr}_asym_nlos` | asymmetric, 100 m NLOS + shadowing, RR / PF / MR | {100,10k,40k} × 4 | 3 × 30 |
| `e3_los100` / `e3_nlos100` | 100 m, LOS / NLOS, shadowing | {5k,…,40k} × 2 | 40 + 40 |
| `e3_nlos100_fad` | 100 m NLOS, shadowing, 3 m/s, UpdatePeriod 10 ms | same | 40 |
| `e4_noswitch` | primary-BWP switch off (hysteresis 1000 dB) | {1000,20k,40k} × {2,4} | 60 |
| `e4_ull_pos` / `e4_ull_nobe` | default config, positions; λBE = 1 | {1000,40k} × 2; {1} × 2 | 20 + 10 |
| `e5_ue8` | 8 UEs (4 BE UEs) | {1250,2500,5000,10k} × 8 | 40 |

Total: 600 runs. `e2_rr_asym` and `e4_ull_pos` re-run configurations of the submitted version (cross-platform check).

## Reproduce

```bash
B=ns-3-dev/build/scratch/ns3.49-nr-load-ext-default
cd revision_cr
for e in e1_ngbr_w06 e1_gbr_w30 e1_ngbr_w30 e2_pf_sym e2_rr_asym e2_pf_asym \
         e2b_rr_asym_nlos e2b_pf_asym_nlos e2b_mr_asym_nlos e3_los100 e3_nlos100 e3_nlos100_fad \
         e4_noswitch e4_ull_pos e4_ull_nobe e5_ue8; do
  python3 scripts/run_rev.py $e --bin $B --out results --jobs 4      # skips finished runs
done
python3 scripts/analyze_rev.py results e1_ngbr_w06 e1_gbr_w30 ...    # -> runs.csv, summary.csv
python3 scripts/make_tables_rev.py ../results_v2 results tables      # -> table_ext_rows.tex, table_asym_rows.tex
python3 scripts/plot_rev.py ../results_v2 results figures            # -> Figs. 1-4
scripts/check_bwp_switch.sh $B                                       # RRC log + PHY trace evidence
```

`analyze_rev.py` and `plot_rev.py` expect `results_v2/{y2,o6_sat}/runs.csv` of the original sweep
(columns as written by `results_v2/scripts/analyze.py`).

## Metrics

Per run and traffic class (BE: UDP port 1235, ULL: port 1234), summed over the flows of the class:
S = 8 ΣRx bytes / Tw, U = Σ(Tx−Rx)/ΣTx, D̄ = Σ delaySum / ΣRx, G = 8 ΣTx bytes / Tw, Ud = RLC discards / ΣTx,
with Tw = simTime − 0.4 s. RLC discards are attributed to a class by PDCP PDU size (≥ 1000 B: BE), and per UE by
RNTI where the `.pos` file has the RNTI. Mean over seeds, sample SD, 95% CI = t(0.975, n−1)·SD/√n. D̄ is undefined
for runs with no received packet (max-rate victim starved); `summary.csv` reports the number of seeds used (`D_n`).

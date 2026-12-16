# results_v2 (12 Dec 2026)

All runs: ns-3.49 + 5G-LENA nr v5.3, build profile `default`, NS_LOG=NrRlcUm (function|info) to count RLC discards.

| Folder | What | Runs |
|---|---|---|
| `y2/` | Main sweep, unmodified `cttc-nr-demo`, lambdaBe {1000..40000} x UEs {2,4} x RngRun 1-10 | 120 |
| `o6_sat/` | Saturation points, 2 UEs, lambdaBe {12000,14000,16000,18000}, RngRun 1-10 | 40 |
| `y1_asym/` | Asymmetric attacker/victim, `scratch/nr-asym-attack.cc` (copy of cttc-nr-demo + `--lambdaBeVictim`), 4 UEs, attacker lambdaBe {10000,20000,40000}, victim 1000, RngRun 1-10 | 30 |

Each run: `raw/<tag>.txt` (FlowMonitor output of the example) and `raw/<tag>.drops.json` (RLC discard counts per RNTI/type).

Scripts (`scripts/`): `run_sweep_v2.py` (runner), `analyze.py` (eqs. 1-3, mean/SD/95% CI -> runs.csv, summary.csv),
`make_table.py` (Table rows), `plot_v2.py y2,o6_sat figs` (figures, fonttype 42), `crosscheck.py` (checks every number quoted in the paper).
Seeds 1-3 of `y2` reproduce `ns-3-dev/results/summary.csv` (the original 3-seed runs) exactly.

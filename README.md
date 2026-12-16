# Downlink overload in a 5G NR cell simulated with ns-3 5G-LENA

Scripts, raw simulator outputs and paper source for

> İ. N. Pirinççi and Y. Özen, "Impact of Offered Load on Throughput, Undelivered Traffic and Delay in a 5G NR Cell
> Simulated with ns-3 5G-LENA," *ForisConf December 2026 — International Conference on Free and Open Research in
> Interdisciplinary Studies*, Online, 15–16 December 2026.

All results were produced with **ns-3.49** and the **5G-LENA `nr` module v5.3** (unmodified). ns-3 and 5G-LENA are
not included; get them from <https://www.nsnam.org/> and <https://gitlab.com/cttc-lena/nr>.

## Contents

| Folder | What | Paper |
|---|---|---|
| [`results_v2/`](results_v2/) | Main sweep of the unmodified `cttc-nr-demo` (2 and 4 UEs, 120 runs), finer grid around saturation (40 runs), asymmetric experiment (`nr-asym-attack.cc`, 30 runs): raw outputs, RLC-discard counts, scripts | Table II, Figs. 1–3 |
| [`revision_cr/`](revision_cr/) | Additional experiments of the camera-ready version (600 runs): non-GBR QoS flow and 3 s window, PF/MR schedulers, 100 m LOS/NLOS/fading, BWP switch off, 8 UEs; generator of the extended example, runner, analysis, tables, figures | Sec. III-D, Tables III–IV, Figs. 1–4 |
| [`paper/`](paper/) | LaTeX source and figures of the camera-ready version | — |

Each folder has its own README with build and run instructions. Every run is stored as the FlowMonitor text output
of the example (`raw/<tag>.txt`), the RLC discard counts (`raw/<tag>.drops.json`) and, for the revision runs, the UE
positions (`raw/<tag>.txt.pos`). `runs.csv` and `summary.csv` hold the processed metrics (mean, SD and 95% CI over
ten seeds).

## Quick start

```bash
# ns-3.49 with nr v5.3 in ns-3-dev/contrib/nr
cd ns-3-dev
python3 ../revision_cr/scripts/make_ext.py contrib/nr/examples/cttc-nr-demo.cc scratch/nr-load-ext.cc
./ns3 configure --build-profile=default --enable-modules=nr,flow-monitor
./ns3 build
./build/scratch/ns3.49-nr-load-ext-default --lambdaBe=40000 --ueNumPergNb=2 --RngRun=1
```

With default options `nr-load-ext` behaves exactly like `cttc-nr-demo`; see
[`revision_cr/README.md`](revision_cr/README.md) for the added options and the experiment definitions.

## License

GPL-2.0-only (see `LICENSE`), the license of ns-3 and 5G-LENA, from whose example `cttc-nr-demo.cc` the simulation
programs are derived.

## Use of generative AI

Claude (Anthropic) was used to help write and run the scripts and to analyse the outputs; all results were produced by
ns-3 and 5G-LENA (see the declaration in the paper).

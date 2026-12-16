#!/usr/bin/env bash
# Evidence for Section IV-E (ULL delay coupling / two plateau values).
# 1) Count same-cell primary-BWP switches reported to the gNB (NrGnbRrc INFO log).
# 2) NR PHY traces (RxPacketTrace.txt): transport blocks per BWP and RNTI.
# Usage: check_bwp_switch.sh <path to ns3.49-nr-load-ext-default> [workdir]
set -e
B=$1; W=${2:-./bwp_check}; mkdir -p "$W"; cd "$W"
for ue in 2 4 8; do for s in $(seq 1 10); do
  lam=$((2500 / (ue / 2)))   # light BE load; the switch does not depend on it
  n=$(NS_LOG="NrGnbRrc=level_info" "$B" --lambdaBe=$lam --ueNumPergNb=$ue --RngRun=$s \
      --simTag=q.txt --outputDir=./ 2>&1 >/dev/null | grep -c "primary BWP switch" || true)
  echo "ues=$ue seed=$s primary-BWP switches=$n"
done; done
for s in 1 2; do for l in 1 40000; do
  d=trace_s${s}_l$l; mkdir -p $d
  (cd $d && "$B" --lambdaBe=$l --ueNumPergNb=2 --RngRun=$s --nrTraces=1 --simTag=o.txt --outputDir=./ >/dev/null 2>&1)
  echo "== seed $s lambdaBe $l: DL transport blocks per (bwpId, rnti)"
  awk -F'\t' 'NR>1 && $2=="DL" {c[$9" "$10]++} END {for (k in c) print "  bwp rnti", k, c[k]}' $d/RxPacketTrace.txt
done; done

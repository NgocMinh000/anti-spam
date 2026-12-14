#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
allowed=$(awk '/^Cpus_allowed_list:/ {print $2}' /proc/self/status)
core=${allowed%%[-,]*}
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1
exec nice -n 15 taskset -c "$core" artifacts/pretrained/env/bin/python pretrained/probe.py

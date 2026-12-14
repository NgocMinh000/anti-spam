#!/usr/bin/env bash
# One allowed logical CPU, low scheduling priority. Runs in WSL/Linux.
set -eu
cd "$(dirname "$0")"
umask 077
allowed=$(awk '/^Cpus_allowed_list:/ {print $2}' /proc/self/status)
core=${allowed%%[-,]*}
export UV_CONCURRENT_INSTALLS=1 RAYON_NUM_THREADS=1 PYTHONHASHSEED=0
uv_bin=$(command -v uv || printf '%s' "$HOME/.local/bin/uv")
cmd=(nice -n 15 taskset -c "$core" "$uv_bin" run --frozen python -m)
case "${1:-}" in
    test) exec "${cmd[@]}" unittest discover -s tests -v ;;
    check-demo) exec "${cmd[@]}" antispam.check_demo "${2:-artifacts/demo}" ;;
    check-pair) exec "${cmd[@]}" antispam.check_pair "${2:-artifacts/parallel-v2}" ;;
    *) exec "${cmd[@]}" antispam "$@" ;;
esac

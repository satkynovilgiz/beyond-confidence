#!/usr/bin/env bash
# Run on the GPU machine: pip install vllm, then this script.
set -euo pipefail
exec vllm serve "${1:-Qwen/Qwen3-4B}" --max-model-len 8192 --seed 20261227 --port 8000

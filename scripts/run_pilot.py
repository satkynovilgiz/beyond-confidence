"""Run the whole pilot on a GPU machine: start the model, smoke test, check, full run, report, zip.

    python scripts/run_pilot.py                      # Qwen3-4B
    python scripts/run_pilot.py --model phi4mini     # second model
    python scripts/run_pilot.py --smoke-only

Finished calls are saved. After an interruption, run the same command again.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = {"qwen3-4b": "pilot_vllm.yaml", "phi4mini": "pilot_vllm_phi4mini.yaml"}
# The plain tag "qwen3:4b" now points to the separate thinking-only model, so the original is named in full.
OLLAMA = {"qwen3-4b": "qwen3:4b-q4_K_M", "phi4mini": "phi4-mini"}


def up(url, proc, minutes, log):
    end = time.time() + 60 * minutes
    while time.time() < end:
        try:
            urllib.request.urlopen(url, timeout=5)
            return True
        except Exception:
            if proc.poll() is not None:
                break
            time.sleep(3)
    print(f"--- end of {log} ---\n" + Path(log).read_text(errors="replace")[-2500:])
    return False


def start_vllm(cfg, out):
    exe = Path(sys.executable).with_name("vllm")
    if not exe.exists():
        print("vLLM is not installed here.")
        return None
    try:
        import torch
        dtype = "auto" if torch.cuda.is_bf16_supported(including_emulation=False) else "half"
    except Exception:
        dtype = "auto"
    log = out / "server.log"
    p = subprocess.Popen([str(exe), "serve", cfg["provider"]["model"], "--dtype", dtype, "--max-model-len", "8192",
                          "--gpu-memory-utilization", "0.85", "--seed", "20261227", "--port", "8000"],
                         stdout=open(log, "w"), stderr=subprocess.STDOUT)
    print(f"Starting vLLM ({dtype}). The first start downloads the model, so it can take 5 to 15 minutes.", flush=True)
    if up("http://localhost:8000/health", p, 30, log):
        return p
    p.kill()
    return None


def start_ollama(name, cfg, out):
    """Slower, but it works on machines where vLLM does not start."""
    if not shutil.which("ollama"):
        print("Installing Ollama as a fallback.", flush=True)
        if subprocess.run("curl -fsSL https://ollama.com/install.sh | sh", shell=True).returncode:
            return None
    log = out / "ollama.log"
    p = subprocess.Popen(["ollama", "serve"], stdout=open(log, "w"), stderr=subprocess.STDOUT,
                         env={**os.environ, "OLLAMA_NUM_PARALLEL": "8", "OLLAMA_CONTEXT_LENGTH": "8192"})
    if not up("http://localhost:11434/api/version", p, 2, log) or subprocess.run(["ollama", "pull", OLLAMA[name]]).returncode:
        return None
    cfg["name"] += "-ollama"
    cfg["workers"] = 8
    cfg["provider"] = {"type": "openai_compatible", "base_url": "http://localhost:11434/v1", "model": OLLAMA[name],
                       **({"extra_body": {"reasoning_effort": "none"}} if name == "qwen3-4b" else {})}
    return p


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--model", choices=CONFIGS, default="qwen3-4b")
    a.add_argument("--out", default=str(ROOT / "runs"), help="folder for results, for example one on Google Drive")
    a.add_argument("--smoke-only", action="store_true")
    a.add_argument("--full-anyway", action="store_true", help="go on even if the smoke test fails a check")
    x = a.parse_args()
    out = Path(x.out)
    out.mkdir(parents=True, exist_ok=True)
    from recoverlab import analyze, runner
    from recoverlab.providers import ProviderError
    cfg = runner.load_config(ROOT / "configs" / CONFIGS[x.model])
    server = start_vllm(cfg, out) or start_ollama(x.model, cfg, out)
    if server is None:
        raise SystemExit("STOPPED: no model server could be started. Send the text above to be diagnosed.")
    try:
        smoke = out / f"smoke-{cfg['name']}"
        runner.run(cfg, smoke, limit_tasks=3)
        M = analyze.analyze(smoke)
        calls = [json.loads(line)["result"] for line in open(smoke / "calls.jsonl", encoding="utf-8")]
        print("\nFirst replies:", *[repr(c["text"][:160]) for c in calls[:4]], sep="\n  ")
        print("\nSMOKE TEST")
        for c in M["checks"]:
            print(f"  {'pass' if c['ok'] else 'FAIL'}  {c['check']}: {c['value']:.2f} (rule {c['rule']})")
        lat = sum(c["latency_s"] for c in calls) / len(calls)
        print(f"  Rough time for the full run: {lat * 20000 / cfg['workers'] / 3600:.1f} hours", flush=True)
        good = all(c["ok"] for c in M["checks"])
        if x.smoke_only or not (good or x.full_anyway):
            print("\nSMOKE TEST PASSED." if good else "\nSTOPPED before the full run because a check failed. Send this output to be diagnosed.")
            return
        full = out / cfg["name"]
        print("\nFULL RUN. Safe to interrupt: run the same command again to resume.", flush=True)
        runner.run(cfg, full)
        M = analyze.analyze(full)
        print((full / "report.md").read_text(encoding="utf-8"))
        z = shutil.make_archive(str(out / f"results-{cfg['name']}"), "zip", out, full.name)
        print(f"\nDONE. Send this file: {z}")
    except (runner.RunError, ProviderError) as e:
        print(f"\nSTOPPED: {e}\nSend this output to be diagnosed.")
        raise SystemExit(1) from None
    finally:
        server.terminate()


if __name__ == "__main__":
    main()

"""Run the pilot on a GPU machine: start the model, practice, smoke test, estimate and, if asked, the full study.

    python scripts/run_pilot.py                      # validate only: practice, smoke test, time estimate
    python scripts/run_pilot.py --full               # the same, then the full study
    python scripts/run_pilot.py --model qwen3-8b     # stronger model
    python scripts/run_pilot.py --model hosted       # no GPU: asks for an AI Gateway key, never stored

Finished calls are saved. After an interruption, run the same command again.
"""
import argparse
import getpass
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
CONFIGS = {"qwen3-4b": "pilot_vllm.yaml", "qwen3-8b": "pilot_vllm_qwen3_8b.yaml", "qwen3-14b": "pilot_vllm_qwen3_14b.yaml",
           "phi4mini": "pilot_vllm_phi4mini.yaml", "hosted": "pilot_hosted_qwen3_next.yaml", "hosted-plan": "pilot_hosted_qwen3_next_plan.yaml"}
# The plain tag "qwen3:4b" now points to the separate thinking-only model, so the original is named in full.
OLLAMA = {"qwen3-4b": "qwen3:4b-q4_K_M", "qwen3-8b": "qwen3:8b", "qwen3-14b": "qwen3:14b", "phi4mini": "phi4-mini"}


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
    try:
        n = max(1, torch.cuda.device_count())
    except Exception:
        n = 1
    print(f"Starting vLLM ({dtype}) on {n} GPU(s). The first start downloads the model, so it can take 5 to 15 minutes.", flush=True)
    procs = []
    for g in range(n):                                   # one copy of the model per GPU; the first one fills the download cache
        log = out / ("server.log" if g == 0 else f"server{g}.log")
        env = {**os.environ, "CUDA_VISIBLE_DEVICES": os.environ.get("CUDA_VISIBLE_DEVICES", ",".join(map(str, range(n)))).split(",")[g]}
        procs.append(subprocess.Popen([str(exe), "serve", cfg["provider"]["model"], "--dtype", dtype, "--max-model-len", "6144", "--max-num-seqs", "24",
                                       "--gpu-memory-utilization", "0.92", "--seed", "20261227", "--port", str(8000 + g)],
                                      stdout=open(log, "w"), stderr=subprocess.STDOUT, start_new_session=True, env=env))
        if not up(f"http://localhost:{8000 + g}/health", procs[g], 30, log):
            procs.pop().kill()
            break
    if not procs:
        return None
    os.environ["RECOVERLAB_EXTRA_PORTS"] = ",".join(str(8000 + g) for g in range(1, len(procs)))
    cfg["workers"] *= len(procs)
    print(f"{len(procs)} model server(s) ready.", flush=True)
    return procs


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
                       **({"extra_body": {"reasoning_effort": "none"}} if name.startswith("qwen3") else {})}
    return p


def record_environment(path):
    """What was run, on what. Kept with the results."""
    cmds = ("git rev-parse HEAD", "git status --short", "nvidia-smi", f"{sys.executable} --version",
            f"{sys.executable} -m pip freeze || uv pip freeze --python {sys.executable}")
    path.write_text("".join(f"$ {c}\n" + subprocess.run(c, shell=True, capture_output=True, text=True, cwd=ROOT).stdout + "\n" for c in cmds), encoding="utf-8")


def main():
    sys.stdout.reconfigure(errors="replace")            # older Windows terminals lack some characters
    a = argparse.ArgumentParser()
    a.add_argument("--model", choices=CONFIGS, default="qwen3-4b")
    a.add_argument("--out", default=str(ROOT / "runs"), help="folder for results, for example one on Google Drive")
    a.add_argument("--full", action="store_true", help="go on to the full study if every check passes")
    a.add_argument("--server-running", action="store_true", help="use the model server that already runs on port 8000")
    x = a.parse_args()
    out = Path(x.out)
    out.mkdir(parents=True, exist_ok=True)
    from recoverlab import analyze, runner
    from recoverlab.providers import ProviderError
    cfg = runner.load_config(ROOT / "configs" / CONFIGS[x.model])
    server, key = None, cfg["provider"].get("api_key_env")
    if key:
        if not os.environ.get(key):
            os.environ[key] = getpass.getpass("Paste your AI Gateway key (it stays hidden), then press Enter: ").strip()
    elif not x.server_running:
        server = start_vllm(cfg, out) or start_ollama(x.model, cfg, out)
    if server is None and not key and not x.server_running:
        raise SystemExit("STOPPED: no model server could be started. Send the text above to be diagnosed.")
    try:
        record_environment(out / f"environment-{cfg['name']}.txt")
        if not runner.practice(cfg, out / f"practice-{cfg['name']}")["passed"]:
            print("\nSTOPPED: this model does not pass on fault-free tasks. Try a stronger one, for example --model qwen3-8b.")
            return
        smoke, t0 = out / f"smoke-{cfg['name']}", time.time()
        runner.run(cfg, smoke, limit_tasks=3)
        hours_smoke, M = (time.time() - t0) / 3600, analyze.analyze(smoke)
        print("\nSMOKE TEST")
        for c in M["checks"]:
            print(f"  {'pass' if c['ok'] else 'FAIL'}  {c['check']}: {c['value']:.2f} (rule {c['rule']})")
        n_f, runs_full = M["run"]["n_failures_studied"], cfg["tasks_per_domain"] * len(cfg["domains"]) * 5
        first = sum(1 for _ in open(smoke / "runs.jsonl", encoding="utf-8"))
        base = sum(json.loads(line)["calls"] for line in open(smoke / "runs.jsonl", encoding="utf-8"))
        calls = base / first * runs_full + (M["run"]["calls"] - base) / max(1, n_f) * cfg["max_failures_per_domain"] * len(cfg["domains"])
        k = calls / M["run"]["calls"]
        print(f"\nESTIMATE FOR THE FULL STUDY: at most about {calls:,.0f} calls and {k * M['run']['tokens'] / 1e6:.0f}M tokens"
              + (f", {k * hours_smoke:.1f} hours at the speed just measured." if hours_smoke > .005 else ".")
              + " Limits: " + f"{cfg['limits']['max_calls']:,} calls, {cfg['limits']['max_total_tokens'] / 1e6:.0f}M tokens.", flush=True)
        if not all(c["ok"] for c in M["checks"]):
            print("\nSTOPPED before the full study because a check failed. Send this output to be diagnosed.")
            return
        if not x.full:
            print("\nVALIDATION PASSED. The full study has not been started. Add --full to start it.")
            return
        full = out / cfg["name"]
        print("\nFULL RUN. Safe to interrupt: run the same command again to resume.", flush=True)
        # Halfway report on the first failures of the random draw, so that a lost session still leaves a result in the log.
        half = {**cfg, "max_failures_per_domain": cfg["max_failures_per_domain"] // 2}
        first = out / f"{cfg['name']}-interim-half"
        if not (full / "calls.jsonl").exists():
            runner.run(half, first)
            analyze.analyze(first)
            print("INTERIM RESULT, half of the planned failures\n" + (first / "report.md").read_text(encoding="utf-8"), flush=True)
            full.mkdir(parents=True, exist_ok=True)
            shutil.copy(first / "calls.jsonl", full)
            shutil.make_archive(str(out / f"interim-{cfg['name']}"), "zip", out, first.name)
        runner.run(cfg, full)
        M = analyze.analyze(full)
        print((full / "report.md").read_text(encoding="utf-8"))
        for extra in (f"environment-{cfg['name']}.txt", "server.log"):
            if (out / extra).exists():
                shutil.copy(out / extra, full)
        z = shutil.make_archive(str(out / f"results-{cfg['name']}"), "zip", out, full.name)
        print(f"\nDONE. Send this file: {z}")
    except (runner.RunError, ProviderError) as e:
        print(f"\nSTOPPED: {e}\nSend this output to be diagnosed.")
        raise SystemExit(1) from None
    finally:
        for p in server if isinstance(server, list) else [server] if server else []:
            p.terminate()


if __name__ == "__main__":
    main()

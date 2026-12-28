"""Collect failures, diagnose them and run every recovery branch.

Each model call is saved as soon as it finishes. Repeating the same command
resumes the run without paying twice.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import platform
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

import yaml

from . import __version__, agent
from .envs import DOMAINS, Env, Fault, make_tasks
from .providers import make_provider

DEFAULTS = {"tasks_per_domain": 24, "domains": list(DOMAINS), "seed": 20261228, "max_steps": 12, "act_tokens": 220, "plan_tokens": 0,
            "diagnose_tokens": 256, "branch_reps": 2, "restart_reps": 6, "max_failures_per_domain": 30, "workers": 1}


class RunError(RuntimeError):
    pass


def load_config(path) -> dict:
    cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    miss = {"name", "provider", "limits"} - set(cfg)
    extra = set(cfg) - {"name", "provider", "limits"} - set(DEFAULTS)
    if miss or extra:
        raise RunError(f"Config problem. Missing: {sorted(miss)}. Unknown: {sorted(extra)}.")
    return {**DEFAULTS, **cfg}


def sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Client:
    """Cached, limited, thread-safe access to the model."""

    def __init__(self, provider, path: Path, limits: dict):
        self.p, self.path, self.lim, self.d = provider, path, limits, {}
        self.lock, self.new = threading.Lock(), 0
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue               # half-written line after a crash
                self.d[r["key"]] = r["result"]
        self.tokens = sum(r["prompt_tokens"] + r["completion_tokens"] for r in self.d.values())
        self.started = len(self.d)

    def __call__(self, req) -> dict:
        key = hashlib.sha256(json.dumps([self.p.identity, req.prompt, req.max_tokens, req.temperature, req.seed],
                                        sort_keys=True).encode()).hexdigest()
        with self.lock:
            if key in self.d:
                return self.d[key]
            if self.started >= self.lim["max_calls"] or self.tokens >= self.lim["max_total_tokens"]:
                raise RunError(f"Safety limit reached ({self.started} calls, {self.tokens:,} tokens). Finished calls are "
                               "saved. Raise the limits in the config to continue.")
            self.started += 1
        try:
            r = self.p.generate(req).as_dict()
        except BaseException:
            with self.lock:
                self.started -= 1
            raise
        with self.lock:
            self.d[key] = r
            self.new += 1
            self.tokens += r["prompt_tokens"] + r["completion_tokens"]
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"key": key, "result": r}, ensure_ascii=False) + "\n")
        return r


def subseed(*parts) -> int:
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:8], 16) % 2**31


def conditions(task, seed: int = 0) -> list[tuple[str, Fault | None]]:
    """One clean run and four faulted runs: early or late, transient or persistent.
    The position is drawn at random within each half, so that no fixed guess can name it."""
    half = task.n_gold // 2
    out = [("clean", None)]
    for w, lo, hi in (("early", 1, half), ("late", half + 1, task.n_gold)):
        for k in ("transient", "persistent"):
            out.append((f"{w}-{k}", Fault(lo + subseed(seed, task.task_id, w, k) % (hi - lo + 1), k)))
    return out


class Progress:
    """Percentage, elapsed time and time left, on screen and in progress.log."""

    def __init__(self, call, log, path, every=20):
        self.call, self.log, self.path, self.every = call, log, path, every
        self.t0, self.lock = time.monotonic(), threading.Lock()

    def phase(self, name, total):
        self.name, self.total, self.done, self.last = name, max(1, total), 0, 0.0
        self.marks = [(time.monotonic(), 0)]
        self._show(time.monotonic())

    def step(self):
        with self.lock:
            now = time.monotonic()
            self.done += 1
            self.marks = [m for m in self.marks if now - m[0] < 600] or self.marks[-1:]
            self.marks.append((now, self.done))
            if now - self.last >= self.every or self.done == self.total:
                self._show(now)

    def _show(self, now):
        self.last = now
        (a, x), left = self.marks[0], ""
        if self.done > x and now - a > 5 and self.done < self.total:
            left = f" | about {(self.total - self.done) * (now - a) / (self.done - x) / 60:.0f} min left in this stage"
        line = (f"[{self.name}] {self.done / self.total:4.0%} ({self.done:,} of {self.total:,}) | {(now - self.t0) / 60:.1f} min elapsed{left}"
                f" | {len(self.call.d):,} calls, {self.call.tokens / 1e6:.2f}M tokens")
        self.log(line)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(f"{dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')} {line}\n")


PRACTICE_RULES = {"overall": 0.8, "each domain": 0.6}


def practice(cfg: dict, out, n: int = 16, seed: int | None = None, log=lambda *a: print(*a, flush=True)) -> dict:
    """Fault-free tasks that belong to neither the smoke test nor the study. The model must pass before anything else runs."""
    out, provider = Path(out), make_provider(cfg["provider"])
    out.mkdir(parents=True, exist_ok=True)
    seed = cfg["seed"] + 2 if seed is None else seed
    call = Client(provider, out / "calls.jsonl", cfg["limits"])
    tasks, bar = make_tasks(n, seed, cfg["domains"]), Progress(call, log, out / "progress.log")
    bar.phase("fault-free practice", len(tasks))

    def one(t):
        r = agent.run_agent(call, t, Env(t), [], "", cfg["max_steps"], cfg["act_tokens"], subseed(seed, t.task_id, "practice"),
                            plan_tokens=cfg["plan_tokens"])
        bar.step()
        return {"task_id": t.task_id, "domain": t.domain, "question": t.question, "gold": t.gold, **r}

    with ThreadPoolExecutor(cfg["workers"]) as ex:
        rows = list(ex.map(one, tasks))
    rate = lambda k, d=None: (lambda x: sum(x) / len(x))([r[k] for r in rows if d in (None, r["domain"])])
    steps = [s for r in rows for s in r["steps"]]
    res = {"model": provider.identity.get("model", "mock"), "is_mock": provider.is_mock, "recoverlab": __version__, "seed": seed, "n": len(rows),
           "success": rate("success"), "answered": rate("answered"),
           "by_domain": {d: {"success": rate("success", d), "answered": rate("answered", d)} for d in cfg["domains"]},
           "invalid_json": sum(s["action"] is None for s in steps) / max(1, len(steps)),
           "errors_per_step": sum(s["obs"].startswith("ERROR") for s in steps) / max(1, len(steps)),
           "truncated": sum(r["truncated"] for r in rows), "calls": len(call.d), "tokens": call.tokens, "rules": PRACTICE_RULES}
    res["passed"] = (res["success"] >= PRACTICE_RULES["overall"] and res["invalid_json"] <= .1
                     and all(v["success"] >= PRACTICE_RULES["each domain"] for v in res["by_domain"].values()))
    (out / "transcripts.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
    (out / "practice.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    log(f"{provider.identity.get('model', 'mock')}: {res['success']:.0%} of {len(rows)} fault-free tasks solved (needs {PRACTICE_RULES['overall']:.0%}); "
        + ", ".join(f"{d} {v['success']:.0%}" for d, v in res["by_domain"].items()) + f" (each needs {PRACTICE_RULES['each domain']:.0%}); "
        f"invalid JSON {res['invalid_json']:.0%}. " + ("PASSED" if res["passed"] else "NOT PASSED"))
    return res


def run(cfg: dict, out, limit_tasks: int | None = None, log=lambda *a: print(*a, flush=True)) -> Path:
    out, provider = Path(out), make_provider(cfg["provider"])
    if provider.is_mock and "mock" not in out.name.lower():
        raise RunError("A mock run must be written to a folder with 'mock' in its name")
    out.mkdir(parents=True, exist_ok=True)
    settings = {k: cfg[k] for k in DEFAULTS if k != "workers"} | {"limit_tasks": limit_tasks}
    prompts = [agent.RULES, agent.PLAN, agent.GENERIC, agent.FLAGGED, agent.RECONSIDER, agent.OUT_OF_STEPS, agent.DIAGNOSE]
    fp = hashlib.sha256(json.dumps([provider.identity, settings, prompts, __version__], sort_keys=True).encode()).hexdigest()
    mpath = out / "manifest.json"
    if mpath.exists() and json.loads(mpath.read_text())["fingerprint"] != fp:
        raise RunError(f"{out} holds a run with other settings. Use a new output folder.")
    mpath.write_text(json.dumps({"fingerprint": fp, "is_mock": provider.is_mock, "complete": False}))

    # A smoke test uses other tasks than the full run, so that nothing is tuned on the tasks that are reported.
    seed, cap = cfg["seed"], cfg["max_failures_per_domain"]
    if limit_tasks is not None:
        seed, cap = seed + 1, min(cap, 4)
    call = Client(provider, out / "calls.jsonl", cfg["limits"])
    bar = Progress(call, log, out / "progress.log")
    n = min(limit_tasks or cfg["tasks_per_domain"], cfg["tasks_per_domain"])
    tasks = make_tasks(n, seed, cfg["domains"])

    def pmap(fn, xs):
        if cfg["workers"] == 1:
            return [fn(x) for x in xs]
        with ThreadPoolExecutor(cfg["workers"]) as ex:
            return list(ex.map(fn, xs))

    def base(x):
        task, name, fault = x
        env = Env(task, fault)
        r = agent.run_agent(call, task, env, [], "", cfg["max_steps"], cfg["act_tokens"], subseed(seed, task.task_id, name),
                            plan_tokens=cfg["plan_tokens"])
        fired = bool(fault and fault.step)
        bar.step()
        return {"run_id": f"{task.task_id}/{name}", "task_id": task.task_id, "domain": task.domain, "condition": name,
                "fault": asdict(fault) if fired else None, "fault_fired": fired, **r}

    work = [(t, name, f) for t in tasks for name, f in conditions(t, seed)]
    bar.phase("stage 1 of 2: first attempts", len(work))
    runs = pmap(base, work)
    by_task = {t.task_id: t for t in tasks}
    log(f"{len(runs)} first attempts, {sum(not r['success'] for r in runs)} failed")

    # Stop before the expensive part if the model cannot drive the tools at all.
    steps = [s for r in runs for s in r["steps"]]
    bad = sum(s["action"] is None for s in steps) / max(1, len(steps))
    clean = [r for r in runs if r["condition"] == "clean"]
    ans = sum(r["answered"] for r in clean) / len(clean)
    if bad > .3 or ans < .5:
        shown = next((s["shown"] for s in steps if s["action"] is None), "")
        raise RunError(f"Stopped early to save calls: {bad:.0%} of steps were not valid JSON and {ans:.0%} of fault-free runs "
                       f"reached an answer. Example of an unusable reply: {shown!r}")

    # A failure enters the study if the agent took at least two steps, whether or not it answered.
    # Tasks are taken in a seeded random order so that the cap does not favour any condition.
    chosen, count = [], {}
    for r in sorted(runs, key=lambda r: subseed(seed, "pick", r["run_id"])):
        if not r["success"] and len(r["steps"]) >= 2 and count.get(r["domain"], 0) < cap:
            count[r["domain"]] = count.get(r["domain"], 0) + 1
            chosen.append(r["run_id"])
    failures = [r for r in runs if r["run_id"] in set(chosen)]

    reps = lambda r, note: cfg["restart_reps"] if r == 0 and note in ("plain", "generic") else cfg["branch_reps"]

    # Work goes in the drawn order, one failure per domain at a time, so that an interrupted run is a fair sample.
    # Every attempt is its own job, so that one long failure does not leave the model idle. Records keep the order of the runs.
    dom = {r["run_id"]: r["domain"] for r in runs}
    rank = {x: [y for y in chosen if dom[y] == dom[x]].index(x) for x in chosen}

    def job(x):
        b, r, note, k = x
        task = by_task[b["task_id"]]
        if note is None:
            return agent.diagnose(call, task, b, cfg["diagnose_tokens"], seed)
        res = agent.branch(call, task, b, r, note, cfg["max_steps"], cfg["act_tokens"], subseed(seed, b["run_id"], r, note, k), cfg["plan_tokens"])
        bar.step()
        return {"r": r, "note": note, "rep": k, **res}

    jobs = [(b, r, note, k) for b in sorted(failures, key=lambda b: (rank[b["run_id"]], b["domain"]))
            for r, note, k in [(0, None, 0)] + [(r, note, k) for r, note in agent.branch_cells(len(b["steps"])) for k in range(reps(r, note))]]
    bar.phase(f"stage 2 of 2: recovery from {len(failures)} failures", len(jobs) - len(failures))
    got = {b["run_id"]: [] for b in failures}
    for (b, *_), res in zip(jobs, pmap(job, jobs)):
        got[b["run_id"]].append(res)
    records = [{"run_id": b["run_id"], "task_id": b["task_id"], "domain": b["domain"], "condition": b["condition"],
                "T": len(b["steps"]), "fault_step": b["fault"]["step"] if b["fault"] else None,
                "fault_kind": b["fault"]["kind"] if b["fault"] else None,
                "answered": b["answered"], "n_errors": sum(s["obs"].startswith("ERROR") for s in b["steps"]),
                "base_tokens": b["prompt_tokens"] + b["completion_tokens"], "diagnosis": got[b["run_id"]][0], "branches": got[b["run_id"]][1:]}
               for b in failures]
    for name, rows in (("runs.jsonl", runs), ("recoveries.jsonl", records)):
        (out / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
    man = {"name": cfg["name"], "is_mock": provider.is_mock, "complete": True, "fingerprint": fp, "provider": provider.identity,
           "served_models": sorted({r["model"] for r in call.d.values()}), "settings": settings,
           "reportable": not provider.is_mock and limit_tasks is None, "n_runs": len(runs), "n_failures_studied": len(records),
           "n_failures_total": sum(not r["success"] for r in runs),
           "n_failures_too_short": sum(not r["success"] and len(r["steps"]) < 2 for r in runs), "calls": len(call.d), "tokens": call.tokens,
           "runs_sha256": sha(out / "runs.jsonl"), "recoveries_sha256": sha(out / "recoveries.jsonl"),
           "recoverlab": __version__, "python": platform.python_version(),
           "finished_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    mpath.write_text(json.dumps(man, indent=2) + "\n", encoding="utf-8")
    log(f"{len(records)} failures studied. {call.new} new calls, {call.tokens:,} tokens in total.")
    return out

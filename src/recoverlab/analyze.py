"""Turn a finished run into metrics.json and report.md."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import policies as P
from .runner import sha

LAM_MAIN = 0.02                       # value of 1,000 tokens, as a share of one solved task
LAMBDAS = (0.0, 0.005, 0.01, 0.02, 0.05, 0.1)
ACCS = (0.0, 0.25, 0.5, 0.75, 1.0)


def load(run) -> tuple[dict, list, list]:
    run = Path(run)
    man = json.loads((run / "manifest.json").read_text())
    if not man.get("complete"):
        raise ValueError("The run is not finished. Repeat the run command to resume it.")
    for f in ("runs", "recoveries"):
        if sha(run / f"{f}.jsonl") != man[f"{f}_sha256"]:
            raise ValueError(f"{f}.jsonl was changed after the run")
    rd = lambda f: [json.loads(x) for x in (run / f).read_text(encoding="utf-8").splitlines()]
    return man, rd("runs.jsonl"), rd("recoveries.jsonl")


def boot(values, clusters, n=2000, seed=0) -> list:
    """Mean with a 95% interval from resampling tasks."""
    v = np.asarray(values, float)
    if not len(v):
        return [None, None, None]
    ids, inv = np.unique(clusters, return_inverse=True)
    s, c = np.bincount(inv, v), np.bincount(inv)
    pick = np.random.default_rng(seed).integers(0, len(ids), (n, len(ids)))
    b = s[pick].sum(1) / c[pick].sum(1)
    return [float(v.mean()), float(np.quantile(b, .025)), float(np.quantile(b, .975))]


def dose_response(tabs, lam, accs=ACCS) -> list[dict]:
    """Recovery when a locator of known accuracy names the step. Uses injected faults only.
    A wrong guess is spread evenly over the other steps, and the real diagnosis price is charged."""
    inj = [t for t in tabs if t.rec["fault_step"]]
    rows, cl = [], [t.rec["task_id"] for t in inj]
    if not inj:
        return rows
    u = lambda s, c: s - lam * c / 1000
    base = [u(*t.out((0, "plain"))) for t in inj]
    for a in accs:
        S, C, U = [], [], []
        for t in inj:
            k = t.rec["fault_step"]
            w = {j: (a if j == k else (1 - a) / (t.T - 1)) for j in range(1, t.T + 1)}
            o = {j: t.out((j - 1, "flagged")) for j in w}
            S.append(sum(w[j] * o[j][0] for j in w))
            C.append(sum(w[j] * o[j][1] for j in w) + t.d)
            U.append(u(S[-1], C[-1]))
        rows.append({"accuracy": a, "success": boot(S, cl), "tokens": float(np.mean(C)),
                     "utility_minus_restart": boot(np.subtract(U, base), cl)})
    return rows


def break_even(rows) -> float | None:
    """Accuracy at which the measured line crosses zero. None if it never does."""
    x = [r["accuracy"] for r in rows]
    y = [r["utility_minus_restart"][0] for r in rows]
    for i in range(len(x) - 1):
        if y[i] < 0 <= y[i + 1]:
            return x[i] - y[i] * (x[i + 1] - x[i]) / (y[i + 1] - y[i])
    return 0.0 if y and y[0] >= 0 else None


def depth_curve(tabs) -> dict:
    """Success by where the run resumes relative to the injected fault, with and without a pointer."""
    out = {}
    for t in tabs:
        k = t.rec["fault_step"]
        if not k:
            continue
        for (r, note), v in t.cells.items():
            if note in ("plain", "flagged"):
                pos = "fault removed" if r < k else "fault kept"
                pos = "just before fault" if r == k - 1 else pos
                out.setdefault((t.rec["fault_kind"], pos, note), []).append((v[:, 0].mean(), t.rec["task_id"]))
    return {" | ".join(k): boot([x[0] for x in v], [x[1] for x in v]) + [len(v)] for k, v in sorted(out.items())}


def summarise(ev, lam) -> dict:
    tabs, res = ev["tabs"], {}
    for name, d in ev["policies"].items():
        idx = sorted(d)
        cl = [tabs[i].rec["task_id"] for i in idx]
        s, c, paid = (np.array([d[i][j] for i in idx]) for j in range(3))
        ref = ev["policies"]["restart"]
        du = (s - lam * c / 1000) - np.array([ref[i][0] - lam * ref[i][1] / 1000 for i in idx])
        row = {"n": len(idx), "success": boot(s, cl), "tokens": float(c.mean()), "diagnosed": float(paid.mean()),
               "utility": boot(s - lam * c / 1000, cl), "utility_minus_restart": boot(du, cl)}
        if name not in ("stop", "best_action_split"):
            m = np.array([P.restart_at_cost(tabs[i], d[i][1]) for i in idx])
            row["success_minus_restarts_at_same_cost"] = boot(s - m, cl)
        res[name] = row
    return res


def analyze(run, lam=LAM_MAIN, seed=0) -> dict:
    man, runs, recs = load(run)
    M = {"run": {k: man[k] for k in ("name", "is_mock", "reportable", "served_models", "calls", "tokens", "n_failures_studied",
                                     "n_failures_total")}, "lambda": lam, "first_attempts": {}}
    for d in sorted({r["domain"] for r in runs}):
        for c in ("clean", "faulted"):
            x = [r for r in runs if r["domain"] == d and (r["condition"] == "clean") == (c == "clean")]
            M["first_attempts"][f"{d} | {c}"] = {
                "n": len(x), "success": float(np.mean([r["success"] for r in x])), "answered": float(np.mean([r["answered"] for r in x])),
                "fault_fired": float(np.mean([r["fault_fired"] for r in x])),
                "invalid_steps": float(np.mean([s["action"] is None for r in x for s in r["steps"]] or [0]))}
    if len(recs) >= 10:
        ev = P.evaluate(recs, lam, seed=seed)
        tabs = ev["tabs"]
        inj = [t for t in tabs if t.rec["fault_step"]]
        M["locator"] = {
            "n_injected": len(inj), "parsed": float(np.mean([r["diagnosis"]["parsed"] for r in recs])),
            "top1": boot([P.top1(t) == t.rec["fault_step"] for t in inj], [t.rec["task_id"] for t in inj]),
            "chance": float(np.mean([1 / (t.T + 1) for t in inj])) if inj else None,
            "tokens": float(np.mean([t.d for t in tabs])),
            "tokens_as_share_of_restart": float(np.mean([t.d / t.out((0, "plain"))[1] for t in tabs]))}
        M["dose_response"] = dose_response(tabs, lam)
        M["break_even_accuracy"] = break_even(M["dose_response"])
        M["depth"] = depth_curve(tabs)
        M["policies"] = summarise(ev, lam)
        M["by_lambda"] = {str(l): {k: v["utility_minus_restart"] for k, v in summarise(P.evaluate(recs, l, seed=seed), l).items()}
                          for l in LAMBDAS}
        M["prompt_weight"] = {str(w): {k: v["utility_minus_restart"] for k, v in summarise(P.evaluate(recs, lam, w, seed), lam).items()}
                              for w in (0.0, 0.1)}
        if len({r["domain"] for r in recs}) > 1:
            M["unseen_domain"] = summarise(P.evaluate(recs, lam, seed=seed, split="domain"), lam)
    run = Path(run)
    (run / "metrics.json").write_text(json.dumps(M, indent=1) + "\n")
    (run / "report.md").write_text(report(M), encoding="utf-8")
    return M


def _p(x, sign=False):
    if x is None or x[0] is None:
        return "n/a"
    f = "{:+.1f}" if sign else "{:.1f}"
    return f"{f.format(100*x[0])} [{f.format(100*x[1])}, {f.format(100*x[2])}]"


LABEL = {"stop": "Stop (abstain)", "restart": "Restart", "restart_with_warning": "Restart with a general warning",
         "reconsider": "Keep everything, reconsider", "redo_last_step": "Redo last step", "diagnose_top1": "Diagnose, most likely step",
         "diagnose_coverage80": "Diagnose, 80% coverage", "value_no_diagnosis": "Learned value, no diagnosis",
         "value_always_diagnose": "Learned value, always diagnose", "value_gate": "Learned value, diagnosis bought when worth it (candidate)",
         "oracle_location": "True fault step (injected faults only)", "best_action_split": "Best action per failure (reference)"}


def report(M) -> str:
    r = M["run"]
    s = []
    if r["is_mock"]:
        s.append("# MOCK OUTPUT: SOFTWARE TEST ONLY\n\n> Numbers come from an invented agent. They are not results and must not be reported.\n")
    elif not r["reportable"]:
        s.append("# SMOKE TEST\n\n> Partial run for checking the setup. Do not report these numbers.\n")
    else:
        s.append("# Pilot report\n\n> Feasibility study. It cannot settle the hypotheses.\n")
    s.append(f"Model: `{', '.join(r['served_models'])}`. {r['calls']:,} calls, {r['tokens']:,} tokens. "
             f"{r['n_failures_studied']} of {r['n_failures_total']} failed runs studied. Brackets are 95% intervals from resampling tasks.\n")
    s.append("## First attempts\n\n| Domain and condition | Runs | Success | Answered | Fault fired | Invalid steps |\n| --- | --- | --- | --- | --- | --- |")
    for k, v in M["first_attempts"].items():
        s.append(f"| {k.replace(' | ', ', ')} | {v['n']} | {v['success']:.0%} | {v['answered']:.0%} | {v['fault_fired']:.0%} | {v['invalid_steps']:.0%} |")
    if "policies" not in M:
        return "\n".join(s) + "\n\nFewer than 10 failures were studied, so no recovery analysis was made.\n"
    L = M["locator"]
    s.append(f"\n## Does the model find the faulty step?\n\nOn {L['n_injected']} injected faults the most likely step was right "
             f"{_p(L['top1'])}% of the time. Chance is {100*(L['chance'] or 0):.1f}%. A diagnosis cost {L['tokens']:.0f} tokens, "
             f"{L['tokens_as_share_of_restart']:.0%} of a restart. {L['parsed']:.0%} of diagnoses were readable.")
    be = M["break_even_accuracy"]
    s.append("\n## How accurate must a diagnosis be?\n\n| Locator accuracy | Success % | Tokens | Utility minus restart (points) |\n| --- | --- | --- | --- |")
    s += [f"| {d['accuracy']:.0%} | {_p(d['success'])} | {d['tokens']:.0f} | {_p(d['utility_minus_restart'], True)} |" for d in M["dose_response"]]
    s.append("\nBreak-even accuracy: " + ("not reached; even a perfect locator did not beat a restart." if be is None else f"{be:.0%}."))
    s.append("\n## Success by resume point (injected faults)\n\n| Fault, resume point, note | Success % | Cells |\n| --- | --- | --- |")
    s += [f"| {k.replace(' | ', ', ')} | {_p(v)} | {v[3]} |" for k, v in M["depth"].items()]
    for key, title in (("policies", "Policies"), ("unseen_domain", "Policies on a domain not used for training")):
        if key in M:
            s.append(f"\n## {title}\n\nUtility is success minus {M['lambda']} per 1,000 tokens.\n\n| Policy | Failures | Success % | Tokens | "
                     "Diagnosed | Utility minus restart | Success minus restarts at same cost |\n| --- | --- | --- | --- | --- | --- | --- |")
            for k in LABEL:
                if k in M[key]:
                    v = M[key][k]
                    s.append(f"| {LABEL[k]} | {v['n']} | {_p(v['success'])} | {v['tokens']:.0f} | {v['diagnosed']:.0%} | "
                             f"{_p(v['utility_minus_restart'], True)} | {_p(v.get('success_minus_restarts_at_same_cost'), True)} |")
    return "\n".join(s) + "\n"

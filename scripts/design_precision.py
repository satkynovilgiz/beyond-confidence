"""How precise would the pilot be? Simulated data with assumed success rates, used only to choose the sample size.

    python scripts/design_precision.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from recoverlab import analyze, policies  # noqa: E402
from recoverlab.agent import branch_cells  # noqa: E402


def study(n_tasks, n_fail, gain, rng, T=6, acc=.5):
    """`gain` is the success a correct pointer adds. Tasks differ in difficulty (SD 0.15)."""
    recs, hard = [], rng.normal(0, .15, n_tasks)
    for i in range(n_fail):
        t = i % n_tasks
        k = int(rng.integers(1, T + 1))
        named = k if rng.random() < acc else int(rng.choice([j for j in range(1, T + 1) if j != k]))
        q = np.full(T + 1, .3 / T); q[named - 1] = .7
        br = []
        for r, note in branch_cells(T):
            p = .1 if r >= k else .55 + (gain if note == "flagged" and r == k - 1 else 0)
            for j in range(6 if r == 0 and note in ("plain", "generic") else 2):
                br.append({"r": r, "note": note, "rep": j, "success": bool(rng.random() < np.clip(p + hard[t], .02, .98)),
                           "prompt_tokens": 0, "completion_tokens": 500 * (T - r + 1)})
        recs.append({"run_id": f"{t}/{i}", "task_id": f"t{t}", "domain": "d", "T": T, "fault_step": k, "fault_kind": "transient",
                     "n_errors": 0, "base_tokens": 500 * (T + 1), "branches": br,
                     "diagnosis": {"posterior": list(q / q.sum()), "parsed": True, "prompt_tokens": 0, "completion_tokens": 600}})
    tabs = [policies.Table(r) for r in recs]
    d = []
    for t in tabs:
        s, c = t.out(policies.target(t.T, policies.top1(t)))
        d.append(s - policies.restart_at_cost(t, c + t.d, "generic"))
    return analyze.boot(d, [r["task_id"] for r in recs], n=400), analyze.break_even_interval(tabs, .02, n=400)


if __name__ == "__main__":
    rng, reps = np.random.default_rng(0), 150
    big = np.mean([study(400, 1200, g, rng)[0][0] for g in (.2,) for _ in range(6)])
    print("Tasks  Failures  Half-width of the primary interval (points)  Coverage  Width of break-even interval (points)")
    for nt, nf in ((36, 45), (48, 90), (72, 90), (72, 120), (120, 300)):
        z = [study(nt, nf, .2, rng) for _ in range(reps)]
        hw = np.mean([(b[2] - b[1]) / 2 for b, _ in z]); cov = np.mean([b[1] <= big <= b[2] for b, _ in z])
        be = np.mean([a["interval"][1] - a["interval"][0] for _, a in z])
        print(f"{nt:5d}  {nf:8d}  {100*hw:43.1f}  {cov:8.0%}  {100*be:37.0f}")

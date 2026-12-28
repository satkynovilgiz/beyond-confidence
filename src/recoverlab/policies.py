"""Recovery policies, replayed on the recorded branches.

A policy sees only what an agent would have at that moment. The step where a
fault was injected is used by the oracle and the controlled locator alone.
"""
from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

DOMAINS = ("math", "science", "planning")


def tokens(x, w_prompt=1.0) -> float:
    return x["completion_tokens"] + w_prompt * x["prompt_tokens"]


class Table:
    """Mean success and cost of every branch of one failure."""

    def __init__(self, rec, w_prompt=1.0):
        self.rec, self.T = rec, rec["T"]
        cells = {}
        for b in rec["branches"]:
            cells.setdefault((b["r"], b["note"]), []).append((float(b["success"]), tokens(b, w_prompt)))
        self.cells = {k: np.array(v) for k, v in cells.items()}
        self.d = tokens(rec["diagnosis"], w_prompt)
        self.q = np.array(rec["diagnosis"]["posterior"])     # steps 1..T, then "answer"
        self.step_cost = tokens({"prompt_tokens": 0, "completion_tokens": rec["base_tokens"]}) / (self.T + 1)

    def out(self, cell):
        m = self.cells[cell].mean(0)
        return float(m[0]), float(m[1])


def target(T: int, k: int) -> tuple[int, str]:
    """Cell for 'step k was the cause': undo it and point at it. k = T+1 means the final answer."""
    return (T, "reconsider") if k > T else (k - 1, "flagged")


def top1(t: Table) -> int:
    return int(np.argmax(t.q)) + 1


def coverage_step(t: Table, level=0.8) -> int:
    """Latest step such that at least `level` of the belief lies at or after it."""
    tail = np.cumsum(t.q[::-1])[::-1]
    return int(np.max(np.where(tail >= level - 1e-12)[0])) + 1


def _x(t: Table, r: int, note: str, diagnosed: bool) -> list[float]:
    T = t.T
    removed = float(t.q[r:].sum()) if diagnosed else (T + 1 - r) / (T + 1)
    pointed = float(t.q[min(r, T)]) if diagnosed else 1 / (T + 1)
    return [removed, removed ** 2, (T - r) / T, float(note == "flagged"), pointed * (note == "flagged"),
            float(note == "generic"), float(note == "reconsider"), T, t.rec["n_errors"] / T]


class Outcome:
    """Predicts whether a recovery succeeds. Learned from recovery outcomes, never from fault labels."""

    def __init__(self, diagnosed: bool):
        self.diagnosed, self.m, self.rate = diagnosed, None, 0.5

    def fit(self, tabs):
        X, y = [], []
        for t in tabs:
            for (r, note), v in t.cells.items():
                for s in v[:, 0]:
                    X.append(_x(t, r, note, self.diagnosed))
                    y.append(s)
        y = np.array(y)
        self.rate = float(y.mean()) if len(y) else 0.5
        if 0 < self.rate < 1:
            self.m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000)).fit(np.array(X), y)
        # tokens per redone step, used to predict cost before acting
        num = sum(v[:, 1].sum() for t in tabs for v in t.cells.values())
        den = sum(len(v) * (t.T - r + 1) * t.step_cost for t in tabs for (r, _), v in t.cells.items())
        self.scale = num / den if den else 1.0
        return self

    def value(self, t: Table, lam: float) -> dict:
        cells = list(t.cells)
        p = (self.m.predict_proba(np.array([_x(t, r, n, self.diagnosed) for r, n in cells]))[:, 1]
             if self.m else np.full(len(cells), self.rate))
        cost = np.array([self.scale * (t.T - r + 1) * t.step_cost for r, _ in cells])
        return dict(zip(cells, p - lam * cost / 1000))


def undirected(t: Table):
    """Cells that make sense without a diagnosis."""
    return {(0, "plain"), (0, "generic"), (t.T, "reconsider"), (t.T - 1, "plain"), (t.T - 1, "generic")}


class ValueGate:
    """Candidate method. Buy a diagnosis only if its predicted value exceeds its price,
    then choose the rollback point by expected value rather than by the most likely step."""

    def __init__(self, lam: float):
        self.lam = lam

    def fit(self, tabs):
        self.blind = Outcome(False).fit(tabs)
        self.informed = Outcome(True).fit(tabs)
        # The gain is measured on tasks the outcome models have not seen. Otherwise a diagnosis looks better than it is.
        X, y = [], []
        fold = fold_of([t.rec["task_id"] for t in tabs], 4)
        for f in sorted(set(fold.values())):
            tr = [t for t in tabs if fold[t.rec["task_id"]] != f] or tabs
            b, i = Outcome(False).fit(tr), Outcome(True).fit(tr)
            for t in (t for t in tabs if fold[t.rec["task_id"]] == f):
                u = lambda c: t.out(c)[0] - self.lam * t.out(c)[1] / 1000
                y.append(u(self._best(i, t, None)) - self.lam * t.d / 1000 - u(self._best(b, t, undirected(t))))
                X.append(self._pre(t))
        self.g = make_pipeline(StandardScaler(), Ridge(alpha=10.0)).fit(np.array(X), np.array(y))
        return self

    def _pre(self, t):
        return [t.T, t.rec["n_errors"] / t.T, t.step_cost / 1000, float(t.rec["n_errors"] > 0)]

    def _best(self, model, t, allowed):
        v = model.value(t, self.lam)
        return max(sorted(allowed or v), key=lambda c: v[c])

    def act_blind(self, t):
        return self._best(self.blind, t, undirected(t))

    def act_informed(self, t):
        return self._best(self.informed, t, None)

    def buy(self, t) -> bool:
        return bool(self.g.predict(np.array([self._pre(t)]))[0] > 0)

    def __call__(self, t):
        return (self.act_informed(t), True) if self.buy(t) else (self.act_blind(t), False)


# Each fixed policy returns (cell, was a diagnosis bought).
FIXED = {
    "restart": lambda t: ((0, "plain"), False),
    "restart_with_warning": lambda t: ((0, "generic"), False),
    "reconsider": lambda t: ((t.T, "reconsider"), False),
    "redo_last_step": lambda t: ((t.T - 1, "plain"), False),
    "diagnose_top1": lambda t: (target(t.T, top1(t)), True),
    "diagnose_coverage80": lambda t: (target(t.T, coverage_step(t)), True),
}


def fold_of(tasks, k=5, seed=0) -> dict:
    u = sorted(set(tasks))
    np.random.default_rng(seed).shuffle(u)
    return {t: i % k for i, t in enumerate(u)}


def evaluate(recs, lam, w_prompt=1.0, seed=0, split="task") -> dict:
    """Per-failure outcomes. Learned policies never see the task (or domain) they are scored on."""
    tabs = [Table(r, w_prompt) for r in recs]
    out = {}

    def add(name, i, cell, paid):
        s, c = tabs[i].out(cell)
        out.setdefault(name, {})[i] = (s, c + (tabs[i].d if paid else 0.0), float(paid))

    for i, t in enumerate(tabs):
        out.setdefault("stop", {})[i] = (0.0, 0.0, 0.0)
        for name, f in FIXED.items():
            add(name, i, *f(t))
        if t.rec["fault_step"]:
            add("oracle_location", i, target(t.T, t.rec["fault_step"]), False)
        # Best action chosen on even repetitions and scored on odd ones, to avoid picking lucky noise.
        half = {c: (v[::2], v[1::2]) for c, v in t.cells.items()}
        best = max(sorted(half), key=lambda c: half[c][0][:, 0].mean() - lam * half[c][0][:, 1].mean() / 1000)
        m = half[best][1].mean(0)
        out.setdefault("best_action_split", {})[i] = (float(m[0]), float(m[1]), 0.0)
    key = (lambda r: r["task_id"]) if split == "task" else (lambda r: r["domain"])
    fold = fold_of([key(r) for r in recs], 5 if split == "task" else 99, seed)
    for f in sorted(set(fold.values())):
        tr = [t for t in tabs if fold[key(t.rec)] != f]
        te = [i for i, t in enumerate(tabs) if fold[key(t.rec)] == f]
        if len(tr) < 5:
            continue
        g = ValueGate(lam).fit(tr)
        for i in te:
            add("value_no_diagnosis", i, g.act_blind(tabs[i]), False)
            add("value_always_diagnose", i, g.act_informed(tabs[i]), True)
            add("value_gate", i, *g(tabs[i]))
    return {"tabs": tabs, "policies": out}


def restart_at_cost(t: Table, budget: float, note="plain", n=200, seed=0) -> float:
    """Success from repeating restarts until one works or the budget is spent.
    The last attempt counts in proportion to the budget left for it."""
    v, rng, tot = t.cells[(0, note)], np.random.default_rng(seed), 0.0
    for _ in range(n):
        left, p_open = budget, 1.0
        for j in rng.permutation(len(v)):
            s, c = v[j]
            f = min(1.0, left / c)
            tot += p_open * f * s
            left -= c
            if left <= 0 or s:
                break
        # attempts beyond the recorded ones are not imputed
    return tot / n

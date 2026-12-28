"""When does locating a failure pay for itself?

A failed run has T steps of cost c. One step K is at fault. Rolling back keeps
r steps and redoes T - r. The attempt succeeds with probability s_clean if the
faulty step was removed (r < K) and s_dirty otherwise. A success is worth 1 and
each unit of cost is worth lam.
"""
from __future__ import annotations

import numpy as np


def utilities(q, c, lam, s_clean=1.0, s_dirty=0.0):
    """Expected utility of keeping r = 0..T-1 steps, given q[k-1] = P(K = k)."""
    q = np.asarray(q, float)
    T = len(q)
    removed = np.array([q[r:].sum() for r in range(T)])       # P(K > r)
    return s_dirty + (s_clean - s_dirty) * removed - lam * c * (T - np.arange(T))


def best_rollback(q, c, lam, s_clean=1.0, s_dirty=0.0) -> int:
    return int(np.argmax(utilities(q, c, lam, s_clean, s_dirty)))


def posterior(T: int, guess: int, acc: float) -> np.ndarray:
    """Belief after a locator with accuracy `acc` names step `guess` (uniform prior and errors)."""
    q = np.full(T, (1 - acc) / (T - 1))
    q[guess - 1] = acc
    return q


def value_of_diagnosis(T, acc, c, d, lam, s_clean=1.0, s_dirty=0.0) -> float:
    """Expected utility with a paid diagnosis minus the best utility without one."""
    blind = utilities(np.full(T, 1 / T), c, lam, s_clean, s_dirty).max()
    informed = np.mean([utilities(posterior(T, g, acc), c, lam, s_clean, s_dirty).max() for g in range(1, T + 1)])
    return float(informed - blind - lam * d)


def break_even_accuracy(T, c, d, lam, s_clean=1.0, s_dirty=0.0, s_restart=None) -> float:
    """Accuracy at which trusting the named step equals restarting.

    Trusting the guess saves c(T-1)/2 of rework on average and costs d. A wrong
    guess lands after the fault half the time. s_clean is the success rate after a
    correct rollback; it can exceed s_restart because the agent is told what went wrong.
    Above 1: a diagnosis never pays. Below 0: even random guesses pay.
    """
    s_restart = s_clean if s_restart is None else s_restart
    net_saving = lam * (c * (T - 1) / 2 - d)
    return 2 * (s_restart - s_dirty - net_saving) / (s_clean - s_dirty) - 1


def simulate(T, acc, c, d, lam, s_clean=1.0, s_dirty=0.0, s_restart=None, n=200_000, seed=0) -> dict:
    """Monte Carlo of the same model: restart against trusting the named step."""
    s_restart = s_clean if s_restart is None else s_restart
    rng = np.random.default_rng(seed)
    K = rng.integers(1, T + 1, n)
    wrong = rng.integers(1, T, n)
    wrong = wrong + (wrong >= K)
    r = np.where(rng.random(n) < acc, K, wrong) - 1
    ok = rng.random(n) < np.where(r < K, s_clean, s_dirty)
    return {"restart": float(s_restart - lam * c * T), "trust": float(np.mean(ok - lam * (c * (T - r) + d)))}

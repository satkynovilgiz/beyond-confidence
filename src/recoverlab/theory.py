"""When does locating a failure pay for itself?

A failed run has T steps of cost c. Step K is at fault. Resuming after step r
keeps r steps and redoes T - r. The new attempt succeeds with probability
  s_guided   the fault was removed and the agent was pointed at the right step
  s_restart  the fault was removed, without correct guidance
  s_kept     the faulty step was kept.
A success is worth 1 and each unit of cost is worth lam. A pointer always names
the step right after the resume point, as in the experiments.
"""
from __future__ import annotations

import numpy as np


def utilities(q, c, lam, s_guided, s_restart, s_kept, pointer=True):
    """Expected utility of resuming after r = 0..T-1 steps, given q[k-1] = P(K = k)."""
    q = np.asarray(q, float)
    T = len(q)
    removed = np.array([q[r:].sum() for r in range(T)])        # P(K > r)
    u = s_kept + (s_restart - s_kept) * removed - lam * c * (T - np.arange(T))
    return u + (s_guided - s_restart) * q if pointer else u


def locator(T: int, acc: float, pattern: str = "even", width: float = 1.0) -> np.ndarray:
    """P(named step = g | true step = k) as a T x T matrix with `acc` on the diagonal.
    even: wrong names are spread evenly. near: they cluster around the true step.
    late: they fall after it where possible, as when a symptom is blamed."""
    M = np.zeros((T, T))
    for k in range(T):
        w = np.ones(T) if pattern == "even" else np.exp(-np.abs(np.arange(T) - k) / width)
        if pattern == "late" and k < T - 1:
            w[:k] = 0
        w[k] = 0
        M[k] = (1 - acc) * w / w.sum()
        M[k, k] = acc
    return M


def posterior(M: np.ndarray, prior=None) -> tuple[np.ndarray, np.ndarray]:
    """P(true step | named step) as rows, and P(named step)."""
    T = len(M)
    p = np.full(T, 1 / T) if prior is None else np.asarray(prior, float)
    joint = p[:, None] * M
    named = joint.sum(0)
    return np.where(named[:, None] > 0, joint.T / np.where(named > 0, named, 1)[:, None], 1 / T), named


def coverage_step(q, level=0.8) -> int:
    """Largest r such that P(K > r) is at least `level`."""
    q = np.asarray(q)
    tail = np.array([q[r:].sum() for r in range(len(q))])
    return int(np.max(np.where(tail >= level - 1e-12)[0]))


def expected_policies(T, acc, c, d, lam, s_guided, s_restart, s_kept, pattern="even", prior=None, assumed=None) -> dict:
    """Exact expected utility of each policy. `assumed` is the locator that the
    cost-aware policy believes in; by default it knows the true one."""
    M = locator(T, acc, pattern)
    post, named = posterior(M, prior)
    belief = posterior(assumed, prior)[0] if assumed is not None else post
    p = np.full(T, 1 / T) if prior is None else np.asarray(prior, float)
    s = (s_guided, s_restart, s_kept)
    U = np.array([utilities(post[g], c, lam, *s) for g in range(T)]) - lam * d
    pick = lambda f: float(sum(named[g] * U[g, f(g)] for g in range(T)))
    blind = utilities(p, c, lam, *s, pointer=False)
    return {"restart": float(blind[0]), "best_blind": float(blind.max()), "trust": pick(lambda g: g),
            "coverage80": pick(lambda g: coverage_step(belief[g])),
            "cost_aware": pick(lambda g: int(np.argmax(utilities(belief[g], c, lam, *s))))}


def break_even_accuracy(T, c, d, lam, s_guided, s_restart, s_kept) -> float:
    """Accuracy at which trusting the named step equals restarting (even prior and errors).
    Above 1 a diagnosis never pays; below 0 it always does."""
    saving = lam * (c * (T - 1) / 2 - d)
    return ((s_restart - s_kept) / 2 - saving) / (s_guided - (s_restart + s_kept) / 2)


def max_price(T, c, lam, s_guided, s_restart) -> float:
    """Price above which even a perfect diagnosis loses to a restart."""
    return c * (T - 1) / 2 + (s_guided - s_restart) / lam


def simulate(T, acc, c, d, lam, s_guided, s_restart, s_kept, n=200_000, seed=0) -> dict:
    """Monte Carlo of the same model: restart against trusting the named step."""
    rng = np.random.default_rng(seed)
    K = rng.integers(1, T + 1, n)
    wrong = rng.integers(1, T, n)
    wrong = wrong + (wrong >= K)
    G = np.where(rng.random(n) < acc, K, wrong)
    p = np.where(G == K, s_guided, np.where(G < K, s_restart, s_kept))
    ok = rng.random(n) < p
    return {"restart": float(s_restart - lam * c * T), "trust": float(np.mean(ok - lam * (c * (T - G + 1) + d)))}

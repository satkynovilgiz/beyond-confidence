"""Invented agent for software tests. Its numbers say nothing about real models."""
from __future__ import annotations

import json
import math
import random
import re

from .envs import calc_action, plan
from .providers import Request, Result


def _num(s):
    try:
        f = float(s)
        return int(f) if f.is_integer() else f
    except ValueError:
        return None


class Mock:
    is_mock = True

    def __init__(self, seed: int = 0, p_slip: float = 0.04, p_locate: float = 0.6, p_heed: float = 0.85):
        self.seed, self.slip, self.locate, self.heed = seed, p_slip, p_locate, p_heed
        self.identity = {"type": "mock", "seed": seed, "p_slip": p_slip, "p_locate": p_locate, "p_heed": p_heed}

    def generate(self, req: Request) -> Result:
        m, rng = req.meta, random.Random(f"{self.seed}|{req.seed}|{req.prompt}")
        if m["stage"] == "plan":
            return Result("1. (invented plan)", math.ceil(len(req.prompt) / 4), 8, "stop", 0.0, None, "mock")
        text = json.dumps(self._diagnose(m, rng) if m["stage"] == "diagnose" else self._act(m, rng))
        return Result(text, math.ceil(len(req.prompt) / 4), max(8, len(text) // 3), "stop", 0.0, None, "mock")

    def _diagnose(self, m, rng):
        T, f = len(m["base"]["steps"]), m["base"]["fault"]
        k = f["step"] if f and f["step"] and rng.random() < self.locate else rng.randint(1, T + 1)
        q = {str(i): 0.3 / T for i in range(1, T + 1)} | {"answer": 0.3 / T}
        q[str(k) if k <= T else "answer"] = 0.7
        return q

    def _act(self, m, rng):
        t, steps, note = m["task"], m["steps"], m["note"]
        route = "A"
        if note and "route B" in note and rng.random() < (self.heed if "generic" not in m else 0.5):
            route = "B"
        if t.domain == "planning":
            if "wrong" in note or (steps and steps[-1]["obs"].startswith("ERROR")):
                place = dict(m["env"].place)
            else:
                place = dict(t.data["start"])
                for s in steps:
                    if s["obs"].startswith("moved"):
                        place[s["action"]["item"]] = s["action"]["room"]
            mv = plan(place, t.gold)
            return {"tool": "move", "item": mv[0][0], "room": mv[0][1], "route": route} if mv else {"answer": "done"}
        v = [_num(s["obs"]) for s in steps]
        v = [x for x in v if x is not None]
        spec = t.data["steps"]
        if len(v) >= len(spec):
            return {"answer": v[len(spec) - 1]}
        s = spec[len(v)]
        if isinstance(s, tuple):
            return {"tool": "lookup", "material": s[1], "property": s[2], "route": route}
        e = s.format(*v)
        if rng.random() < self.slip:
            e = re.sub(r"\d+", lambda m: str(int(m[0]) + 1), e, count=1)
        return {"tool": "calc", **calc_action(e), "route": route}

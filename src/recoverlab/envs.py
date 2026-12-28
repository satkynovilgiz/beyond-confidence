"""Three resettable environments with exact success checks.

Every task needs several tool calls. Route "A" is the normal route and route
"B" is an independent backup. Faults are injected on route A only, so a fault
can always be recovered from. All content is original and generated.
"""
from __future__ import annotations

import ast
import operator
import random
import re
from collections import deque
from dataclasses import dataclass, field

DOMAINS = ("math", "science", "planning")
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod}


def safe_eval(expr: str):
    """Arithmetic only. No names, calls, powers or attribute access."""
    if len(expr) > 200:
        raise ValueError("expression too long")

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and type(n.value) in (int, float) and abs(n.value) < 1e12:
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -ev(n.operand)
        raise ValueError("only numbers and + - * / // % are allowed")
    v = ev(ast.parse(expr.replace(",", "").strip(), mode="eval"))
    return int(v) if isinstance(v, float) and v.is_integer() else v


def _number(x):
    """A plain number, given as a number or as text such as '1,200'."""
    if isinstance(x, bool) or not isinstance(x, (int, float, str)):
        raise ValueError("a and b must be numbers")
    try:
        f = float(str(x).replace(",", ""))
    except ValueError:
        raise ValueError("a and b must be plain numbers, not formulas") from None
    if not abs(f) < 1e12:
        raise ValueError("number too large")
    return int(f) if f.is_integer() else f


@dataclass
class Task:
    task_id: str
    domain: str
    question: str
    gold: object                      # number, or the goal placement for planning
    data: dict = field(default_factory=dict)
    n_gold: int = 0                   # tool calls in the reference solution


# ---------- generation ----------

def _math(rng, i):
    n, p, k, d, g = rng.randint(12, 38), rng.randint(31, 58), rng.randint(3, 9), rng.randint(11, 24), rng.randint(2, 6)
    kind = i % 3
    if kind == 0:
        q = (f"A workshop makes {n} lamps a day for {k} days. It sells every lamp for {p} coins. "
             f"Materials cost {d} coins per lamp and rent costs {n*g} coins in total. What is the profit in coins? "
             "Procedure: lamps made = lamps per day * days. Income = lamps made * price. Material cost = lamps made * material cost per lamp. "
             "Then subtract the material cost from the income, and then subtract the rent.")
        steps = [f"{n}*{k}", "{0}*%d" % p, "{0}*%d" % d, "{1}-{2}", "{3}-%d" % (n*g)]
    elif kind == 1:
        q = (f"A library has {n+k*g} shelves with {p} books each. Then {k*g} of the shelves lose {min(d, p-1)} books each. "
             f"After that, {k} boxes with {n} books each arrive. How many books are there at the end? "
             "Procedure: books at the start = shelves * books per shelf. Books lost = shelves affected * books lost per shelf. "
             "Subtract the books lost. Books added = boxes * books per box. Then add the books added.")
        steps = [f"{n+k*g}*{p}", f"{k*g}*{min(d,p-1)}", "{0}-{1}", f"{k}*{n}", "{2}+{3}"]
    else:
        q = (f"A bus makes {k} trips a day with {n} passengers on each trip. A ticket costs {p} coins. "
             f"Fuel costs {d} coins per trip and the driver earns {n*g} coins a day. "
             f"How many coins are left after 7 days? "
             "Procedure for one day: passengers = trips * passengers per trip. Income = passengers * ticket price. Fuel = trips * fuel cost per trip. "
             "Subtract the fuel from the income, and then subtract the driver's pay. Last, multiply the result for one day by 7.")
        steps = [f"{k}*{n}", "{0}*%d" % p, f"{k}*{d}", "{1}-{2}", "{3}-%d" % (n*g), "{4}*7"]
    return q, steps, {}


_MAT = ["velorite", "tarnium", "osmarite", "quillite", "bravium", "selenox", "dorvane", "kestrite"]


def _science(rng, i):
    a, b = rng.sample(_MAT, 2)
    T = {m: {"density": rng.randint(3, 19), "heat_capacity": rng.randint(2, 9), "melting_point": rng.randint(310, 890)}
         for m in (a, b)}
    va, vb, t0 = rng.randint(4, 15), rng.randint(4, 15), rng.randint(20, 90)
    if i % 2 == 0:
        q = (f"A block of {a} has a volume "
             f"of {va} and starts at {t0} degrees. How much energy heats it exactly to its melting point? "
             "Procedure: temperature rise = melting_point - start temperature. Mass = density * volume. "
             "Heat per degree = mass * heat_capacity. Energy = heat per degree * temperature rise.")
        steps = [("lookup", a, "density"), ("lookup", a, "heat_capacity"), ("lookup", a, "melting_point"),
                 "{2}-%d" % t0, "{0}*%d" % va, "{4}*{1}", "{5}*{3}"]
    else:
        q = (f"A block of {a} has mass {va} and a block of "
             f"{b} has mass {vb}. Both are heated by {t0} degrees. How much energy do the two blocks need together? "
             "Procedure: for each block, heat per degree = mass * heat_capacity. Add the two values. "
             "Energy = total heat per degree * temperature rise.")
        steps = [("lookup", a, "heat_capacity"), ("lookup", b, "heat_capacity"), "{0}*%d" % va, "{1}*%d" % vb,
                 "{2}+{3}", "{4}*%d" % t0]
    return q, steps, {"table": T}


ROOMS = ("north", "south", "east", "west", "upper", "lower")


def plan(start: dict, goal: dict) -> list[tuple[str, str]]:
    """Shortest move list. One item per room, one item moved at a time."""
    items = sorted(start)
    s0, g = tuple(start[i] for i in items), tuple(goal[i] for i in items)
    seen, q = {s0: None}, deque([s0])
    while q:
        s = q.popleft()
        if s == g:
            out = []
            while seen[s] is not None:
                s, mv = seen[s]
                out.append(mv)
            return out[::-1]
        for j, it in enumerate(items):
            for r in ROOMS:
                if r not in s:
                    t = s[:j] + (r,) + s[j+1:]
                    if t not in seen:
                        seen[t] = (s, (it, r))
                        q.append(t)
    raise ValueError("no plan")


def _planning(rng, i):
    """A chain: each item's goal is taken by the next item, so the order of the moves matters."""
    items = ["crate", "drum", "pallet", "barrel", "trunk"]
    rng.shuffle(items)
    rooms, n = rng.sample(ROOMS, len(ROOMS)), 4 + i % 2
    s = {it: rooms[k] for k, it in enumerate(items[:n])} | {it: rooms[n + 1 + k] for k, it in enumerate(items[n:])}
    g = {it: rooms[k + 1] for k, it in enumerate(items[:n])} | {it: rooms[n + 1 + k] for k, it in enumerate(items[n:])}
    names = sorted(items)
    where = lambda d: ", ".join(f"{k} in {d[k]}" for k in names)
    q = (f"There are six rooms: {', '.join(ROOMS)}. A room holds at most one item, so an item can only move into an empty room. "
         f"Now: {where(s)}. The {rooms[n]} room is empty. Goal: {where(g)}. "
         f"Move one item at a time until every item is in its goal room. "
         "Procedure: find the item whose goal room is empty now and move it there. This empties another room. Repeat.")
    return q, None, {"start": s, "goal": g}


def solve_chain(steps, table):
    v = []
    for s in steps:
        v.append(table[s[1]][s[2]] if isinstance(s, tuple) else safe_eval(s.format(*v)))
    return v


def make_task(domain: str, i: int, seed: int) -> Task:
    rng = random.Random(f"{seed}|{domain}|{i}")
    q, steps, data = {"math": _math, "science": _science, "planning": _planning}[domain](rng, i)
    if domain == "planning":
        return Task(f"{domain}-{i:03d}", domain, q, data["goal"], data, len(plan(data["start"], data["goal"])))
    data["steps"] = steps
    return Task(f"{domain}-{i:03d}", domain, q, solve_chain(steps, data.get("table"))[-1], data, len(steps))


def make_tasks(n_per_domain: int, seed: int, domains=DOMAINS) -> list[Task]:
    return [make_task(d, i, seed) for d in domains for i in range(n_per_domain)]


_T = '"thought": "...", '
_CALC = "calc, two numbers and one operator (+ - * /): {" + _T + '"tool": "calc", "a": 12, "op": "*", "b": 7, "route": "A"}'
TOOL_DOC = {
    "math": _CALC,
    "science": ("lookup: {" + _T + '"tool": "lookup", "material": "NAME", "property": "density" | "heat_capacity" | "melting_point", "route": "A"}\n' + _CALC),
    "planning": ("move: {" + _T + '"tool": "move", "item": "crate", "room": "north", "route": "A"}\n'
                 "inspect (shows where every item really is): {" + _T + '"tool": "inspect"}'),
}


def calc_action(expr: str) -> dict:
    """'12*7' as the arguments of the calculator tool."""
    a, op, b = re.fullmatch(r"\(?(-?[\d.]+)\)?([-+*/])\(?(-?[\d.]+)\)?", expr.replace(" ", "")).groups()
    return {"a": float(a) if "." in a else int(a), "op": op, "b": float(b) if "." in b else int(b)}


# ---------- execution ----------

@dataclass
class Fault:
    """A silent fault. It fires on the n-th route-A result-bearing call.
    transient: that one call is wrong. persistent: the same request stays wrong on route A."""
    nth: int
    kind: str                         # "transient" or "persistent"
    step: int | None = None           # set when it fires (1-based agent step)
    key: str | None = None


def corrupt(v, rng):
    if isinstance(v, float):
        return round(v * rng.choice([0.8, 1.1, 1.25]), 4)
    d = max(1, abs(v) // 10)
    return v + rng.choice([-1, 1]) * rng.choice([d, 2 * d, 10 if abs(v) > 40 else 1])


class Env:
    """`replay` rebuilds an earlier state, including any fault that fired there."""

    def __init__(self, task: Task, fault: Fault | None = None, fresh_fault: bool = True):
        self.t, self.fault, self.fresh = task, fault, fresh_fault
        self.place = dict(task.data.get("start", {}))
        self.i = self.n_faultable = 0
        self.replaying = False
        self.hits = 0                     # wrong results returned after a replay

    def step(self, a: dict | None) -> str:
        self.i += 1
        if not isinstance(a, dict):
            return "ERROR: the reply was not one valid JSON action"
        try:
            return self._run(a)
        except KeyError as e:
            return f"ERROR: the field {e} is missing"
        except (ValueError, TypeError, SyntaxError, ZeroDivisionError, OverflowError, AttributeError, RecursionError, MemoryError) as e:
            return f"ERROR: {type(e).__name__}: {str(e)[:120]}"

    def _faulty(self, key: str, route: str) -> bool:
        f = self.fault
        if f is None or route != "A":
            return False
        self.n_faultable += 1
        if f.step is None:
            if self.fresh and self.n_faultable == f.nth:
                f.step, f.key = self.i, key
                self.hits += 1
                return True
            return False
        # A transient fault is part of the past only. It never fires again after a rollback.
        # While replaying, a persistent fault must not touch the same request made before it first fired.
        active = self.i == f.step or (f.kind == "persistent" and self.i > f.step) if self.replaying else f.kind == "persistent"
        bad = key == f.key and active
        self.hits += bad and not self.replaying
        return bad

    def _run(self, a: dict) -> str:
        tool, route, dom = a.get("tool"), str(a.get("route", "A")).upper(), self.t.domain
        if route not in ("A", "B"):
            raise ValueError("route must be A or B")
        if tool == "calc" and dom in ("math", "science"):
            x, op, y = _number(a["a"]), a["op"], _number(a["b"])
            if op not in ("+", "-", "*", "/"):
                raise ValueError("op must be one of + - * /")
            v, key = safe_eval(f"({x}){op}({y})"), f"calc|{x}{op}{y}"
        elif tool == "lookup" and dom == "science":
            m, p = str(a["material"]).lower().strip(), str(a["property"]).lower().strip()
            if m not in self.t.data["table"] or p not in self.t.data["table"][m]:
                raise ValueError("unknown material or property")
            v, key = self.t.data["table"][m][p], f"lookup|{m}|{p}"
        elif tool == "inspect" and dom == "planning":
            return "; ".join(f"{k} in {r}" for k, r in self.place.items())
        elif tool == "move" and dom == "planning":
            it, room = str(a["item"]).lower().strip(), str(a["room"]).lower().strip()
            if it not in self.place or room not in ROOMS:
                raise ValueError("unknown item or room")
            if room in self.place.values():
                there = next(k for k, r in self.place.items() if r == room)
                raise ValueError(f"{room} is occupied by {there}")
            if not self._faulty(f"move|{it}|{room}", route):
                self.place[it] = room
            return f"moved {it} to {room}"
        else:
            raise ValueError("unknown tool")
        if self._faulty(key, route):
            v = corrupt(v, random.Random(f"{self.t.task_id}|{key}"))
        return str(round(v, 6) if isinstance(v, float) else v)

    def success(self, answer) -> bool:
        if self.t.domain == "planning":
            return self.place == self.t.gold
        try:
            return abs(float(str(answer).replace(",", "").strip()) - self.t.gold) <= 1e-6 * max(1, abs(self.t.gold))
        except (TypeError, ValueError):
            return False


def replay(task: Task, fault: Fault | None, actions: list) -> Env:
    env = Env(task, fault, fresh_fault=False)
    env.replaying = True
    for a in actions:
        env.step(a)
    env.replaying = False
    return env

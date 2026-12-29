import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import numpy as np
import pytest

from recoverlab import agent, analyze, envs, policies, runner, theory
from recoverlab.envs import Env, Fault, make_tasks, plan, replay, safe_eval, solve_chain
from recoverlab.providers import OpenAICompatible, Request

TASKS = make_tasks(12, 5)
MATH = next(t for t in TASKS if t.domain == "math")
PLAN = next(t for t in TASKS if t.domain == "planning")

def expert(t, env, route="A"):
    acts = []
    if t.domain == "planning":
        for it, room in plan(t.data["start"], t.gold):
            a = {"tool": "move", "item": it, "room": room, "route": route}
            env.step(a); acts.append(a)
        return acts, "done"
    v = []
    for s in t.data["steps"]:
        a = ({"tool": "lookup", "material": s[1], "property": s[2], "route": route} if isinstance(s, tuple)
             else {"tool": "calc", **envs.calc_action(s.format(*v)), "route": route})
        v.append(float(env.step(a))); v[-1] = int(v[-1]) if v[-1].is_integer() else v[-1]
        acts.append(a)
    return acts, v[-1]

# ---- environments ----
@pytest.mark.parametrize("t", TASKS, ids=lambda t: t.task_id)
def test_reference_solution_succeeds_and_faults_break_it(t):
    e = Env(t); acts, ans = expert(t, e)
    assert e.success(ans) and len(acts) == t.n_gold >= 4
    e = Env(t, Fault(1, "transient"))
    if t.domain != "planning":
        _, ans = expert(t, e)
        assert e.fault.step == 1 and not e.success(ans)

def test_math_answers_match_an_independent_calculation():
    import re
    for t in [t for t in TASKS if t.domain == "math"]:
        n = list(map(int, re.findall(r"\d+", t.question)))
        if "lamps" in t.question:
            g = n[0]*n[1]*n[2] - n[0]*n[1]*n[3] - n[4]
        elif "library" in t.question:
            g = n[0]*n[1] - n[2]*n[3] + n[4]*n[5]
        else:
            g = (n[0]*n[1]*n[2] - n[0]*n[3] - n[4]) * n[5]
        assert g == t.gold, t.question

@pytest.mark.parametrize("bad", ["__import__('os')", "2**99", "a+1", "(1).real", "[1]*9", "1 if 1 else 2", "9"*201])
def test_calculator_accepts_arithmetic_only(bad):
    with pytest.raises((ValueError, SyntaxError)):
        safe_eval(bad)

def test_calculator():
    assert safe_eval("1,200*3") == 3600 and safe_eval("-(4+2)/3") == -2 and safe_eval("7/2") == 3.5

def test_transient_and_persistent_faults():
    a = {"tool": "calc", "a": 6, "op": "*", "b": 7, "route": "A"}
    b = {**a, "route": "B"}
    e = Env(MATH, Fault(1, "transient"))
    assert e.step(a) != "42" and e.step(a) == "42"
    e = Env(MATH, Fault(1, "persistent"))
    w = e.step(a)
    assert w != "42" and e.step(a) == w and e.step(b) == "42"


def test_replay_restores_the_faulty_state_and_rollback_removes_it():
    for kind in ("transient", "persistent"):
        f = Fault(2, kind)
        e = Env(PLAN, f)
        mv = plan(PLAN.data["start"], PLAN.gold)
        acts = [{"tool": "move", "item": i, "room": r, "route": "A"} for i, r in mv[:3]]
        for a in acts:
            e.step(a)
        spec = Fault(2, kind, f.step, f.key)
        assert f.step == 2
        assert replay(PLAN, spec, acts).place == e.place                  # same wrong state
        c = replay(PLAN, spec, acts[:1]); before = dict(c.place)
        c.step(acts[1])
        # after rolling back, a transient fault is gone; a persistent one returns on route A only
        if kind == "transient":
            assert c.place != before
        else:
            assert c.place == before
            c.step({**acts[1], "route": "B"}); assert c.place != before


def test_replay_leaves_requests_before_the_fault_untouched():
    item, home = next(iter(PLAN.data["start"].items()))
    free = next(r for r in envs.ROOMS if r not in PLAN.data["start"].values())
    acts = [{"tool": "move", "item": item, "room": r, "route": "A"} for r in (free, home, free)]
    f = Fault(3, "persistent")                 # the first and third requests are identical; only the third is faulty
    e, places = Env(PLAN, f), []
    for a in acts:
        e.step(a); places.append(dict(e.place))
    assert f.step == 3 and places[0][item] == free and places[2][item] == home
    for r in (1, 2, 3):
        assert replay(PLAN, f, acts[:r]).place == places[r - 1]


def test_bad_actions_are_reported_not_raised():
    e = Env(PLAN)
    for a in (None, {}, {"tool": "move"}, {"tool": "move", "item": 3, "room": None}, {"tool": "calc", "expression": "1"},
              {"tool": "inspect", "route": "Z"}):
        assert e.step(a).startswith("ERROR")
    e = Env(MATH)
    for x in ("(" * 150, None, "9" * 200, [1]):
        assert e.step({"tool": "calc", "a": x, "op": "*", "b": 2}).startswith("ERROR")
    assert not e.success(None) and not e.success("abc") and not e.success([1])


def test_the_calculator_takes_two_numbers():
    e, c = Env(MATH), lambda a, op, b: {"thought": "x", "tool": "calc", "a": a, "op": op, "b": b}
    assert e.step(c(-5, "*", 3)) == "-15" and e.step(c("1,200", "/", 2.5)) == "480"
    for bad in (c("2*3", "*", 4), c(2, "**", 3), c(1, "/", 0), c(True, "+", 1), c(None, "+", 1), c("inf", "+", 1),
                {"tool": "calc", "expression": "2*3"}):
        assert e.step(bad).startswith("ERROR")


def test_fault_positions_cover_the_run_and_cannot_be_guessed():
    pos = [(f.nth, t.n_gold) for s in range(20) for t in make_tasks(12, s) for _, f in runner.conditions(t, s) if f]
    assert all(1 <= n <= g for n, g in pos)
    for g in {g for _, g in pos}:
        x = np.bincount([n for n, h in pos if h == g], minlength=g + 1)[1:] / sum(h == g for _, h in pos)
        assert x.min() > 0 and x.max() < 2 / g


# ---- parsing ----
def test_parse_action():
    assert agent.parse_action('Sure! {"tool": "calc", "expression": "1+1"} ok {"x":1}')["tool"] == "calc"
    assert agent.parse_action('<think>{"answer": 1}</think>{"answer": 2}') == {"answer": 2}
    assert agent.parse_action("no json {") is None
    assert agent.parse_action('<think>maybe {"answer": 3}</think>{"answer": 4}') == {"answer": 4}
    assert agent.parse_action('<think>maybe {"answer": 3} or') is None
    a = {"tool": "calc", "expression": "32*31", "route": "A"}
    for t in ({"tool_call": a}, {"name": "calc", "arguments": {"expression": "32*31", "route": "A"}},
              {"tool_call": {"name": "calc", "arguments": {"expression": "32*31", "route": "A"}}}):
        assert agent.parse_action(json.dumps(t)) == a


def test_parse_posterior():
    assert agent.parse_posterior('{"1": 1, "answer": 3}', 2) == [0.25, 0, 0.75]
    for bad in ("", '{"1": -1}', '{"1": "x"}', '{"9": 1}', '{"1": NaN}', '{"1": Infinity}'):
        assert agent.parse_posterior(bad, 2) is None


# ---- theory ----
@pytest.mark.parametrize("T,acc,c,d,lam,sg,sr", [(6, .5, 1, 1, .05, .8, .8), (10, .8, 1, 2, .08, .9, .6), (4, .3, 2, .5, .02, .8, .4)])
def test_theory_matches_simulation(T, acc, c, d, lam, sg, sr):
    sim = theory.simulate(T, acc, c, d, lam, sg, sr, .1)
    ex = theory.expected_policies(T, acc, c, d, lam, sg, sr, .1)
    assert ex["trust"] == pytest.approx(sim["trust"], abs=.005) and ex["restart"] == pytest.approx(sim["restart"])


@pytest.mark.parametrize("T,c,d,lam,sg,sr", [(6, .5, .75, .02, .8, .6), (20, 3, 4.5, .005, .8, .8), (12, 1, 2, .03, .7, .5)])
def test_break_even_accuracy_makes_the_two_equal(T, c, d, lam, sg, sr):
    a = theory.break_even_accuracy(T, c, d, lam, sg, sr, .05)
    assert 0 < a < 1
    e = theory.expected_policies(T, a, c, d, lam, sg, sr, .05)
    assert e["trust"] == pytest.approx(e["restart"], abs=1e-12)


def test_max_price():
    p = theory.max_price(8, 1, .05, .8, .6)
    e = theory.expected_policies(8, 1.0, 1, p, .05, .8, .6, .1)
    assert e["trust"] == pytest.approx(e["restart"], abs=1e-12)


def test_cost_aware_is_best_when_its_belief_is_right():
    for pat in ("even", "near", "late"):
        for acc in (0, .2, .5, .9):
            e = theory.expected_policies(8, acc, 1, 0, .04, .8, .6, .05, pat)
            assert e["cost_aware"] >= max(e["trust"], e["coverage80"]) - 1e-12


def test_locator_rows_are_distributions():
    for pat in ("even", "near", "late"):
        M = theory.locator(7, .4, pat)
        assert np.allclose(M.sum(1), 1) and np.allclose(np.diag(M), .4) and (M >= 0).all()


# ---- policies ----
def rec(T, k, q, ok, d=100, tid="t", cost=lambda r, T: 1000 * (T - r + 1)):
    br = [{"r": r, "note": n, "rep": j, "success": ok(r, n), "prompt_tokens": 0, "completion_tokens": cost(r, T)}
          for r, n in agent.branch_cells(T) for j in range(2)]
    return {"run_id": tid, "task_id": tid, "domain": "math", "T": T, "fault_step": k, "fault_kind": "transient", "n_errors": 0,
            "base_tokens": 1000 * (T + 1), "branches": br,
            "diagnosis": {"posterior": q, "parsed": True, "prompt_tokens": 0, "completion_tokens": d}}


def test_policy_accounting_by_hand():
    r = rec(4, 3, [.1, .2, .6, .1, 0], lambda r, n: r < 3)
    ev = policies.evaluate([r], .02)["policies"]
    assert ev["restart"][0] == (1, 5000, 0)
    assert ev["diagnose_top1"][0] == (1, 3000 + 100, 1)         # keep 2 steps, pay 100
    assert ev["diagnose_coverage80"][0] == (1, 4000 + 100, 1)   # tail from step 2 holds .9
    assert ev["redo_last_step"][0][0] == 0 and ev["oracle_location"][0] == (1, 3000, 0)


def test_restart_at_cost():
    t = policies.Table(rec(4, 3, [.2]*5, lambda r, n: True))
    assert policies.restart_at_cost(t, 5000) == 1 and policies.restart_at_cost(t, 2500) == pytest.approx(.5)


def test_gate_buys_only_when_diagnosis_pays():
    rng = np.random.default_rng(0)
    def data(d):
        out = []
        for i in range(60):
            k = int(rng.integers(2, 7)); q = [.02]*7; q[k-1] = .88
            out.append(rec(6, k, q, lambda r, n, k=k: r < k, d, f"t{i}"))
        return out
    cheap = policies.evaluate(data(50), .05)["policies"]["value_gate"]
    dear = policies.evaluate(data(60000), .05)["policies"]["value_gate"]
    assert np.mean([v[2] for v in cheap.values()]) > .9 and np.mean([v[2] for v in dear.values()]) < .1


def test_policies_cannot_see_the_fault_label():
    rng = np.random.default_rng(1)
    A = [rec(5, int(rng.integers(1, 6)), list(rng.dirichlet(np.ones(6))), lambda r, n: rng.random() < .5, tid=f"t{i}") for i in range(20)]
    B = [{**r, "fault_step": 1 + r["fault_step"] % 5} for r in A]
    a, b = policies.evaluate(A, .02)["policies"], policies.evaluate(B, .02)["policies"]
    assert all(a[n] == b[n] for n in a if n != "oracle_location")


# ---- pipeline ----
CFG = {**runner.DEFAULTS, "name": "m", "provider": {"type": "mock", "seed": 1}, "tasks_per_domain": 5,
       "limits": {"max_calls": 50000, "max_total_tokens": 10**8}}


@pytest.fixture(scope="module")
def mock_run(tmp_path_factory):
    return runner.run(CFG, tmp_path_factory.mktemp("x") / "mock-a", log=lambda *_: None)


def test_run_is_deterministic_across_workers_and_resumes(mock_run, tmp_path):
    b = runner.run({**CFG, "workers": 8}, tmp_path / "mock-b", log=lambda *_: None)
    for f in ("runs.jsonl", "recoveries.jsonl"):
        assert (mock_run / f).read_bytes() == (b / f).read_bytes()
    lines = (b / "calls.jsonl").read_text().splitlines()
    (b / "calls.jsonl").write_text("\n".join(lines[: len(lines) // 2]) + "\n" + lines[-1][:20])
    msgs = []
    runner.run(CFG, b, log=msgs.append)
    assert (mock_run / "recoveries.jsonl").read_bytes() == (b / "recoveries.jsonl").read_bytes()
    assert 0 < int(msgs[-1].split(". ")[1].split()[0]) < len(lines)


def test_analysis_and_banner(mock_run):
    M = analyze.analyze(mock_run)
    assert (mock_run / "report.md").read_text().startswith("# MOCK OUTPUT")
    u = [d["success"][0] for d in M["dose_response"]]
    assert u[-1] > u[0]
    b = M["break_even"]["all"]
    assert b["estimate"] == pytest.approx(M["break_even_accuracy"], abs=1e-9) and b["interval"][0] <= b["estimate"] <= b["interval"][1]
    assert next(iter(M["hypotheses"])).startswith("primary") and len(M["checks"]) >= 6


def test_planned_comparisons_by_hand():
    # Naming the step always works, a warning works half of the time, no note never does.
    r = [rec(4, 3, [0, 0, 1, 0, 0], lambda r, n: n == "flagged" and r < 3, tid=f"t{i}") for i in range(12)]
    ev = policies.evaluate(r, .02)
    H = analyze.hypotheses(ev, .02)
    assert H["H2: naming the step, beyond the warning"][0] == 1 and H["H2: warning, at the true fault"][0] == 0
    assert H["H2: value of the work saved"][0] == pytest.approx(.04)      # two steps of 1,000 tokens
    assert H["primary: diagnose and trust, minus warned restarts at equal cost"][0] == 1


def test_break_even_interval_by_hand():
    # Right guess: success 1 and 3,000 tokens. Wrong guess: always fails. Restart: success 0.5.
    out = []
    for i in range(10):
        x = rec(4, 3, [.2] * 5, lambda r, n: (r, n) == (2, "flagged"), d=0, tid=f"t{i}")
        for b in x["branches"]:
            if b["r"] == 0 and b["note"] == "plain":
                b["success"] = b["rep"] == 0
        out.append(policies.Table(x))
    b = analyze.break_even_interval(out, 0.0)
    assert b["estimate"] == pytest.approx(.5) and b["interval"] == pytest.approx([.5, .5])


def test_guards(mock_run, tmp_path):
    with pytest.raises(runner.RunError, match="mock"):
        runner.run(CFG, tmp_path / "real")
    with pytest.raises(runner.RunError, match="limit"):
        runner.run({**CFG, "limits": {"max_calls": 5, "max_total_tokens": 10**9}}, tmp_path / "mock-l")
    with pytest.raises(runner.RunError, match="other settings"):
        runner.run({**CFG, "seed": 1}, mock_run)


def test_unusable_model_is_stopped_before_the_expensive_part(tmp_path, monkeypatch):
    from recoverlab import mock
    monkeypatch.setattr(mock.Mock, "_act", lambda self, m, rng: "I think it is 12")
    with pytest.raises(runner.RunError, match="Stopped early"):
        runner.run(CFG, tmp_path / "mock-bad", log=lambda *_: None)
    assert len((tmp_path / "mock-bad/calls.jsonl").read_text().splitlines()) <= 5 * 3 * 5 * 12


def test_records_use_the_same_line_endings_on_every_system(mock_run):
    assert all(b"\r" not in (mock_run / f).read_bytes() for f in ("runs.jsonl", "recoveries.jsonl"))


def test_a_plan_is_written_once_and_kept_on_resume():
    seen = []

    def call(r):
        seen.append(r)
        text = "1. multiply" if r.meta["stage"] == "plan" else '{"answer": 1}'
        return {"text": text, "prompt_tokens": 10, "completion_tokens": 5, "finish_reason": "stop"}
    full = agent.run_agent(call, MATH, Env(MATH), [], "", 5, 50, 0, plan_tokens=100)
    assert full["plan"] == "1. multiply" and full["calls"] == 2 and full["completion_tokens"] == 10
    assert "Plan made before starting:\n1. multiply" in seen[1].prompt
    step = {"action": {"tool": "calc", "a": 1, "op": "+", "b": 1, "route": "A"}, "shown": "x", "obs": "2"}
    base = {"steps": [step, step], "fault": None, "answer": 1, "answered": True, "plan": "OLD PLAN"}
    seen.clear()
    agent.branch(call, MATH, base, 1, "plain", 5, 50, 0, 100)
    assert len(seen) == 1 and "OLD PLAN" in seen[0].prompt            # resumed: keeps the plan, pays nothing for it
    seen.clear()
    agent.branch(call, MATH, base, 0, "generic", 5, 50, 0, 100)
    assert len(seen) == 2 and "OLD PLAN" not in seen[1].prompt and agent.GENERIC in seen[0].prompt   # restarted: plans again


def test_practice_gate(tmp_path, monkeypatch):
    lines = []
    ok = runner.practice({**CFG, "provider": {"type": "mock", "p_slip": 0.0}}, tmp_path / "mock-p", n=4, log=lines.append)
    assert ok["passed"] and ok["success"] == 1 and "100%" in lines[-2] and (tmp_path / "mock-p/progress.log").exists()
    bad = runner.practice({**CFG, "provider": {"type": "mock", "p_slip": 0.9}}, tmp_path / "mock-q", n=4, log=lambda *_: None)
    assert not bad["passed"]


def test_edited_records_are_rejected(tmp_path):
    p = runner.run({**CFG, "tasks_per_domain": 1}, tmp_path / "mock-e", log=lambda *_: None)
    with open(p / "recoveries.jsonl", "a") as f:
        f.write("{}\n")
    with pytest.raises(ValueError, match="changed"):
        analyze.analyze(p)


def test_http_client_sends_no_answers_and_retries():
    seen = []
    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append(self.rfile.read(int(self.headers["Content-Length"])).decode())
            code = 503 if len(seen) == 1 else 200
            body = json.dumps({"model": "m", "choices": [{"message": {"content": "hi"}, "finish_reason": "stop"}],
                               "usage": {"prompt_tokens": 3, "completion_tokens": 1}}).encode()
            self.send_response(code); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        def log_message(self, *a): pass
    s = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start()
    c = OpenAICompatible(f"http://127.0.0.1:{s.server_port}/v1", "m", sleep=lambda _: None)
    r = c.generate(Request("q", 5, meta={"task": MATH, "secret": "SECRET-GOLD"}))
    s.shutdown()
    assert r.text == "hi" and len(seen) == 2 and "SECRET" not in seen[1] and set(json.loads(seen[1])) == {"model", "messages", "max_tokens", "temperature", "seed"}


def test_two_model_servers_share_the_work_and_keep_the_identity(monkeypatch):
    import http.server, json, threading
    hits = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            hits.append(self.server.server_port)
            time.sleep(.03)
            b = json.dumps({"choices": [{"message": {"content": "x"}}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}}).encode()
            self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

        def log_message(self, *a):
            pass
    import time
    from concurrent.futures import ThreadPoolExecutor
    s = [http.server.ThreadingHTTPServer(("127.0.0.1", 0), H) for _ in range(2)]
    for x in s:
        threading.Thread(target=x.serve_forever, daemon=True).start()
    base = f"http://localhost:{s[0].server_port}/v1"
    alone = OpenAICompatible(base, "m").identity
    monkeypatch.setenv("RECOVERLAB_EXTRA_PORTS", str(s[1].server_port))
    c = OpenAICompatible(base, "m")
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda i: c.generate(Request(str(i), 5)), range(40)))
    assert c.identity == alone and len(hits) == 40 and all(hits.count(x.server_port) >= 12 for x in s)
    for x in s:
        x.shutdown()


def test_a_note_stands_once_at_the_resume_point():
    t = envs.make_task("math", 0, 1)
    step = lambda k: {"shown": f"S{k}", "obs": f"R{k}"}
    first = agent.render(t, [step(1)], "NOTE\n", at=1)
    assert first == agent.render(t, [step(1)], "NOTE\n") and first.endswith("NOTE\nStep 2:")
    later = agent.render(t, [step(1), step(2), step(3)], "NOTE\n", at=1)
    assert later.count("NOTE") == 1 and later.index("R1") < later.index("NOTE") < later.index("S2") and later.endswith("R3\n\nStep 4:")
    assert agent.render(t, [step(1), step(2)], "", at=1) == agent.render(t, [step(1), step(2)])

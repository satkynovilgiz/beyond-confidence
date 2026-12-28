"""The agent loop, the failure notes and the diagnoser."""
from __future__ import annotations

import json
import re

from .envs import TOOL_DOC, Env, Fault, Task, replay
from .providers import Request

RULES = """Solve the task by using tools. Reply with exactly ONE JSON object and nothing else.
Begin it with a "thought" of one or two short sentences: what is still missing, and what this step does.
Use one tool call per reply. If a result is an error, read it and change the request. Do not do arithmetic yourself; use calc when it is available.
Tools:
{tools}
Route "A" is the normal route. Route "B" is an independent backup for the same tool.
When the task is complete, reply {finish}

Task: {question}
"""
FINISH = {"math": '{"thought": "...", "answer": NUMBER}', "science": '{"thought": "...", "answer": NUMBER}',
          "planning": '{"thought": "...", "answer": "done"}'}

GENERIC = ("Note: an earlier attempt at this task failed. Tools sometimes return a wrong result without an error. "
           "Check important results with route B.\n")
FLAGGED = ("Note: an earlier attempt failed. The step taken at this point was judged to be the cause:\n"
           "  {action}\n  Result: {obs}\nThat result may be wrong, or the step may be a mistake. Choose the next step carefully. "
           "If you repeat this request, use route B.\n")
RECONSIDER = "Note: you gave the answer {answer}, and it was checked and is wrong. Find the problem, fix it, then answer again.\n"

OUT_OF_STEPS = "Note: you ran out of steps without finishing. Find the problem, fix it, then answer.\n"

DIAGNOSE = """An agent tried the task below and failed. Exactly one step may have caused the failure: a wrong tool result or a wrong action.
Task: {question}
{steps}
Final answer: {answer}

For each step, estimate the probability that it is the FIRST step that went wrong. Use "answer" if all steps are right and only the final answer is wrong.
Reply with one JSON object only, for example {{"1": 0.1, "2": 0.7, "answer": 0.2}}"""


def dumps(a) -> str:
    return json.dumps(a, ensure_ascii=False)


def parse_action(text: str) -> dict | None:
    """First balanced JSON object in the reply."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", text):
        try:
            o, _ = dec.raw_decode(text[m.start():])
        except json.JSONDecodeError:
            continue
        if isinstance(o, dict):
            return unwrap(o)
    return None


def unwrap(o: dict) -> dict:
    """Models often wrap an action in the format they were trained on. The content is the same action."""
    for k in ("tool_call", "function_call", "action"):
        if set(o) - {"thought"} == {k} and isinstance(o[k], dict):
            o = o[k]
    if "tool" not in o and isinstance(o.get("name"), str) and isinstance(o.get("arguments"), dict):
        o = {"tool": o["name"], **o["arguments"]}
    return o


def render(task: Task, steps: list[dict], note: str = "") -> str:
    s = RULES.format(tools=TOOL_DOC[task.domain], finish=FINISH[task.domain], question=task.question)
    for i, x in enumerate(steps, 1):
        s += f"\nStep {i}: {x['shown']}\nResult {i}: {x['obs']}"
    return s + "\n\n" + note + f"Step {len(steps) + 1}:"


def run_agent(call, task: Task, env: Env, prefix: list[dict], note: str, max_steps: int, max_tokens: int, seed: int,
              meta: dict | None = None) -> dict:
    """Continue from `prefix` until an answer or the step limit. Only new calls are counted."""
    steps, out = list(prefix), {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0}
    answer, truncated = None, 0
    while len(steps) < max_steps:
        r = call(Request(render(task, steps, note), max_tokens, 0.7, seed,
                         {"stage": "act", "task": task, "steps": steps, "note": note, "env": env, **(meta or {})}))
        out["calls"] += 1
        out["prompt_tokens"] += r["prompt_tokens"]
        out["completion_tokens"] += r["completion_tokens"]
        truncated += r["finish_reason"] == "length"
        a = parse_action(r["text"])
        if a is not None and "answer" in a and "tool" not in a:
            answer = a["answer"]
            break
        steps.append({"action": a, "shown": dumps(a) if a is not None else r["text"].strip()[:150].replace("\n", " "),
                      "obs": env.step(a)})
    return {**out, "steps": steps, "answer": answer, "answered": answer is not None, "truncated": truncated,
            "success": answer is not None and env.success(answer)}


def branch(call, task: Task, base: dict, r: int, note_kind: str, max_steps: int, max_tokens: int, seed: int) -> dict:
    """Keep the first r steps of a failed run, undo the rest, and try again."""
    steps = base["steps"]
    f = base["fault"]
    fault = Fault(**f) if f and f["step"] is not None else None
    env = replay(task, fault, [s["action"] for s in steps[:r]])
    if note_kind == "generic":
        note = GENERIC
    elif note_kind == "flagged" and r < len(steps):
        note = FLAGGED.format(action=steps[r]["shown"], obs=steps[r]["obs"])
    elif note_kind == "reconsider":
        note = RECONSIDER.format(answer=dumps(base["answer"])) if base["answered"] else OUT_OF_STEPS
    elif note_kind == "plain":
        note = ""
    else:
        raise ValueError((note_kind, r))
    res = run_agent(call, task, env, steps[:r], note, r + max_steps, max_tokens, seed, {"base": base, "r": r})
    return {k: res[k] for k in ("calls", "prompt_tokens", "completion_tokens", "success", "answered", "truncated")} | {
        "n_new_steps": len(res["steps"]) - r, "fault_returned": env.hits, "answer": res["answer"],
        "new_steps": [[s["shown"], s["obs"]] for s in res["steps"][r:]]}


def branch_cells(T: int) -> list[tuple[int, str]]:
    """Every rollback point under three notes: none, a general warning, and a pointer to the suspected step.
    The general warning is the control that separates knowing THAT something failed from knowing WHERE."""
    return ([(r, "plain") for r in range(T)] + [(r, "flagged") for r in range(T)] + [(r, "generic") for r in range(T)] + [(T, "reconsider")])


def parse_posterior(text: str, T: int) -> list[float] | None:
    """Probabilities for steps 1..T and then the final answer. None if unusable."""
    o = parse_action(text)
    if not o:
        return None
    q = []
    for k in [str(i) for i in range(1, T + 1)] + ["answer"]:
        try:
            v = float(o.get(k, 0))
        except (TypeError, ValueError):
            return None
        if not v >= 0 or v == float("inf"):
            return None
        q.append(v)
    s = sum(q)
    return [v / s for v in q] if s > 0 else None


def diagnose(call, task: Task, base: dict, max_tokens: int, seed: int) -> dict:
    lines = "\n".join(f"Step {i}: {x['shown']}\nResult {i}: {x['obs']}" for i, x in enumerate(base["steps"], 1))
    p = DIAGNOSE.format(question=task.question, steps=lines,
                        answer=dumps(base["answer"]) + " (checked: wrong)" if base["answered"] else "none, it ran out of steps")
    r = call(Request(p, max_tokens, 0.0, seed, {"stage": "diagnose", "base": base, "task": task}))
    T = len(base["steps"])
    q = parse_posterior(r["text"], T)
    return {"posterior": q or [1 / (T + 1)] * (T + 1), "parsed": q is not None, "calls": 1,
            "prompt_tokens": r["prompt_tokens"], "completion_tokens": r["completion_tokens"]}

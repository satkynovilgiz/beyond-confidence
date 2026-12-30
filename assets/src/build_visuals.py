"""Draw the README banner, architecture and method diagrams: one ink, greys and one accent.
Needs Chrome or Chromium and the Inter font. Usage: python assets/src/build_visuals.py"""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
CHROME = os.environ.get("CHROME") or next(filter(None, map(shutil.which, ("google-chrome", "chromium", "chromium-browser"))), None)
INK, ACCENT, GREY, MID, PALE = "#17191C", "#0F6B54", "#62676E", "#9BA0A6", "#D3D6D9"
# k kept, f faulty, t built on the fault, r done again
LOOK = {"k": ("#fff", MID, INK), "f": (INK, INK, "#fff"), "t": (PALE, PALE, INK), "r": (ACCENT, ACCENT, "#fff")}


def text(x, y, s, size=24, fill=INK, weight=400, anchor="start", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}" {extra}>{s}</text>'


def line(x1, y1, x2, y2, col=INK, w=1.6):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="{w}"/>'


def arrow(x1, y1, x2, y2, col=INK):
    dx, dy = (9, 0) if y1 == y2 else (0, 9)
    return line(x1, y1, x2, y2, col) + f'<path d="M{x2 - dx - dy * .6} {y2 - dy - dx * .6}L{x2} {y2}L{x2 - dx + dy * .6} {y2 - dy + dx * .6}" fill="none" stroke="{col}" stroke-width="1.6"/>'


def steps(x, y, states, d=44, gap=12):
    out = ""
    for i, s in enumerate(states):
        f, st, tx = LOOK[s]
        cx = x + i * (d + gap) + d / 2
        out += f'<circle cx="{cx}" cy="{y + d / 2}" r="{d / 2 - 1}" fill="{f}" stroke="{st}" stroke-width="2"/>' + text(cx, y + d / 2 + 8, i + 1, 22, tx, 500, "middle")
    return out


def banner():
    say = 'letter-spacing="-2.6"'
    return 1600, 480, (text(0, 34, "Beyond Confidence", 34, INK, 500) + text(0, 76, "Adaptive Verification and Error Recovery in Autonomous LLM Agents", 26, GREY)
                       + text(1600, 34, "Ilgiz Satkynov", 26, INK, 500, "end") + text(1600, 76, "Cohere Labs Community", 26, GREY, 400, "end")
                       + text(-5, 238, "Knowing where an AI agent failed is", 84, INK, 500, extra=say)
                       + text(-5, 338, "not always worth the cost of finding out.", 84, INK, 500, extra=say)
                       + steps(0, 416, "kkfttt") + text(362, 446, "good steps, a silent fault, and work built on it", 23, GREY))


def architecture():
    b = ""
    cols = (("Tasks and faults", "envs.py", ("72 tasks in maths, science", "and planning"), ("5 runs each: 1 clean, 4 with", "one silent wrong tool result")),
            ("Agent and model", "agent.py, providers.py", ("Thought, action, tool result,", "up to 12 steps"), ("Qwen3-14B on vLLM, with", "every call saved")),
            ("Recovery laboratory", "runner.py", ("An exact checker finds", "272 failures; 90 are studied"), ("One diagnosis each, then new", "attempts from every step")))
    for i, (t, code, p, q) in enumerate(cols):
        x = i * 560
        b += line(x, 2, x + 480, 2) + text(x, 48, t, 32, INK, 500) + text(x, 84, code, 22, GREY)
        for j, para in enumerate((p, q)):
            b += "".join(text(x, 142 + j * 88 + k * 34, s, 25) for k, s in enumerate(para))
        if i:
            b += arrow(x - 62, 40, x - 18, 40, ACCENT)
    b += arrow(1360, 292, 1360, 344, ACCENT) + line(0, 366, 1600, 366) + text(0, 412, "Analysis", 32, INK, 500)
    for i, (t, s, code) in enumerate((("Recorded data", "every attempt", "results/"), ("Policies", "12 ways to recover", "policies.py"),
                                      ("Statistics", "95% intervals over tasks", "analyze.py"), ("Paper and poster", "the same numbers", "paper/, poster/"))):
        x = i * 420
        b += text(x, 474, t, 25, INK, 500) + text(x, 508, s, 25) + text(x, 542, code, 22, GREY)
        if i:
            b += arrow(x - 70, 466, x - 26, 466, ACCENT)
    return 1600, 552, b


def method():
    b = line(0, 2, 1600, 2) + text(0, 48, "1", 32, GREY, 500) + text(40, 48, "Take a failed run whose fault is known", 32, INK, 500) + steps(40, 82, "kkfttt", 50, 14)
    for i, (s, t) in enumerate((("k", "good step"), ("f", "silent wrong tool result"), ("t", "built on the wrong result"))):
        f, st, _ = LOOK[s]
        x = (560, 730, 1040)[i]
        b += f'<circle cx="{x}" cy="107" r="10" fill="{f}" stroke="{st}" stroke-width="2"/>' + text(x + 22, 115, t, 24, GREY)
    b += line(0, 180, 1020, 180) + text(0, 226, "2", 32, GREY, 500) + text(40, 226, "Try again from every step", 32, INK, 500)
    for i, (r, t) in enumerate((("rrrrrr", "Restart"), ("krrrrr", "Keep 1"), ("kkrrrr", "Keep 1 and 2"), ("kkfrrr", "Keep 1 to 3"), ("kkftrr", "Keep 1 to 4"), ("kkfttr", "Keep 1 to 5"), ("kkfttt", "Keep all"))):
        y = 258 + i * 58
        b += text(40, y + 31, t, 24, ACCENT if i == 2 else INK, 500 if i == 2 else 400) + steps(232, y, r)
    b += text(610, 405, "Fault gone, good work saved", 24, ACCENT, 500)
    b += f'<circle cx="620" cy="280" r="10" fill="{ACCENT}"/>' + text(642, 288, "done again", 24, GREY)
    b += text(610, 500, "Every start is tried with", 24, INK, 500) + "".join(text(610, 538 + i * 36, s, 24, GREY) for i, s in enumerate(("no note", "a general warning", "a pointer to one step")))
    x = 1100
    b += line(x, 180, 1600, 180) + text(x, 226, "3", 32, GREY, 500) + text(x + 40, 226, "Compare fairly", 32, INK, 500)
    y = 290
    for t, ls in (("Same attempts", ("Every policy is scored on", "the same recorded attempts.")), ("Same price", ("Diagnosis tokens are paid for,", "and rivals get equal tokens.")),
                  ("Any accuracy", ("The fault is known, so a diagnosis", "that is right 0% to 100% of the", "time can be replayed."))):
        b += text(x + 40, y, t, 24, INK, 500) + "".join(text(x + 40, y + 36 + i * 33, s, 24, GREY) for i, s in enumerate(ls))
        y += 72 + 33 * len(ls)
    return 1600, 660, b


def main():
    pad = 40
    for draw in (banner, architecture, method):
        w, h, body = draw()
        W, H = w + 2 * pad, h + 2 * pad
        page = (f'<!doctype html><meta charset=utf-8><style>body{{margin:0}}svg{{display:block}}</style><svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
                f'viewBox="{-pad} {-pad} {W} {H}" font-family="Inter, DejaVu Sans, sans-serif"><rect x="{-pad}" y="{-pad}" width="{W}" height="{H}" fill="#fff"/>{body}</svg>')
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "p.html"
            f.write_text(page, encoding="utf-8")
            subprocess.run([CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                            f"--window-size={W},{H}", f"--screenshot={HERE / (draw.__name__ + '.png')}", f.as_uri()], check=True, capture_output=True)


if __name__ == "__main__":
    main()

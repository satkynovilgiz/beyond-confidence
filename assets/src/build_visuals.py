"""Draw the README banner, architecture and method diagrams. Needs Chrome or Chromium and the Inter font.
Usage: python assets/src/build_visuals.py"""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
CHROME = os.environ.get("CHROME") or next(filter(None, map(shutil.which, ("google-chrome", "chromium", "chromium-browser"))), None)
NAVY, TEAL, CYAN, ORANGE, RUST, GREY = "#14305E", "#1B8A7A", "#4FC3D9", "#D9782D", "#A8480F", "#566274"
KEPT, FAULT, TAINT, REDO = "#CFE8E4", ORANGE, "#FBE3D2", NAVY


def text(x, y, s, size=24, fill=NAVY, weight=400, anchor="start", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}" {extra}>{s}</text>'


def rect(x, y, w, h, fill="#fff", stroke="none", r=8, sw=2, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>'


def line(x1, y1, x2, y2, col=NAVY, w=3, arrow=True, dash=""):
    m = f'marker-end="url(#a{col[1:]})"' if arrow else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="{w}" {m} stroke-dasharray="{dash}"/>'


def strip(x, y, states, w=52, h=40, gap=12, numbers=True, size=22):
    """Trajectory strip: k kept, f faulty, t built on the fault, r redone, g redone with a pointer, o open."""
    look = {"k": (KEPT, TEAL, NAVY), "f": (FAULT, RUST, "#231005"), "t": (TAINT, ORANGE, RUST), "r": (REDO, REDO, "#fff"),
            "g": (TEAL, TEAL, "#fff"), "o": ("none", "#6F89B5", "#fff")}
    out = []
    for i, s in enumerate(states):
        f, st, tx = look[s]
        px = x + i * (w + gap)
        if i:
            out.append(line(px - gap, y + h / 2, px, y + h / 2, "#93A0B3", 3, False))
        out.append(rect(px, y, w, h, f, st, 8, 2.5))
        if numbers:
            out.append(text(px + w / 2, y + h / 2 + size * .36, i + 1, size, tx, 600, "middle"))
    return "".join(out)


def stage(x, y, w, h, n, title, col):
    return (rect(x, y, w, h, "#fff", col, 18, 3, 'stroke-dasharray="11 8"') + f'<circle cx="{x + 38}" cy="{y + 42}" r="19" fill="{col}"/>'
            + text(x + 38, y + 51, n, 25, "#fff", 700, "middle") + text(x + 70, y + 51, title, 28, col, 700))


def svg(w, h, body, bg="#fff"):
    marks = "".join(f'<marker id="a{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>'
                    for c in (NAVY, TEAL, ORANGE, RUST, GREY, CYAN))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Inter, DejaVu Sans, sans-serif">'
            f'<defs>{marks}<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0D2247"/><stop offset="1" stop-color="#1A3F73"/></linearGradient></defs>{rect(0, 0, w, h, bg, r=0)}{body}</svg>')


def banner():
    b = [text(80, 142, "Beyond Confidence", 86, "#fff", 700, extra='letter-spacing="-2"'),
         text(82, 204, "Adaptive Verification and Error Recovery", 35, "#CFE9F1"), text(82, 250, "in Autonomous LLM Agents", 35, "#CFE9F1"),
         f'<rect x="82" y="306" width="70" height="6" rx="3" fill="{CYAN}"/>',
         text(82, 366, "Ilgiz Satkynov", 30, "#fff", 600), text(82, 406, "Cohere Labs Community", 27, "#CFE9F1")]
    x0 = 985
    b.append(text(x0, 92, "An agent fails at step 3", 25, "#fff", 600))
    b.append(strip(x0, 112, "kkfttt", 70, 52, 14, size=25))
    for i, (s, name) in enumerate((("rrrrrr", "Restart"), ("kkgggg", "Diagnose, and get it right"), ("kkftrr", "Diagnose, and miss it"))):
        y = 236 + i * 88
        if s[0] == "r":
            for j in range(6):
                b.append(rect(x0 + j * 84, y, 70, 32, "#fff", "#fff", 7) + (line(x0 + j * 84 - 14, y + 16, x0 + j * 84, y + 16, "#93A0B3", 3, False) if j else ""))
        else:
            b.append(strip(x0, y, s, 70, 32, 14, False) if "r" not in s else strip(x0, y, s[:4], 70, 32, 14, False)
                     + "".join(line(x0 + j * 84 - 14, y + 16, x0 + j * 84, y + 16, "#93A0B3", 3, False) + rect(x0 + j * 84, y, 70, 32, "#fff", "#fff", 7) for j in (4, 5)))
        b.append(text(x0, y - 12, name, 23, "#CFE9F1"))
    return 1600, 470, "".join(b), "url(#bg)"


def architecture():
    b = []
    def box(x, y, w, h, title, lines, col=NAVY, fill="#F3F6FB", code=None):
        b.append(rect(x, y, w, h, fill, col, 12, 2) + text(x + 20, y + 38, title, 25, col, 700))
        for i, s in enumerate(lines):
            b.append(text(x + 20, y + 72 + i * 31, s, 23))
        if code:
            b.append(text(x + 20, y + h - 18, code, 21, GREY, 400, extra='font-family="DejaVu Sans Mono, monospace"'))
    b.append(stage(20, 20, 470, 560, "A", "Tasks and faults", NAVY))
    box(48, 96, 414, 190, "72 synthetic tasks", ["24 maths, 24 science, 24 planning", "Each has one exact answer"], code="envs.py")
    box(48, 316, 414, 236, "5 runs of each task", ["1 clean run", "4 with one silent wrong tool result:", "early or late, one-time or repeating"], ORANGE, "#FDF3EC", "envs.py")
    b.append(stage(565, 20, 470, 560, "B", "Agent and model", TEAL))
    box(593, 96, 414, 190, "Tool-using agent", ["Thought, action, tool result", "Up to 12 steps"], TEAL, "#EDF7F5", "agent.py")
    box(593, 316, 414, 236, "Language model", ["Qwen3-14B, 4-bit, on vLLM", "Every call saved, so a run", "can stop and continue"], TEAL, "#EDF7F5", "providers.py, runner.py")
    b.append(line(790, 290, 790, 312, TEAL) + line(815, 312, 815, 290, TEAL))
    b.append(stage(1110, 20, 470, 560, "C", "Recovery laboratory", NAVY))
    box(1138, 96, 414, 190, "Exact checker", ["272 failed runs found", "90 studied, 30 in each domain"], NAVY, code="runner.py")
    box(1138, 316, 414, 236, "Diagnose, then replay", ["One diagnosis of each failure", "New attempts from every step,", "with and without notes"], NAVY, code="runner.py")
    b.append(line(1345, 290, 1345, 312))
    b.append(line(494, 190, 559, 190) + line(1039, 190, 1104, 190))
    b.append(stage(20, 650, 1560, 250, "D", "Analysis", TEAL))
    b.append(line(1345, 584, 1345, 644))
    cells = [("Recorded data", ["runs.jsonl", "recoveries.jsonl.gz"], "results/"), ("Replay of policies", ["12 ways to recover,", "all tokens charged"], "policies.py"),
             ("Statistics", ["95% intervals from", "resampling tasks"], "analyze.py"), ("Paper", ["Same numbers in tables,", "figures and text"], "paper/")]
    for i, (t, l, c) in enumerate(cells):
        x = 48 + i * 384
        box(x, 718, 352, 160, t, l, TEAL, "#EDF7F5", c)
        if i:
            b.append(line(x - 30, 798, x - 4, 798, TEAL))
    return 1600, 920, "".join(b), "#fff"


def method():
    b = [stage(20, 20, 1560, 190, "1", "Take a failed run whose fault is known", ORANGE)]
    b.append(strip(90, 104, "kkfttt", 100, 58, 26, size=26))
    b.append(line(820, 133, 866, 133, RUST) + rect(874, 104, 200, 58, "#fff", RUST, 10, 2.5) + text(974, 142, "Wrong answer", 25, RUST, 600, "middle"))
    for i, (f, st, s) in enumerate(((KEPT, TEAL, "Good step"), (FAULT, RUST, "Silent wrong tool result"), (TAINT, ORANGE, "Built on the wrong result"))):
        b.append(rect(1140, 76 + i * 42, 34, 26, f, st, 6, 2) + text(1190, 98 + i * 42, s, 24))
    b.append(line(570, 214, 570, 256))
    b.append(stage(20, 262, 1090, 560, "2", "Try again from every step", NAVY))
    rows = ["rrrrrr", "krrrrr", "kkrrrr", "kkfrrr", "kkftrr", "kkfttr", "kkfttt"]
    lab = ["Restart", "Keep 1", "Keep 1 and 2", "Keep 1 to 3", "Keep 1 to 4", "Keep 1 to 5", "Keep all"]
    for i, (r, l) in enumerate(zip(rows, lab)):
        y = 344 + i * 65
        if i == 2:
            b.append(rect(44, y - 10, 636, 60, "#EDF7F5", TEAL, 10, 2))
        b.append(text(60, y + 28, l, 24, NAVY, 600 if i in (0, 2) else 400) + strip(258, y, r, 56, 40, 12))
    b.append(text(720, 502, "Fault gone,", 24, TEAL, 700) + text(720, 532, "good work saved", 24, TEAL, 700))
    b.append(line(714, 494, 686, 494, TEAL))
    b.append(text(720, 360, "Dark blue steps", 24, NAVY, 700) + text(720, 391, "are done again", 24))
    b.append(text(720, 590, "Every start is tried with", 24, NAVY, 700))
    for i, (s, t) in enumerate((("no note", "#fff"), ("a general warning", "#fff"), ("a pointer to one step", "#fff"))):
        b.append(rect(720, 610 + i * 56, 350, 44, t, NAVY, 22, 2) + text(895, 640 + i * 56, s, 24, NAVY, 400, "middle"))
    b.append(line(1114, 540, 1156, 540))
    b.append(stage(1162, 262, 418, 560, "3", "Compare fairly", TEAL))
    y = 368
    for t, ls in (("Same attempts", ["Every policy is scored on", "the same recorded attempts"]), ("Same price", ["Diagnosis tokens are paid for;", "rivals get equal tokens"]),
                  ("Any accuracy", ["The fault is known, so a", "locator that is right 0% to", "100% of the time can be", "replayed"])):
        b.append(f'<rect x="1190" y="{y - 24}" width="6" height="{34 + 31 * len(ls)}" rx="3" fill="{TEAL}"/>' + text(1212, y, t, 25, TEAL, 700))
        for i, s in enumerate(ls):
            b.append(text(1212, y + 33 + i * 31, s, 23))
        y += 72 + 31 * len(ls)
    return 1600, 842, "".join(b), "#fff"


def main():
    for name, draw in (("banner", banner), ("architecture", architecture), ("method", method)):
        w, h, body, bg = draw()
        with tempfile.TemporaryDirectory() as d:
            page = Path(d) / "p.html"
            page.write_text(f"<!doctype html><meta charset=utf-8><style>body{{margin:0}}svg{{display:block}}</style>{svg(w, h, body, bg)}", encoding="utf-8")
            subprocess.run([CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                            f"--window-size={w},{h}", f"--screenshot={HERE / (name + '.png')}", page.as_uri()], check=True, capture_output=True)
        print(f"assets/{name}.png")


if __name__ == "__main__":
    main()

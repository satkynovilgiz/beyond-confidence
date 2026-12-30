"""Build the posters. Every measured number is read from results/second_run/, none is typed in.
Usage: python poster/src/build.py      (needs Chrome, poppler, the Inter font, matplotlib, pillow and segno)
An approved logo is placed, unchanged, if it is saved as assets/brand/logo.svg, logo.png or logo.webp."""
import base64
import collections
import gzip
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import segno

HERE, OUT = Path(__file__).resolve().parent, Path(__file__).resolve().parents[1]
ROOT = OUT.parent
RUN = ROOT / "results" / "second_run"
M = json.load(open(RUN / "metrics.json"))
REPO = "https://github.com/satkynovilgiz/beyond-confidence"
CHROME = os.environ.get("CHROME") or next(filter(None, map(shutil.which, ("google-chrome", "chromium", "chromium-browser"))), None)
INK, ACCENT, GREY, MID, PALE = "#17191C", "#0F6B54", "#62676E", "#9BA0A6", "#D3D6D9"


# ---------- numbers ----------
def num(v, digits=1, sign=True):
    return (f"{100 * v:+.{digits}f}" if sign else f"{100 * v:.{digits}f}").replace("-", "−")


def interval(v, digits=1, sign=True):
    return f"{num(v[1], digits, sign)} to {num(v[2], digits, sign)}"


def blame():
    c = collections.Counter()
    for row in gzip.open(RUN / "recoveries.jsonl.gz", "rt", encoding="utf-8"):
        r = json.loads(row)
        if r["fault_step"]:
            q, f = r["diagnosis"]["posterior"], r["fault_step"]
            k = max(range(len(q)), key=q.__getitem__) + 1
            c["right" if k == f else "answer" if k > r["T"] else "later" if k > f else "earlier"] += 1
    return c


def first_attempts(kind):
    v = [x for k, x in M["first_attempts"].items() if k.endswith(kind)]
    return round(sum(x["n"] * x["success"] for x in v)), sum(x["n"] for x in v)


B, P = blame(), M["policies"]
H = next(v for k, v in M["hypotheses"].items() if k.startswith("primary"))
(ok_c, n_c), (ok_f, n_f) = first_attempts("clean"), first_attempts("faulted")
EVEN, LOC = M["break_even"]["all"], M["locator"]
THEORY = [r.split(",") for r in (ROOT / "results/theory/break_even.csv").read_text().replace('"', "").replace("steps, ", "steps; ").splitlines()[1:]]
V = dict(calls=f"{M['run']['calls']:,}", tokens=f"{M['run']['tokens'] / 1e6:.1f} million", fails=M["run"]["n_failures_studied"], known=LOC["n_injected"],
         right=num(LOC["top1"][0], 1, False), chance=num(LOC["chance"], 1, False), primary=num(H[0]), primary_ci=interval(H), even=num(EVEN["estimate"], 0, False),
         even_ci=f"{num(EVEN['interval'][0], 0, False)}% to {num(EVEN['interval'][1], 0, False)}%", clean=f"{100 * ok_c / n_c:.0f}", faulty=f"{100 * ok_f / n_f:.0f}",
         price=f"{LOC['tokens']:.0f}", share=f"{100 * LOC['tokens_as_share_of_restart']:.0f}", gate=num(P["value_gate"]["utility_minus_restart"][0]),
         gate_ci=interval(P["value_gate"]["utility_minus_restart"]), answer=B["answer"], later=B["later"], earlier=B["earlier"], hit=B["right"],
         perfect=num(M["dose_response"][-1]["utility_minus_restart"][0]), ok_c=ok_c, n_c=n_c, ok_f=ok_f, n_f=n_f)


# ---------- drawing ----------
def T(x, y, s, size=9.2, fill=INK, w=400, a="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{w}" text-anchor="{a}">{s}</text>'


def R(x, y, w, h, fill="none", stroke="none", r=0, sw=.6):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def svg(w, h, body):
    return f'<svg viewBox="0 0 {w} {h}" style="width:100%;display:block;overflow:visible">{body}</svg>'


# k kept, f faulty, t built on the fault, r done again
LOOK = {"k": ("#fff", MID, INK), "f": (INK, INK, "#fff"), "t": (PALE, PALE, INK), "r": (ACCENT, ACCENT, "#fff")}


def step(x, y, s, n, d=15):
    f, st, tx = LOOK[s]
    return f'<circle cx="{x + d / 2}" cy="{y + d / 2}" r="{d / 2 - .4}" fill="{f}" stroke="{st}" stroke-width=".8"/>' + T(x + d / 2, y + d / 2 + 3.1, n, 8.8, tx, 500, "middle")


def example():
    """Run math-018/early-transient, one of the 90 studied failures, read from the recorded data."""
    run = next(r for r in map(json.loads, open(RUN / "runs.jsonl", encoding="utf-8")) if r["run_id"] == "math-018/early-transient")
    name = ["Lamps made", "Income", "Materials", "Less materials", "Less rent"]
    k, out, ops, kinds = run["fault"]["step"], "", {"*": "×", "-": "−", "+": "+"}, "kfktt"
    for i, s in enumerate(run["steps"]):
        a, y, bad = s["action"], i * 20, i + 1 == k
        out += step(0, y, kinds[i], i + 1) + T(23, y + 10.7, name[i], 9.4, INK, 500 if bad else 400)
        out += T(153, y + 10.7, f"{a['a']} {ops[a['op']]} {a['b']} =", 9.4, GREY, 400, "end") + T(157, y + 10.7, s["obs"], 9.4, INK, 500 if kinds[i] != "k" else 400)
        if bad:
            true = eval(f"{a['a']}{a['op']}{a['b']}")                       # two integers and one operator from the recorded step
            out += T(250, y + 10.7, f"not {true}", 9.4, INK, 500, "end")
    err = true - int(run["steps"][k - 1]["obs"])
    y = 5 * 20 + 3
    out += R(0, y, 250, .6, INK) + T(0, y + 13.5, "Answer", 9.4, GREY) + T(157, y + 13.5, run["answer"], 9.4, INK, 500)
    out += T(250, y + 13.5, f"not {int(run['answer']) + err}", 9.4, INK, 500, "end")
    return svg(250, y + 16, out)


def choice():
    out = ""
    for i, (s, t, d) in enumerate((("rrrrr", "Restart", "Repeat all the work"), ("krrrr", "Diagnose, right", "Save work, gain a hint"), ("kftrr", "Diagnose, wrong", "Pay, and keep the fault"))):
        y = i * 28
        out += "".join(step(j * 19, y + 1.5, c, j + 1) for j, c in enumerate(s)) + T(110, y + 7, t, 9.6, INK, 500) + T(110, y + 18.4, d, 9, GREY)
    return svg(250, 76, out)


def pipeline():
    rows = (("72 tasks", "maths, science, planning"), ("One planted fault", "a silent wrong tool result"), (f"{V['fails']} failed runs", f"true fault known in {V['known']}"),
            ("New attempts", "from every step of each run"), ("Fair comparison", "at equal token cost"))
    out = ""
    for i, (t, d) in enumerate(rows):
        y = i * 19.5
        out += T(0, y + 9, t, 9.4, INK, 500) + T(104, y + 9, d, 9, GREY)
    return svg(250, 90, out)


def waffle():
    n = sum(B.values())
    return svg(250, 43, "".join(f'<circle cx="{4.2 + (i % 21) * 12.08}" cy="{5 + (i // 21) * 11}" r="3.9" fill="{ACCENT if i < B["right"] else PALE}"/>' for i in range(n)))


def theory():
    out, y = "", 0
    for i, r in enumerate(THEORY):
        if i in (0, 3):
            y += 7 if i else 0
            out += T(0, y + 8, "6 short steps" if i == 0 else "20 long steps", 9.2, INK, 500)
            y += 13
        gain, a = 100 * (float(r[6]) - float(r[5])), 100 * float(r[8])
        out += T(0, y + 8, "a hint adds " + (f"{gain:.0f} points" if gain > .5 else "nothing"), 9, GREY)
        out += R(104, y + 4.4, 118, 1, PALE) + R(104, y + 3.6, 118 * a / 100, 2.6, INK) + T(250, y + 8.2, f"{a:.0f}%", 9.6, INK, 500, "end")
        y += 13
    return svg(250, y, out)


def logo():
    for e, mime in (("svg", "svg+xml"), ("png", "png"), ("webp", "webp")):
        f = ROOT / "assets" / "brand" / f"logo.{e}"
        if f.exists():
            return f'<div class="logo"><img src="data:image/{mime};base64,{base64.b64encode(f.read_bytes()).decode()}" alt="Cohere Labs"></div>'
    return ""


def qr():
    b = io.BytesIO()
    segno.make(REPO, error="q").save(b, kind="svg", scale=4, border=0, dark=INK, light="#ffffff", xmldecl=False, svgns=True, omitsize=True)
    return b.getvalue().decode()


def chart(name):
    s = (HERE / "charts" / f"{name}.svg").read_text()
    return s[s.index("<svg"):].replace('id="', f'id="{name}-').replace('url(#', f'url(#{name}-').replace('href="#', f'href="#{name}-')


# ---------- output ----------
def fonts(folder):
    """Inter as TrueType, so that the PDF embeds real fonts, not Type 3 shapes."""
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import TTFont, newTable
    css = ""
    for family, style, weight in (("Inter", "Regular", 400), ("Inter", "Medium", 500), ("Inter Display", "Regular", 400), ("Inter Display", "Medium", 500)):
        src = subprocess.run(["fc-match", "-f", "%{file}", f"{family}:style={style}"], capture_output=True, text=True, check=True).stdout
        f = TTFont(src)
        if "CFF " in f:
            glyphs, order = f.getGlyphSet(), f.getGlyphOrder()
            quad = {}
            for g in order:
                pen = TTGlyphPen(glyphs)
                glyphs[g].draw(Cu2QuPen(pen, f["head"].unitsPerEm / 2000, reverse_direction=True))
                quad[g] = pen.glyph()
            f["loca"], f["glyf"] = newTable("loca"), newTable("glyf")
            f["glyf"].glyphOrder, f["glyf"].glyphs = order, quad
            del f["CFF "]
            if "VORG" in f:
                del f["VORG"]
            m = f["maxp"]
            m.tableVersion = 0x00010000
            for k in ("maxZones", "maxTwilightPoints", "maxStorage", "maxFunctionDefs", "maxInstructionDefs", "maxStackElements", "maxSizeOfInstructions", "maxComponentElements"):
                setattr(m, k, 1 if k == "maxZones" else 0)
            f["post"].formatType, f["post"].extraNames, f["post"].mapping = 2.0, [], {}
            f.sfntVersion = "\x00\x01\x00\x00"
        path = Path(folder) / f"{family.replace(' ', '')}-{style}.ttf"
        f.save(path)
        css += f"@font-face{{font-family:'{family}';font-weight:{weight};src:url('{path.as_uri()}')}}\n"
    return css


FONTS = ""


def shoot(html, *args):
    with tempfile.TemporaryDirectory() as d:
        page = Path(d) / "p.html"
        page.write_text(html, encoding="utf-8")
        subprocess.run([CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--virtual-time-budget=6000", *args, page.as_uri()],
                       check=True, capture_output=True)


def fill(name):
    from string import Template
    parts = dict(V, example=example(), choice=choice(), pipeline=pipeline(), waffle=waffle(), theory=theory(), logo=logo(), qr=qr(), repo=REPO.split("//")[1],
                 accuracy_chart=chart("accuracy"), faults_chart=chart("faults"), policies_chart=chart("policies"), social_chart=chart("accuracy_social"), fonts=FONTS)
    return Template((HERE / name).read_text(encoding="utf-8")).substitute(parts)


def main():
    global FONTS
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    fast = "--fast" in sys.argv
    if "--keep-charts" not in sys.argv:
        subprocess.run([sys.executable, HERE / "charts.py"], check=True)
    cache = tempfile.TemporaryDirectory()
    FONTS = fonts(cache.name)
    pdf, png = OUT / "poster_A0_landscape.pdf", OUT / "poster_A0_landscape.png"
    shoot(fill("poster_A0_landscape.html"), "--no-pdf-header-footer", f"--print-to-pdf={pdf}")
    subprocess.run(["pdftoppm", "-r", "50" if fast else "300", "-png", "-singlefile", pdf, png.with_suffix("")], check=True)
    shoot(fill("poster_linkedin.html"), "--force-device-scale-factor=2", "--window-size=1080,1350", f"--screenshot={OUT / 'poster_linkedin.png'}")
    if not fast:
        im = Image.open(png).convert("RGB")
        im.save(png, dpi=(300, 300), optimize=True)
        im.resize((2400, round(2400 * im.height / im.width)), Image.LANCZOS).save(OUT / "poster_web.webp", quality=88, method=6)


if __name__ == "__main__":
    main()

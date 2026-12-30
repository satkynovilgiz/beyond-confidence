"""Draft a results section from a finished run, in paper/generated/. The final paper is not changed.

    python paper/make_results.py runs/pilot-qwen3-4b

Mock and partial runs are refused. --test OUTDIR writes a stamped trial copy elsewhere.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
from recoverlab.analyze import LABEL  # noqa: E402


def n(v, sign=False):
    if v is None or v[0] is None:
        return "--"
    f = "{:+.1f}" if sign else "{:.1f}"
    return ("$" + f.format(100 * v[0]) + r"$ {\footnotesize [$" + f.format(100 * v[1]) + "$, $" + f.format(100 * v[2]) + "$]}")


def table(caption, label, cols, head, rows, size="small"):
    return "\n".join([rf"\begin{{table}}[t]\centering\{size}\caption{{{caption}}}\label{{{label}}}", rf"\begin{{tabular}}{{{cols}}}\toprule",
                      head + r"\\\midrule", *[r + r"\\" for r in rows], r"\bottomrule\end{tabular}\end{table}", ""])


def figure(file, width, caption, label):
    return rf"\begin{{figure}}[t]\centering\includegraphics[width={width}\linewidth]{{{file}.pdf}}\caption{{{caption}}}\label{{{label}}}\end{{figure}}" + "\n"


esc = lambda x: x.replace("%", r"\%").replace("_", r"\_")
pc = lambda x: "never pays" if x is None else f"{100*x:.0f}\\%"


def section(M):
    """Numbers only. The interpretation is written by hand after the run has been checked."""
    r, L, P, B = M["run"], M["locator"], M["policies"], M["break_even"]
    H = list(M["hypotheses"].items())
    t = [rf"We ran {esc(', '.join(r['served_models']))} under the protocol: {r['calls']:,} calls and {r['tokens']:,} tokens. "
         rf"Of {r['n_failures_total']} failed runs, {r['n_failures_studied']} were studied. Brackets are 95\% intervals over tasks.", "",
         r"\paragraph{Primary comparison.} " + rf"Diagnosing and trusting the named step, minus warned restarts of equal cost, changed success by {n(H[0][1], True)} points "
         rf"over {H[0][1][3]} failures (Table~\ref{{tab:planned}}).", "",
         r"\paragraph{Locating faults.} " + rf"On {L['n_injected']} injected faults, the most likely step was right {n(L['top1'])}\% of the time. "
         rf"Chance is {100*L['chance']:.1f}\%, and always naming the most common position scores {100*L['best_fixed_guess']:.1f}\%. "
         rf"A diagnosis cost {L['tokens']:.0f} tokens on average, {100*L['tokens_as_share_of_restart']:.0f}\% of a restart.", "",
         r"\paragraph{Accuracy and value.} " + (r"Even a locator that always named the true step did not beat a restart in mean utility"
         if B["all"]["estimate"] is None else rf"Mean utility reached that of a restart at {pc(B['all']['estimate'])} accuracy "
         rf"(95\% interval {pc(B['all']['interval'][0])} to {pc(B['all']['interval'][1])})") + r" (Figure~\ref{fig:dose}, Table~\ref{tab:bemeasured}).", "",
         table("Planned comparisons, in points and paired within failures. Only the first is primary. The others are exploratory and unadjusted.",
               "tab:planned", "p{9.2cm}rr", "Comparison & Difference & Failures", [f"{esc(k)} & {n(v, True)} & {v[3]}" for k, v in H]),
         figure("fig_dose_response", .52, "Measured utility against the accuracy of the diagnosis, on injected faults. Wrong guesses are spread evenly.", "fig:dose"),
         table("Measured break-even accuracy. 0\\% means that any diagnosis pays; 100\\% is the upper limit shown when none does.", "tab:bemeasured", "lrrrr",
               "Failures included & Number & Mean steps & Estimate & 95\\% interval",
               [f"{esc(k)} & {v['n']} & {v['mean_steps']:.1f} & {pc(v['estimate'])} & {pc(v['interval'][0])} to {pc(v['interval'][1])}" for k, v in B.items() if v]),
         figure("fig_resume_point", 1, "Recovery by resume point and note, on injected faults. The general warning separates knowing that something failed from knowing where.", "fig:resume"),
         figure("fig_policies", .68, "Utility of each policy minus a restart.", "fig:policies"),
         table("Recovery policies on the same failures, including the ablations of the candidate. The last two columns compare success with repeated restarts of equal cost.",
               "tab:policies", r"@{}p{3.1cm}@{\hspace{3pt}}r@{\hspace{6pt}}r@{\hspace{6pt}}r@{\hspace{6pt}}r@{\hspace{6pt}}r@{}", "Policy & Recovered (\\%) & Tokens & Utility $-$ restart & vs restarts & vs warned restarts",
               [f"{esc(lab)} & {n(P[k]['success'])} & {P[k]['tokens']:,.0f} & {n(P[k]['utility_minus_restart'], True)} & "
                f"{n(P[k].get('success_minus_restarts_at_same_cost'), True)} & {n(P[k].get('success_minus_warned_restarts_at_same_cost'), True)}"
                for k, lab in LABEL.items() if k in P], "scriptsize"),
         figure("fig_token_value", .62, "How the value placed on tokens changes the ranking. The value fixed before the run is 0.02.", "fig:lambda"),
         table("Why recovery attempts failed. Each failed attempt has one label, in the order shown.", "tab:modes", "lrrrrrr",
               "Note given & Attempts & Failed & Fault kept & Fault returned & Out of steps & New error",
               [k + " & " + " & ".join(f"{x:,}" for x in v.values()) for k, v in M["failure_modes"].items()]),
         "% The author adds an interpretation of H1-H4 here after checking the run."]
    return "\n".join(t) + "\n"


def main():
    a = argparse.ArgumentParser(); a.add_argument("run"); a.add_argument("--test", metavar="OUTDIR")
    x = a.parse_args()
    M = json.loads((Path(x.run) / "metrics.json").read_text())
    if "policies" not in M:
        raise SystemExit("Too few failures were studied to report results.")
    if x.test:
        out = Path(x.test); out.mkdir(parents=True, exist_ok=True)
        (out / "results.tex").write_text(r"\banner{TRIAL OUTPUT, NOT A RESULT}" + "\n" + section(M))
        return
    if not M["run"]["reportable"]:
        raise SystemExit("This run is a mock or a partial test. It must not enter the paper.")
    subprocess.run([sys.executable, str(ROOT / "figures/result_figures.py"), x.run, str(HERE / "generated/figures")], check=True)
    dest = ROOT / "results" / Path(x.run).name; dest.mkdir(parents=True, exist_ok=True)
    if dest.resolve() != Path(x.run).resolve():              # a published run is already in results/
        for f in ("metrics.json", "report.md", "manifest.json", "runs.jsonl", "recoveries.jsonl"):
            shutil.copy(Path(x.run) / f, dest / f)
    (HERE / "generated").mkdir(exist_ok=True)
    (HERE / "generated/draft_results.tex").write_text(section(M))
    print("Draft written to paper/generated/draft_results.tex. Check it, then move what you need into the paper.")


if __name__ == "__main__":
    main()

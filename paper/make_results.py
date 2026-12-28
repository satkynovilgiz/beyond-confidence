"""Write the paper's results section from a finished run.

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


def section(M):
    r, L, P = M["run"], M["locator"], M["policies"]
    be = M["break_even_accuracy"]
    t = [rf"We ran {', '.join(r['served_models'])} under the pilot protocol: {r['calls']:,} calls and {r['tokens']:,} tokens. "
         rf"Of {r['n_failures_total']} failed runs, {r['n_failures_studied']} were studied. Brackets are 95\% intervals over tasks.", "",
         r"\paragraph{Locating faults.} " + rf"On {L['n_injected']} injected faults, the most likely step was right {n(L['top1'])}\% of the time; "
         rf"chance is {100*L['chance']:.1f}\%. A diagnosis cost {L['tokens']:.0f} tokens on average, {100*L['tokens_as_share_of_restart']:.0f}\% of a restart.", "",
         r"\paragraph{Accuracy and value.} " + ("Even a locator that always named the true step did not beat a restart in mean utility."
         if be is None else rf"Mean utility reached that of a restart at {100*be:.0f}\% accuracy") + ("" if be is None else " (Figure~\\ref{fig:dose})."), "",
         r"\begin{figure}[t]\centering\includegraphics[width=.52\linewidth]{fig_dose_response.pdf}\caption{Measured utility against the accuracy of the diagnosis, on injected faults. Wrong guesses are spread evenly.}\label{fig:dose}\end{figure}",
         r"\begin{figure}[t]\centering\includegraphics[width=\linewidth]{fig_resume_point.pdf}\caption{Recovery by resume point and pointer, on injected faults.}\end{figure}",
         r"\begin{figure}[t]\centering\includegraphics[width=.68\linewidth]{fig_policies.pdf}\caption{Utility of each policy minus a restart.}\end{figure}",
         r"\begin{table}[t]\centering\small\caption{Recovery policies on the same failures. The last column compares with repeated restarts of equal cost.}\begin{tabular}{p{4.6cm}rrrr}\toprule Policy & Recovered (\%) & Tokens & Utility $-$ restart & Success $-$ restarts\\\midrule"]
    for k, lab in LABEL.items():
        if k in P:
            v = P[k]
            t.append(f"{lab.replace('%', chr(92)+'%')} & {n(v['success'])} & {v['tokens']:,.0f} & {n(v['utility_minus_restart'], True)} & {n(v.get('success_minus_restarts_at_same_cost'), True)}\\\\")
    t += [r"\bottomrule\end{tabular}\end{table}", "",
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
    subprocess.run([sys.executable, str(ROOT / "figures/result_figures.py"), x.run, str(ROOT / "results/figures")], check=True)
    dest = ROOT / "results" / Path(x.run).name; dest.mkdir(parents=True, exist_ok=True)
    for f in ("metrics.json", "report.md", "manifest.json", "runs.jsonl", "recoveries.jsonl"):
        shutil.copy(Path(x.run) / f, dest / f)
    (HERE / "generated").mkdir(exist_ok=True)
    (HERE / "generated/results.tex").write_text(section(M))
    (HERE / "generated/abstract_results.tex").write_text("Results of the pilot are reported in Section~\\ref{sec:results}.")
    print("Results section, figures and data copied. Now rebuild the paper.")


if __name__ == "__main__":
    main()

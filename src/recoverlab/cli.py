from __future__ import annotations

import argparse
import sys

from . import analyze as A
from . import runner
from .providers import ProviderError


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="recoverlab")
    s = p.add_subparsers(dest="cmd", required=True)
    r = s.add_parser("run", help="collect failures and recovery branches")
    r.add_argument("--config", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--limit-tasks", type=int, help="tasks per domain, for a smoke test")
    a = s.add_parser("analyze", help="write metrics.json and report.md")
    a.add_argument("run")
    a.add_argument("--lam", type=float, default=A.LAM_MAIN)
    c = s.add_parser("check", help="analyze and apply the continuation rule; exits with 2 if a check fails")
    c.add_argument("run")
    c.add_argument("--lam", type=float, default=A.LAM_MAIN)
    x = p.parse_args(argv)
    try:
        if x.cmd == "run":
            runner.run(runner.load_config(x.config), x.out, x.limit_tasks)
        else:
            M = A.analyze(x.run, x.lam)
            print(("MOCK, not results. " if M["run"]["is_mock"] else "") + f"Wrote {x.run}/report.md")
            if x.cmd == "check":
                for k in M["checks"]:
                    print(f"{'pass' if k['ok'] else 'FAIL'}  {k['check']}: {k['value']:.2f} (rule {k['rule']})")
                return 0 if all(k["ok"] for k in M["checks"]) else 2
    except (runner.RunError, ProviderError, ValueError, FileNotFoundError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

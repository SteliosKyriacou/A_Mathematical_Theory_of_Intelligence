#!/usr/bin/env python3
"""Operational status of a V3 campaign stage (no scores): sessions done/total per family x probe cfg, spend vs caps,
incident counters from sessions.jsonl.  Usage: status_line.py [--stage core] [--append]  (appends to out/STATUS.md)."""
import argparse
import collections
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import campaigns as CA  # noqa: E402
import run as RUN  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="core")
    ap.add_argument("--append", action="store_true")
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    P = RUN.plan(a.stage)
    tot = collections.Counter()
    done = collections.Counter()
    items_done = items_tot = 0
    for pid, s in P.items():
        k = "%s/%s" % (s["family"], s["cfg"])
        tot[k] += 1
        pr = RUN.progress(pid, s)
        nd = sum(v == "done" for v in pr.values())
        items_done += nd
        items_tot += len(pr)
        done[k] += nd == len(pr)
    recs = [json.loads(l) for l in open(RUN.RECORDS)] if os.path.exists(RUN.RECORDS) else []
    recs = [r for r in recs if r.get("stage") == a.stage]
    st = collections.Counter(r.get("status") for r in recs)
    inc = sum(1 for r in recs if not r.get("complete"))
    rej = sum((r.get("audit") or {}).get("rejected", 0) for r in recs)
    flags = sum(sum((r.get("audit") or {}).get(f, 0) for f in ("pip", "network_host", "repos")) for r in recs)
    herr = sum(1 for r in recs if r.get("hermes_error"))
    t0 = RUN.campaign_t0(a.stage)
    cost = RUN.cumulative_cost(t0) if t0 else 0.0
    total = RUN.total_cost()
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    sess_done = sum(done.values())
    cells = ", ".join("%s %d/%d" % (k, done[k], tot[k]) for k in sorted(tot))
    line = ("| %s | %d/%d sessions (%d/%d items) | %.2f USD (stage cap %.0f; total %.2f / %.0f) | records %d "
            "(timeout %d, incomplete %d); audit rejected cmds %d, flags %d; hermes errors %d | %s | %s |" % (
                now, sess_done, len(P), items_done, items_tot, cost, CA.STAGE_CAP_USD[a.stage], total,
                CA.TOTAL_CAP_USD, len(recs), st.get("timeout", 0), inc, rej, flags, herr, cells, a.note))
    print(line)
    if a.append:
        f = os.path.join(HERE, "out", "STATUS.md")
        os.makedirs(os.path.dirname(f), exist_ok=True)
        if not os.path.exists(f):
            open(f, "w").write("# V3 campaign status log (operational only: no scores)\n\n| time | progress | spend | "
                               "incidents | per family/cfg (complete sessions / planned) | note |\n"
                               "|---|---|---|---|---|---|\n")
        open(f, "a").write(line + "\n")


if __name__ == "__main__":
    main()

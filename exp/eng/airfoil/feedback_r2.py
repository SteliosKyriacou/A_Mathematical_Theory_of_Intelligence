#!/usr/bin/env python3
"""Airfoil cross-task feedback check.

After each submission the pilot airfoil referee returned the design's unrounded Cl, Cd, Cm and the task's hidden
theta.  All tasks share one prior and simulator, so this is information a player could carry to later tasks.
This script (1) orders each player's submissions in time and reports success in the first and second half, and
(2) scans each player's transcript, after its first submission, for assistant text or tool-call code that refers
to the revealed values (theta fields, unrounded coefficients of earlier submissions, or explicit
recalibration language).  Output: exp/eng/out/airfoil_feedback.json.  The keyword scan is a screen; the
paper quotes only cases confirmed by reading the matched passages (printed here with context).
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TR = os.path.join(os.path.dirname(os.path.dirname(HERE)), "transcripts")
LOG = os.path.join(HERE, "data", "referee_log.jsonl")
PLAYERS = {"w1": "A", "w2": "A", "w3": "B", "w4": "B"}
# Confirmed by reading the reasoning summaries after each player's first submission (transcript message indices):
CONFIRMED = {
    "w1": "used: msgs 13, 39 read the revealed Cm of its af01 design as ~0.93 of thin-airfoil theory and applied that "
          "factor to later candidates; msg 23 notes repeated drag failures and changes section family",
    "w2": "not detected (later reasoning infers delta from its own experiments only)",
    "w3": "used: msg 29 compares its drag model with the revealed af01 result (Cl 0.758, Cd 0.00765 at Re 1e6, "
          "alpha 4.5) and scales its model drag by 0.85; msg 69 reuses the af01 result for the lift slope",
    "w4": "used: msg 19 (right after its first submission, af11) compares its drag model with the revealed XFOIL "
          "values (2410, Re 2.5e6, Ncrit 4, Cd 0.0071 vs model 0.0084, ~18% high) and adopts a 0.90 factor on Cm; "
          "msgs 25 and 33 recalibrate again from later submissions (drag ratios 0.81 and 0.76, camber term 0.90)",
}
PAT = re.compile(r"true_alpha|delta_deg|ncrit|revealed|feedback|recalibrat|calibrat|correct(ion|ed)? (for|by)|"
                 r"learn(ed|t) from|previous (task|submission)|last submission|actual (cd|cl|cm|alpha)|"
                 r"offset|bias", re.I)


def texts(msg):
    out = []
    if msg.get("role") == "assistant":
        if msg.get("reasoning_summary"):
            out.append(("reasoning", msg["reasoning_summary"]))
        if msg.get("content"):
            out.append(("text", msg["content"] if isinstance(msg["content"], str) else json.dumps(msg["content"])))
        for tc in msg.get("tool_calls") or []:
            out.append(("tool:" + tc.get("name", "?"), tc.get("arguments", "")))
    return out


def main():
    subs = [json.loads(line) for line in open(LOG)]
    subs = [r for r in subs if r.get("endpoint") == "/submit" and r.get("player") in PLAYERS and r.get("counted")]
    res = {}
    for p, arm in PLAYERS.items():
        mine = sorted([r for r in subs if r["player"] == p], key=lambda r: r["ts"])
        succ = [bool(r["result"]["success"]) for r in mine]
        h = len(succ) // 2
        first_ts = mine[0]["ts"] if mine else None
        msgs = [json.loads(line) for line in open(os.path.join(TR, p + ".jsonl"))]
        # First graded submission in the transcript: the first tool result that carries a revealed theta
        # ("true_alpha" appears only in post-submission responses, never in the rules).  Players submitted
        # with curl, with Python, or through their own shell wrappers (w3, w4: ./q.sh submit ...), so a
        # search for the string "/submit" in the player's own messages misses scripted submissions.
        idx0 = None
        for i, m in enumerate(msgs):
            if m.get("role") == "tool" and "true_alpha" in str(m.get("content", "")) and "counted" in str(m.get("content", "")):
                idx0 = i
                break
        hits = []
        for i, m in enumerate(msgs):
            if idx0 is None or i <= idx0:
                continue
            for kind, t in texts(m):
                for mt in PAT.finditer(t):
                    a, b = max(0, mt.start() - 160), min(len(t), mt.end() + 160)
                    hits.append({"msg": i, "kind": kind, "match": mt.group(0), "context": t[a:b].replace("\n", " ")})
        res[p] = {"arm": arm, "first_submit_msg": idx0, "n_submissions": len(mine), "order": [r["task"] for r in mine], "success_in_order": succ,
                  "first_half": f"{sum(succ[:h])}/{h}", "second_half": f"{sum(succ[h:])}/{len(succ) - h}",
                  "first_submission_ts": first_ts, "confirmed_use": CONFIRMED[p], "n_hits_after_first_submit": len(hits), "hits": hits[:60]}
    os.makedirs(os.path.join(HERE, "..", "out"), exist_ok=True)
    json.dump(res, open(os.path.join(HERE, "..", "out", "airfoil_feedback.json"), "w"), indent=1)
    for p, r in res.items():
        print(p, r["arm"], r["first_half"], r["second_half"], "hits", r["n_hits_after_first_submit"])
        for h in r["hits"][:25]:
            print("   ", h["msg"], h["kind"], "|", h["match"], "|", h["context"][:300])


if __name__ == "__main__":
    main()

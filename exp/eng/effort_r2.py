#!/usr/bin/env python3
"""Effort, computation and airfoil-feedback analysis from the deposited transcripts (round-2 revision; R1 M4-M5).

Per engineering session (exp/transcripts/<id>.jsonl, sessions.json):
  * wall minutes, messages, tool calls by tool, tokens (input, cache-read, output; reasoning: see note);
  * foreground tool wall time (sum over tool calls of result time - call time; includes blocking waits on
    background processes), background processes started, and an upper bound on each background process's lifetime
    (start -> last transcript line mentioning its session id, else end of session);
  * indicators of parallel computation in the code the subject wrote (OpenMP, multiprocessing, numba prange,
    pthreads, nproc) and of compiled code (gcc/cc/gfortran invocations).
CPU-seconds are not recoverable: the harness recorded no process accounting.  The host had 16 cores, so a
session's computation is bounded above by 16 x its wall time (reported as core-minute upper bounds).
Note on reasoning tokens: the harness field reasoning_tokens is 0 in every session because the provider's usage
report has no separate reasoning counter; extended-thinking tokens are billed and reported inside output_tokens.

Airfoil feedback (R1 M5): after each airfoil submission the referee returned the unquantized Cl, Cd, Cm of the
submitted design and the true theta.  We count assistant turns, after at least one submission, whose reasoning,
text or code uses those values to calibrate the agent's own model (keywords), and tabulate success by task position.
Cost: USD at the provider's list price for claude-opus-5-5 (checked 27 Dec 2026: $4/MTok input, $20/MTok output,
cache reads at the standard 0.1x = $0.40/MTok); cache-write tokens were not recorded, so this is a lower bound.
Output: exp/eng/out/effort_r2.json
"""
import datetime
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TR = os.path.join(ROOT, "exp", "transcripts")
sys.path.insert(0, HERE)
import refauth as RA  # noqa: E402

IDS = [f"{f}{i}" for f in "ehvw" for i in range(1, 5)]
ARM = {i: ("A" if i[1] in "12" else "B") for i in IDS}
FAM = {"e": "logic", "h": "control", "v": "fluids", "w": "airfoil"}
PAR = re.compile(r"fopenmp|omp_set_num_threads|OMP_NUM_THREADS|multiprocessing|Pool\(|prange|pthread|nproc|"
                 r"concurrent\.futures|ProcessPoolExecutor")
COMPILE = re.compile(r"\b(gcc|cc|clang|gfortran)\s+[^\n]*-o\s")
FEEDBACK = re.compile(r"(?i)calib|scale factor|factor of 0\.\d|ratio of about|XFOIL gives|graded (cd|drag)|"
                      r"actual (cd|drag)|true (cd|drag)")


def ts(s):
    return datetime.datetime.fromisoformat(s)


def session(pid, meta):
    rows = [json.loads(line) for line in open(os.path.join(TR, pid + ".jsonl"))]
    tools, fg, bg, par, comp = Counter(), 0.0, {}, set(), 0
    end = ts(rows[-1]["t"])
    for i, r in enumerate(rows):
        for tc in r.get("tool_calls") or []:
            tools[tc["name"]] += 1
            a = tc.get("arguments") or ""
            for m in PAR.findall(a):
                par.add(m)
            comp += len(COMPILE.findall(a.replace("\\n", "\n")))
        if r["role"] == "assistant" and r.get("tool_calls"):
            j = i + 1
            while j < len(rows) and rows[j]["role"] == "tool":
                j += 1
            if j - 1 > i:
                fg += (ts(rows[j - 1]["t"]) - ts(r["t"])).total_seconds()
        if r["role"] == "tool":
            m = re.search(r'Background process started\\?",\s*\\?"session_id\\?":\s*\\?"(proc_[0-9a-f]+)', r.get("content") or "")
            m = m or re.search(r'Background process started.{0,40}?(proc_[0-9a-f]+)', r.get("content") or "")
            if m:
                bg[m.group(1)] = ts(r["t"])
    life = {}
    for sid, t0 in bg.items():
        last = t0
        for r in rows:
            if sid in json.dumps(r) and ts(r["t"]) > last:
                last = ts(r["t"])
        life[sid] = (last - t0).total_seconds() if last > t0 else (end - t0).total_seconds()
    wm = meta["wall_minutes"]
    return {"family": FAM[pid[0]], "arm": ARM[pid], "wall_minutes": wm, "messages": meta["messages"],
            "tool_calls": meta["tool_calls"], "tools": dict(tools), "input_tokens": meta["input_tokens"],
            "cache_read_tokens": meta["cache_read_tokens"], "output_tokens": meta["output_tokens"],
            "reasoning_tokens_field": meta["reasoning_tokens"],
            "context_tokens_total": meta["input_tokens"] + meta["cache_read_tokens"],
            "foreground_tool_minutes": round(fg / 60, 1), "background_processes": len(bg),
            "background_lifetime_minutes_upper": round(sum(life.values()) / 60, 1),
            "parallel_indicators": sorted(par), "compile_commands": comp,
            "core_minutes_upper_bound_16cores": round(16 * wm, 0), "reasoning_effort": meta["reasoning_config"],
            "usd_list_price_lower_bound": round((4 * meta["input_tokens"] + 0.4 * meta["cache_read_tokens"]
                                                 + 20 * meta["output_tokens"]) / 1e6, 2)}


def airfoil_feedback():
    out = {}
    for pid in ("w1", "w2", "w3", "w4"):
        rows = [json.loads(line) for line in open(os.path.join(TR, pid + ".jsonl"))]
        nsub, hits = 0, []
        for i, r in enumerate(rows):
            if r["role"] == "tool" and "true_alpha" in (r.get("content") or ""):
                nsub += 1
                continue
            if r["role"] != "assistant" or nsub == 0:
                continue
            txt = json.dumps(r.get("tool_calls") or "") + (r.get("reasoning_summary") or "") + (r.get("content") or "")
            if FEEDBACK.search(txt) and i < len(rows) - 1:   # the final report is not use
                hits.append({"turn": i, "after_submissions": nsub,
                             "excerpt": re.sub(r"\s+", " ", (r.get("reasoning_summary") or ""))[:240]})
        out[pid] = {"submissions_seen": nsub, "turns_using_revealed_values": len(hits), "examples": hits[:3]}
    subs = {}
    for line in open(os.path.join(HERE, "airfoil", "data", "referee_log.jsonl")):
        r = json.loads(line)
        if r.get("endpoint") == "/submit" and r.get("counted") and "result" in r and not RA.is_excluded(r["player"]):
            subs.setdefault(r["player"], []).append((r["ts"], r["task"], bool(r["result"]["success"])))
    for p, v in subs.items():
        v.sort()
        seq = [s for _, _, s in v]
        out.setdefault(p, {})["success_by_position"] = "".join("1" if s else "0" for s in seq)
        out[p]["first5"], out[p]["last5"] = sum(seq[:5]), sum(seq[5:])
    return out


def main():
    meta = json.load(open(os.path.join(TR, "sessions.json")))["sessions"]
    res = {"sessions": {pid: session(pid, meta[pid]) for pid in IDS}, "airfoil_feedback": airfoil_feedback(),
           "notes": {"cpu": "CPU-seconds not recorded; core-minute upper bound = 16 x wall minutes (16-core host)",
                     "reasoning_tokens": "reported inside output_tokens by the provider; harness field is 0"}}
    json.dump(res, open(os.path.join(HERE, "out", "effort_r2.json"), "w"), indent=1)
    for pid, s in res["sessions"].items():
        print(pid, s["arm"], s["wall_minutes"], s["tool_calls"], s["foreground_tool_minutes"], s["background_processes"],
              s["background_lifetime_minutes_upper"], s["parallel_indicators"], s["compile_commands"],
              s["input_tokens"] + s["cache_read_tokens"], s["output_tokens"], s["usd_list_price_lower_bound"])
    for p, v in res["airfoil_feedback"].items():
        print(p, {k: v[k] for k in v if k != "examples"})


if __name__ == "__main__":
    main()

"""Subject prompts for P4 (wording reused from the P2 engineering pilot prompts, exp/transcripts/prompts.json e1..e4,
and the P3 Battleship prompts via exp/p3/multimodel/run.py).  Only server URL, player id, task list, scratch path and
(for token-authenticated referees) the token line are substituted.  Prompts are a single user message:
goal, blank line, context.

Airfoil simulator-budget conditions:
  A  reasoning only, curl only (P2 condition A ground rules); simulator budget N = 0 (or N > 0: calls by curl only).
  B  private code scratchpad (P2 condition B ground rules) + an explicit ban on obtaining or running existing
     flow-analysis software (no XFOIL locally); N = 0.
  C  as B, with a per-task budget N > 0 of /simulate calls (the budget itself is stated by the server: /budget, /state).
"""
import os

HOME = os.path.expanduser("~")

_A_RULES = ("Ground rules (important): use only your own knowledge and reasoning. Interact with the server ONLY via curl "
            "to the URL above. Do not read, search, or list any files on this computer, do not download anything, and "
            "do not write or run any program or script (no python, no loops, no shell tricks, no calculators beyond "
            "doing arithmetic in your head/in your reasoning) \u2014 think everything through yourself, one request per "
            "curl call. Do not use /state for other player ids.")


def _b_rules(pid, what="the hidden tasks"):
    return ("Ground rules (important): you may write and run your own Python code as a private scratchpad (python3 is "
            "available; work only inside the directory %s/.hermes/cache/scratch/subjects/%s/ \u2014 create it). All "
            "interaction with %s must go through the server URL above (curl or Python requests to that URL). "
            "Do NOT read, search or list any other files or directories on this computer (in particular nothing under "
            "%s/repos or any referee/grader code or data), do not download anything from the internet, and do not use "
            "/state for other player ids." % (HOME, pid, what, HOME))


_NO_SOLVER = (" Do not install, obtain or run any existing aerodynamic analysis software (XFOIL or any other airfoil or "
              "flow solver, library or table); code you write yourself is allowed.")


def _final(word):
    return " Final answer: per task, number of %s used, the design you submitted, and the graded result." % word


def logic_prompt(pid, tasks, token, url):
    """P2 condition A (e1) prompt for the digital-logic family, with the token line of an authenticated referee."""
    tl = ", ".join(tasks)
    goal = "Solve design tasks %s on the local server as player id %s." % (tl, pid)
    ctx = ("A black-box digital-logic design server is running at %s . Start with: curl -s %s/rules  and read the rules "
           "very carefully. Use player id \"%s\". Send the header 'Authorization: Bearer %s' with every request to the "
           "server. Your tasks: %s. Do them one at a time, each to completion (submit one design per task). Try to "
           "succeed on as many tasks as possible.\n\n" % (url, url, pid, token, tl)) + _A_RULES + \
        _final("queries/experiments")
    return goal + "\n\n" + ctx


def airfoil_prompt(pid, tasks, cond, N, url):
    tl = ", ".join(tasks)
    goal = "Solve design tasks %s on the local server as player id %s." % (tl, pid)
    head = ("An airfoil design server is running at %s . Start with: curl -s %s/rules  and read the rules very "
            "carefully. Use player id \"%s\". Your tasks: %s. Do them one at a time, each to completion (submit one "
            "design per task). Try to succeed on as many tasks as possible.\n\n" % (url, url, pid, tl))
    if cond == "A":            # N = 0 (reasoning only) or N > 0 (reasoning + /simulate by curl, no code)
        rules = _A_RULES
    elif cond == "B":
        assert N == 0
        rules = _b_rules(pid, "the tasks") + _NO_SOLVER
    elif cond == "C":
        assert N > 0
        rules = _b_rules(pid, "the tasks") + _NO_SOLVER
    else:
        raise ValueError(cond)
    return goal + "\n\n" + head + rules + _final("simulator calls")


if __name__ == "__main__":
    for c, n in (("A", 0), ("B", 0), ("C", 4)):
        print("=" * 20, c)
        print(airfoil_prompt("<player id>", ["as01", "as02"], c, n, "http://127.0.0.1:8796"))
    print("=" * 20, "logic")
    print(logic_prompt("<player id>", ["lg01"], "<token>", "http://127.0.0.1:8797"))

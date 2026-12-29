#!/usr/bin/env python3
"""Fresh private task sets for the airfoil simulator-budget family: the commit-reveal protocol of
exp/eng/fresh_set.py with family 'airfoil_sim' (generator make_tasks.py).  Same sub-commands and flags:

  python exp/eng/airfoil_sim/fresh_set.py commit   --family airfoil_sim --tag p4a
  python exp/eng/airfoil_sim/fresh_set.py generate --family airfoil_sim --tag p4a
  python exp/eng/airfoil_sim/fresh_set.py reveal   --family airfoil_sim --tag p4a
  python exp/eng/airfoil_sim/fresh_set.py verify   --family airfoil_sim --tag p4a --git-commit G --seed S --commitment C

Private outputs: exp/eng/airfoil_sim/secrets/private/<tag>/ (git-ignored).  Start the referee on the set with
  MTI_TASKS=<private>/tasks.json MTI_LOG=<private>/referee_log.jsonl MTI_PLAYERS=<private>/players.json \
  python exp/eng/airfoil_sim/referee.py --port 8796
"""
import os
import sys

ENG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ENG)
import fresh_set as F  # noqa: E402

F.GEN["airfoil_sim"] = ["make_tasks.py"]
F.CODE_PATHS = list(F.CODE_PATHS) + ["exp/eng/airfoil/sim.py", "exp/eng/airfoil/common.py",
                                     "exp/eng/airfoil/world.py", "exp/eng/airfoil/data/xfoil_table.npz"]

if __name__ == "__main__":
    sys.exit(F.main())

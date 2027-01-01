"""Paths of reused engines (in this worktree; identical to main at the V3 branch point unless noted)."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
V3EXP = os.path.dirname(HERE)
V3 = os.path.dirname(V3EXP)
REPO = os.path.dirname(V3)
BS_DIR = os.path.join(REPO, "exp", "p3", "battleship")
ENG = os.path.join(REPO, "exp", "eng")
LOGIC = os.path.join(ENG, "logic")
FLUIDS = os.path.join(ENG, "fluids")
CONTROL = os.path.join(ENG, "control")
AIRFOIL_BEZ = os.path.join(ENG, "airfoil_bez")
AIRFOIL_FIELD = os.path.join(ENG, "airfoil_field")
CACHE = os.path.join(V3EXP, "cache")
DATA = os.path.join(V3EXP, "data")
SETS = os.path.join(V3EXP, "sets")
SECRETS = os.path.join(V3EXP, "secrets")

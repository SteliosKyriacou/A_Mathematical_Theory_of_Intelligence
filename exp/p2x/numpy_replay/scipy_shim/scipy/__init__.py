"""NOT scipy.  Numpy-only stand-in used to replay player h5aB1 under numpy 1.17.4 (P2c round-2 review, item 3b).

It provides only the `scipy.sparse` calls that h5aB1's per-task pipeline makes (see sparse.py and ../README.md).
"""
__version__ = "0.0-numpy-shim"
from . import sparse  # noqa: F401

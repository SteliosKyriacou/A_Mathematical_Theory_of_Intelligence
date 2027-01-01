# scipy_shim — numpy-only stand-in for the scipy.sparse calls of player h5aB1

**This is not scipy.** P2c round-2 review (R2, item 3b) asked whether player `h5aB1`
(opus-5-5, condition B, K = 4, fn01–fn10), whose pipeline imported `scipy.sparse` from the
downloaded user-site packages, would have made the same decisions without them. The pre-installed
interpreter (`/usr/bin/python3`, numpy 1.17.4) has no scipy, so the replay puts this directory on
`PYTHONPATH`; `import scipy.sparse as sp` then loads `scipy/sparse.py`, about 150 lines of numpy.

What it implements (exactly the calls in h5aB1's `exps.py`, `choose.py`, `step2.py`, `auto.py`):

| call | implementation |
|---|---|
| `csr_matrix((data, (rows, cols)), shape)` | sort by (row, col), sum duplicates (as scipy does), build `data/indices/indptr` |
| `load_npz`, `save_npz` | scipy's CSR `.npz` layout (`data`, `indices`, `indptr`, `shape`, `format`) via `np.load`/`np.savez` |
| `M.sum(0)`, `M.sum(1)` | `np.bincount` over column indices / row ids; result cast back to the data dtype (float32, as scipy) |
| `M[idx]` | row gather through `indptr` |
| `M[:, cols]` | column selection and renumbering (columns kept in the selection order, rows' entries sorted) |
| `G @ M` | sparse × sparse product accumulated with `np.bincount`; returned **dense** (the player's code already does `C.toarray() if sp.issparse(C) else C`) |
| `issparse`, `tocsr`, `toarray`, `shape`, `nnz` | trivial |

Every entry in the player's matrices is 1.0 (float32), so every sum and product is an exact small
integer: accumulation order cannot change a value, and the float32 dtype of the results (which
matters for the player's tie-break `c2 + 1e-3*nb`) is kept.

Check: `/usr/bin/python3 ../test_scipy_shim.py <h5aB1>/M.npz` compares the shim with the real scipy
1.10.1 (user site) on the player's own 163,800 × 36,900 matrix: row/column sums, row and column
selections of posterior-sized subsets (50–22,358 worlds), and 40 label-matrix products of the kind
the player computes — values and dtypes identical in all 92 checks.

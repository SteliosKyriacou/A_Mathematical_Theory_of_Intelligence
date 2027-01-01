"""Check the scipy shim against real scipy 1.10.1 (user-site python) on h5aB1's own M.npz and random inputs.
  /usr/bin/python3 test_scipy_shim.py <path/to/M.npz>
"""
import importlib.util, os, sys, numpy as np, scipy.sparse as S
spec = importlib.util.spec_from_file_location("shim", os.path.join(os.path.dirname(os.path.abspath(__file__)), "scipy_shim", "scipy", "sparse.py"))
sh = importlib.util.module_from_spec(spec); spec.loader.exec_module(sh)
rng = np.random.default_rng(0)
M1 = S.load_npz(sys.argv[1]).tocsr(); M2 = sh.load_npz(sys.argv[1])
checks = 0
def eq(a, b, what):
    global checks
    a = np.asarray(a.toarray() if S.issparse(a) else a); b = np.asarray(b)
    assert a.dtype == b.dtype, (what, a.dtype, b.dtype)
    assert a.shape == b.shape and np.array_equal(a, b), what
    checks += 1
eq(M1.sum(0), M2.sum(0), "sum0"); eq(M1.sum(1), M2.sum(1), "sum1")
FEAS = np.nonzero(np.asarray(M1.sum(1)).ravel() > 0)[0]
eq(FEAS, np.nonzero(np.asarray(M2.sum(1)).ravel() > 0)[0], "FEAS")
for n in (50, 478, 1298, 22358):
    idx = np.sort(rng.choice(FEAS, n, replace=False))
    A, B = M1[idx], M2[idx]
    eq(A.sum(0), B.sum(0), "rows.sum0")
    cs = np.asarray(A.sum(0)).ravel(); keep = np.nonzero(cs > 0)[0]
    A, B = A[:, keep].tocsr(), B[:, keep].tocsr()
    eq(A.toarray(), B.toarray(), "cols")
    for ng in (16, 256):
        for _ in range(5):
            lab = rng.integers(0, ng, n)
            G1 = S.csr_matrix((np.ones(n, np.float32), (lab, np.arange(n))), shape=(ng, n))
            G2 = sh.csr_matrix((np.ones(n, np.float32), (lab, np.arange(n))), shape=(ng, n))
            C1 = G1 @ A; C1 = C1.toarray() if S.issparse(C1) else np.asarray(C1); C2 = G2 @ B
            eq(C1, C2, "matmul"); eq(C1.max(1).sum(), C2.max(1).sum(), "value")
# build from COO with duplicates
r = rng.integers(0, 30, 500); c = rng.integers(0, 40, 500); d = np.ones(500, np.float32)
eq(S.csr_matrix((d, (r, c)), shape=(30, 40)), sh.csr_matrix((d, (r, c)), shape=(30, 40)).toarray(), "coo")
print("shim == scipy %s on %d checks" % (__import__("scipy").__version__, checks))

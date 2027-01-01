"""Numpy-only stand-in for the subset of scipy.sparse used by player h5aB1 (exps.py, choose.py, step2.py, auto.py).

Calls covered (and nothing else):
  csr_matrix((data, (rows, cols)), shape=...)   COO -> CSR; duplicate (row, col) entries are summed, as in scipy
  load_npz(path) / save_npz(path, M)            scipy's CSR .npz layout (data, indices, indptr, shape, format)
  issparse(x)
  M.tocsr(), M.shape, M.toarray()
  M.sum(axis)                                   axis 0 or 1; dtype of data kept (float32 -> float32, as scipy)
  M[idx]                                        row selection by an integer array
  M[:, cols]                                    column selection by an integer array (columns renumbered)
  G @ M                                         sparse x sparse product; returned DENSE (numpy ndarray, dtype of the
                                                product of the two data dtypes).  The player's code converts scipy's
                                                sparse product with .toarray() when issparse(C), so a dense return is
                                                handled by its own `C.toarray() if sp.issparse(C) else C`.
All entries in the player's matrices are 1.0 (float32), so every sum and product is an exact small integer and the
order of floating-point accumulation cannot change any value.
"""
import numpy as np


def issparse(x):
    return isinstance(x, csr_matrix)


def _ranges(starts, lens):
    """Concatenation of arange(s, s+l) for each (s, l), vectorised."""
    lens = np.asarray(lens, np.int64)
    tot = int(lens.sum())
    if tot == 0:
        return np.zeros(0, np.int64)
    off = np.repeat(np.asarray(starts, np.int64) - np.concatenate([[0], np.cumsum(lens)[:-1]]), lens)
    return off + np.arange(tot, dtype=np.int64)


class csr_matrix(object):
    format = "csr"

    def __init__(self, arg, shape=None, dtype=None):
        if isinstance(arg, csr_matrix):
            self.data, self.indices, self.indptr, self.shape = arg.data, arg.indices, arg.indptr, arg.shape
            return
        if isinstance(arg, tuple) and len(arg) == 2 and isinstance(arg[1], tuple):  # (data, (rows, cols))
            data, (rows, cols) = arg
            data = np.asarray(data) if dtype is None else np.asarray(data, dtype)
            rows = np.asarray(rows, np.int64)
            cols = np.asarray(cols, np.int64)
            if shape is None:
                shape = (int(rows.max()) + 1, int(cols.max()) + 1)
            nr, nc = int(shape[0]), int(shape[1])
            key = rows * nc + cols
            order = np.argsort(key, kind="mergesort")
            key, data = key[order], data[order]
            uk, first = np.unique(key, return_index=True)
            data = np.add.reduceat(data, first) if len(key) else data
            r, c = uk // nc, uk % nc
            self.data = data
            self.indices = c.astype(np.int32)
            self.indptr = np.concatenate([[0], np.cumsum(np.bincount(r, minlength=nr))]).astype(np.int64)
            self.shape = (nr, nc)
            return
        if isinstance(arg, tuple) and len(arg) == 3:  # (data, indices, indptr)
            self.data, self.indices, self.indptr = (np.asarray(a) for a in arg)
            self.shape = tuple(int(s) for s in shape)
            return
        raise TypeError("scipy shim: unsupported csr_matrix constructor")

    # --- conversions -------------------------------------------------------------------------------------------
    def tocsr(self):
        return self

    def _rowids(self):
        return np.repeat(np.arange(self.shape[0], dtype=np.int64), np.diff(self.indptr))

    def toarray(self):
        out = np.zeros(self.shape, self.data.dtype)
        out[self._rowids(), self.indices] = self.data
        return out

    @property
    def nnz(self):
        return len(self.data)

    # --- reductions --------------------------------------------------------------------------------------------
    def sum(self, axis=None):
        dt = self.data.dtype
        if axis is None:
            return self.data.sum(dtype=dt)
        if axis == 0:
            s = np.bincount(self.indices, weights=self.data, minlength=self.shape[1])
            return s.astype(dt)[None, :]
        if axis == 1:
            s = np.bincount(self._rowids(), weights=self.data, minlength=self.shape[0])
            return s.astype(dt)[:, None]
        raise ValueError(axis)

    # --- indexing ----------------------------------------------------------------------------------------------
    def __getitem__(self, key):
        if isinstance(key, tuple):
            r, c = key
            if not (isinstance(r, slice) and r == slice(None)):
                raise TypeError("scipy shim: only M[:, cols] is supported")
            return self._cols(np.asarray(c))
        return self._rows(np.asarray(key))

    def _rows(self, idx):
        idx = idx.astype(np.int64)
        starts = self.indptr[idx]
        lens = self.indptr[idx + 1] - starts
        sel = _ranges(starts, lens)
        indptr = np.concatenate([[0], np.cumsum(lens)]).astype(np.int64)
        return csr_matrix((self.data[sel], self.indices[sel], indptr), shape=(len(idx), self.shape[1]))

    def _cols(self, cols):
        cols = cols.astype(np.int64)
        remap = np.full(self.shape[1], -1, np.int64)
        remap[cols] = np.arange(len(cols))
        if len(np.unique(cols)) != len(cols):
            raise TypeError("scipy shim: repeated columns not supported")
        new = remap[self.indices]
        keep = new >= 0
        rid = self._rowids()[keep]
        new, data = new[keep], self.data[keep]
        # scipy keeps column order within a row as given by the selection order; sort within rows by new column
        order = np.lexsort((new, rid))
        new, data, rid = new[order], data[order], rid[order]
        indptr = np.concatenate([[0], np.cumsum(np.bincount(rid, minlength=self.shape[0]))]).astype(np.int64)
        return csr_matrix((data, new.astype(np.int32), indptr), shape=(self.shape[0], len(cols)))

    # --- product -----------------------------------------------------------------------------------------------
    def __matmul__(self, other):
        if not isinstance(other, csr_matrix):
            raise TypeError("scipy shim: only sparse @ sparse is supported")
        if self.shape[1] != other.shape[0]:
            raise ValueError("dimension mismatch")
        dt = np.result_type(self.data.dtype, other.data.dtype)
        # for each nonzero (g, i, w) of self, add w * row i of other to row g of the result
        g = self._rowids()
        i = self.indices.astype(np.int64)
        starts = other.indptr[i]
        lens = other.indptr[i + 1] - starts
        sel = _ranges(starts, lens)
        rows = np.repeat(g, lens)
        w = np.repeat(self.data, lens) * other.data[sel]
        nc = other.shape[1]
        out = np.bincount(rows * nc + other.indices[sel], weights=w, minlength=self.shape[0] * nc)
        return out.astype(dt).reshape(self.shape[0], nc)

    __mul__ = __matmul__


def save_npz(file, matrix, compressed=True):
    f = np.savez_compressed if compressed else np.savez
    f(file, indices=matrix.indices, indptr=matrix.indptr, format=np.array(b"csr"), shape=np.array(matrix.shape),
      data=matrix.data)


def load_npz(file):
    z = np.load(file, allow_pickle=False)
    fmt = z["format"].item()
    fmt = fmt.decode() if isinstance(fmt, bytes) else fmt
    if fmt != "csr":
        raise TypeError("scipy shim: only csr .npz files are supported")
    return csr_matrix((z["data"], z["indices"], z["indptr"]), shape=tuple(z["shape"]))

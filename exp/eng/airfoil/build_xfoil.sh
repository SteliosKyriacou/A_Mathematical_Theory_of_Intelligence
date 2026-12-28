#!/usr/bin/env bash
# Reproducible build of the XFOIL 6.99 binary used by sim.py / build_table.py (exp/eng/airfoil/bin/xfoil).
# The frozen table data/xfoil_table.{jsonl,npz} is tracked, so this build is only needed to re-run
# build_table.py, validate.py or the referee's grading from scratch.
#
# Source : official MIT distribution, https://web.mit.edu/drela/Public/web/xfoil/xfoil6.99.tgz
#          (4,515,991 bytes; Last-Modified 23 Dec 2013). XFOIL is GPL-licensed; only its tabulated OUTPUT is
#          redistributed in this repository, and this script downloads the source from MIT.
# SHA-256: 5c0250643f52ce0e75d7338ae2504ce7907f2d49a30f921826717b8ac12ebe40
# Toolchain used for the paper: GNU Fortran 9.4.0 (Ubuntu 20.04), gcc, libx11-dev (plotlib links X11).
# Patch  : only plotlib/config.make is changed (double-precision plot library, matching bin/Makefile's
#          gfortran section, which as shipped already uses -fdefault-real-8 and links ../plotlib/libPlt_gDP.a):
#            PLTLIB = libPlt_gSP.a   ->  PLTLIB = libPlt_gDP.a
#            #DP = -fdefault-real-8  ->  DP = -fdefault-real-8
#          bin/Makefile and all Fortran sources are unmodified.
# Flags  : gfortran -O -fdefault-real-8 -std=legacy  (bin/Makefile gfortran section with CHK=-std=legacy).
#          -std=legacy is REQUIRED: XFOIL appends to its PACC polar files after reading them to EOF, which
#          libgfortran rejects ("Sequential READ or WRITE not allowed after EOF marker", exit 2) unless the main
#          program was compiled with -std=legacy. The paper's binary had been built this way (its xfoil.o carries
#          the legacy runtime-options word; all other objects are identical); the round-1 version of this script
#          omitted the flag, so its binary crashed on the first PACC write and sim.py reported every point as
#          "not converged" (round-2 review R2 M1). sim.py now raises XfoilError on any abnormal exit.
# Check (27 Dec 2026, gfortran 9.4.0, Ubuntu 20.04): this script reproduces the paper's binary BYTE FOR BYTE
#          (SHA-256 below) and selftest_xfoil.py reproduces every point of randomly drawn table polars.
#          With another compiler the hash will differ; the self-test is then the operative check.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-../../../.venv/bin/python}
EXPECTED_BIN_SHA=8961a81463f9cdd1e25a179ff73bc5adc2ce7dea78b886da7578f27a202bfdff
mkdir -p xfoil_build bin
(
cd xfoil_build
[ -f xfoil6.99.tgz ] || curl -sSLO https://web.mit.edu/drela/Public/web/xfoil/xfoil6.99.tgz
echo "5c0250643f52ce0e75d7338ae2504ce7907f2d49a30f921826717b8ac12ebe40  xfoil6.99.tgz" | sha256sum -c -
rm -rf Xfoil && tar xzf xfoil6.99.tgz
sed -i -e 's/^PLTLIB = libPlt_gSP.a/PLTLIB = libPlt_gDP.a/' -e 's/^#DP = -fdefault-real-8/DP = -fdefault-real-8/' Xfoil/plotlib/config.make
(cd Xfoil/plotlib && make libPlt_gDP.a)
# CHK=-std=legacy replaces the shipped debug traps (-fbounds-check -finit-real=inf -ffpe-trap=invalid,zero), which
# abort on benign FP events, and enables legacy file-I/O semantics (see above).
# INSTALLCMD=true stops the Makefile from "installing" into /home/codes/bin.
(cd Xfoil/bin && make xfoil INSTALLCMD=true CHK=-std=legacy)
cp Xfoil/bin/xfoil ../bin/xfoil
)
echo "built $(pwd)/bin/xfoil"
GOT=$(sha256sum bin/xfoil | cut -d' ' -f1)
if [ "$GOT" = "$EXPECTED_BIN_SHA" ]; then
  echo "binary SHA-256 matches the paper's binary ($GOT)"
else
  echo "note: binary SHA-256 $GOT differs from the paper's ($EXPECTED_BIN_SHA); expected with another toolchain"
fi
if [ "${SKIP_SELFTEST:-0}" != "1" ]; then
  "$PY" selftest_xfoil.py "${SELFTEST_POLARS:-8}"
fi

#!/usr/bin/env bash
# Reproducible build of the XFOIL 6.99 binary used by sim.py / build_table.py (exp/eng/airfoil/bin/xfoil).
# The frozen table data/xfoil_table.{jsonl,npz} is tracked, so this build is only needed to re-run
# build_table.py, validate.py or the referee's grading from scratch.
#
# Source : official MIT distribution, https://web.mit.edu/drela/Public/web/xfoil/xfoil6.99.tgz
#          (4,515,991 bytes; Last-Modified 23 Dec 2013)
# SHA-256: 5c0250643f52ce0e75d7338ae2504ce7907f2d49a30f921826717b8ac12ebe40
# Toolchain used for the paper: GNU Fortran 9.4.0 (Ubuntu 20.04), gcc, libx11-dev (plotlib links X11).
# Patch  : only plotlib/config.make is changed (double-precision plot library, matching bin/Makefile's
#          gfortran section, which as shipped already uses -fdefault-real-8 and links ../plotlib/libPlt_gDP.a):
#            PLTLIB = libPlt_gSP.a   ->  PLTLIB = libPlt_gDP.a
#            #DP = -fdefault-real-8  ->  DP = -fdefault-real-8
#          bin/Makefile and all Fortran sources are unmodified.
# Resulting binary flags: gfortran -O -fdefault-real-8 (bin/Makefile gfortran section with CHK empty).
# Check (27 Dec 2026): a rebuild with this script is not byte-identical to the binary used for the paper (embedded
# build paths differ) but gives digit-identical NACA 2412 polars (Re 1e6: alpha 2, 5, CL 0.8) to the original.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p xfoil_build bin
cd xfoil_build
[ -f xfoil6.99.tgz ] || curl -sSLO https://web.mit.edu/drela/Public/web/xfoil/xfoil6.99.tgz
echo "5c0250643f52ce0e75d7338ae2504ce7907f2d49a30f921826717b8ac12ebe40  xfoil6.99.tgz" | sha256sum -c -
rm -rf Xfoil && tar xzf xfoil6.99.tgz
sed -i -e 's/^PLTLIB = libPlt_gSP.a/PLTLIB = libPlt_gDP.a/' -e 's/^#DP = -fdefault-real-8/DP = -fdefault-real-8/' Xfoil/plotlib/config.make
(cd Xfoil/plotlib && make libPlt_gDP.a)
# CHK= disables the shipped debug traps (-fbounds-check -ffpe-trap=invalid,zero), which abort on benign FP events;
# INSTALLCMD=true stops the Makefile from "installing" into /home/codes/bin.
(cd Xfoil/bin && make xfoil INSTALLCMD=true CHK=)
cp Xfoil/bin/xfoil ../bin/xfoil
echo "built $(pwd)/../bin/xfoil"

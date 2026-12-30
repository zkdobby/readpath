"""Readpath: a Bittensor subnet whose miners make PDFs that screen readers read right."""

import os as _os

# One math thread per process: the scoring sandbox caps memory with RLIMIT_AS, and OpenBLAS sizes its buffers by
# core count, so on a 6 core host every scored child died before this (testnet NetUID 819, 30 Dec 2026).
for _var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    _os.environ.setdefault(_var, "1")

__version__ = "0.1.0"
SPEC_VERSION = 1  # protocol and scoring version; validators send it, miners echo it

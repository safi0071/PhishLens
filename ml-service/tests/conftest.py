"""Import and working-directory setup for the ml-service tests.

Three paths have to be importable:
  ml-service/ -> app, predict, urlfeatures
  research/  -> phishlens_audit.urlfeatures, which predict.py prefers
  repo root  -> the working directory the model-dir default is relative to

The working directory matters too. predict.py resolves its model directory from
PHISHLENS_MODEL_DIR, whose default ("ml-service/models") is relative, so it only
names the right directory when the process runs from the repository root. The
chdir below makes `pytest ml-service/tests` behave the same from any directory
while still exercising that default rather than papering over it with an
absolute override.
"""
import os
import sys
from pathlib import Path

_BACKEND = Path(__file__).resolve().parents[1]
_ROOT = _BACKEND.parent
_RESEARCH = _ROOT / "research"

for _p in (_BACKEND, _ROOT, _RESEARCH):
    if _p.is_dir() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

os.chdir(_ROOT)

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_RESEARCH = os.path.dirname(_HERE)        # research/  -> phishlens_audit
_ROOT = os.path.dirname(_RESEARCH)        # repo root  -> backend.predict

for _p in (_RESEARCH, _ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

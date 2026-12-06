"""Bounded reference-backend selection and isolated telemetry."""
import math
import time
from instruments import score_model

def select_backend(request='auto'):
    if request not in ('auto','python-cpu'):
        raise ValueError('backend has no verified reference implementation')
    p=score_model(1,1)
    if not math.isclose(p[0],p[2],abs_tol=1e-12) or abs(sum(p)-1)>1e-12:
        raise ArithmeticError('CPU reference self-check failed')
    return 'python-cpu'

def measure():
    backend=select_backend()
    results=[]
    for _ in range(5):
        start=time.perf_counter_ns()
        for _ in range(100): score_model(1.3,1.1,-.07)
        results.append(time.perf_counter_ns()-start)
    return dict(selected=backend,operation='100 Dixon-Coles grids, means 1.3/1.1, rho -0.07',
                samples_ns=results,median_ns=sorted(results)[2],workers=1,
                acceleration='No alternative has demonstrated parity and a measured speedup here.')

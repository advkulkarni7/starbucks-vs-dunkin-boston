"""Phase 5 gate: the pair math on the eight-origin fixture (plan Appendix)."""

import numpy as np
from scipy.sparse import csr_matrix

from coffee.scenarios.optimize import pair_union

# origins O1..O8; residents, jobs; reached by X, Y, Z; O7 and O8 are already served
RES = np.array([70, 100, 80, 60, 90, 0, 30, 20], float)
JOBS = np.array([5, 25, 15, 80, 30, 100, 35, 80], float)
REACH = {"X": [0, 1, 2, 6], "Y": [1, 2, 3], "Z": [3, 4, 5]}
SERVED = {6, 7}


def _m():
    rows, cols = [], []
    for j, k in enumerate("XYZ"):
        for o in REACH[k]:
            if o not in SERVED:  # new reach only
                rows.append(o)
                cols.append(j)
    return csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(8, 3))


def test_singles_and_pairs_match_the_appendix():
    s_res, u_res = pair_union(_m(), RES)
    s_job, u_job = pair_union(_m(), JOBS)
    assert list(s_res) == [250, 240, 150] and list(s_job) == [45, 120, 210]
    assert u_res[0, 1] == 310 and u_job[0, 1] == 125  # X + Y, never 490
    assert u_res[0, 2] == 400 and u_job[0, 2] == 255
    assert u_res[1, 2] == 330 and u_job[1, 2] == 250


def test_pareto_frontier():
    import numpy as np

    from coffee.scenarios.optimize import pareto

    a = np.array([10.0, 8.0, 6.0, 9.0, 3.0, 10.0])
    b = np.array([1.0, 5.0, 7.0, 2.0, 7.0, 0.5])
    assert pareto(a, b).tolist() == [True, True, True, True, False, False]

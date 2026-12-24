"""Phase 5A: the gain identities on a tiny fixture."""

import pandas as pd

from coffee.scenarios import candidates as K


def test_identities_detect_a_broken_row():
    ok = pd.DataFrame({"gross": [10.0], "overlap": [4.0], "new": [6.0], "rival_only": [1.0],
                       "neither": [5.0], "rival_unknown": [0.0]})  # fmt: skip
    assert K.identities(ok) == {"gross_identity": True, "new_identity": True, "rows": 1}
    bad = ok.assign(neither=4.0)
    assert not K.identities(bad)["new_identity"]

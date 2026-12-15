"""Tests des outils purs de pipelines/etudes/ligue_v5_hypotheses.py (aucune lecture de la base).
Lancer : python -I pipelines/etudes/test_ligue_v5_hypotheses.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import ligue_v5_hypotheses as L  # noqa: E402


def test_wilson():
    lo, hi = L.wilson(5, 10)
    assert 0.23 < lo < 0.24 and 0.76 < hi < 0.77
    assert L.wilson(0, 10)[0] == 0.0
    assert np.isnan(L.wilson(0, 0)[0])


def test_binom_sf():
    assert abs(L.binom_sf(0, 5, 0.3) - 1.0) < 1e-12
    assert abs(L.binom_sf(5, 5, 0.5) - 1 / 32) < 1e-12
    assert abs(L.binom_sf(1, 1, 0.2) - 0.2) < 1e-12


def test_rogan_gladen():
    assert L.rogan_gladen(0.1, 0.6, 0.1) == 0.0
    assert abs(L.rogan_gladen(0.35, 0.6, 0.1) - 0.5) < 1e-12
    assert L.rogan_gladen(0.9, 0.6, 0.1) == 1.0
    assert np.isnan(L.rogan_gladen(0.3, 0.1, 0.2))


def test_posterieur_crans():
    p = L.posterieur_crans(10.0, 10.0, 5.0, 1.0)
    assert abs(p.sum() - 1) < 1e-12 and p.argmax() == 2
    p = L.posterieur_crans(20.0, 10.0, 5.0, 1.0)  # médiane + 2β → cran 4
    assert p.argmax() == 4 and p[4] > 0.99
    p = L.posterieur_crans(10.0, 10.0, 5.0, 100.0)  # bruit énorme → presque uniforme
    assert p.max() < 0.21
    assert np.isnan(L.posterieur_crans(1, 1, 1, 0)).all()


def test_effet_fixe_retrouve_beta():
    rng = np.random.default_rng(1)
    lignes = []
    for j in range(10):
        base = rng.normal(20, 5)
        for m in range(8):
            t = int(rng.integers(0, 5))
            lignes.append({"player_id": j, "fixture_id": m, "t": t, "y": base + 3 * t + rng.normal(0, 0.1)})
    df = pd.DataFrame(lignes)
    c = L.intra(df, "y", ["t"], "player_id")
    b = L.ols(c[["t"]].to_numpy(), c.y.to_numpy())
    assert abs(b[0] - 3) < 0.05


def test_poids_grappes():
    rng = np.random.default_rng(L.GRAINE)
    w = L.poids_grappes(rng, ["a", "a", "b", "c", "c", "c"])
    assert w.sum() > 0 and w[0] == w[1] and w[3] == w[4] == w[5]


def test_complet_et_verdict():
    assert L.complet(True, 4, 120)
    assert not L.complet(True, 3, 120) and not L.complet(False, 4, 120) and not L.complet(True, 4, 0)
    assert L.verdict(1.0, (0.2, 1.8), 20) == "association présente"
    assert L.verdict(1.0, (-0.2, 1.8), 20).startswith("indéterminé")
    assert L.verdict(1.0, (0.2, 1.8), 7).startswith("indéterminé : n trop petit")


def test_ecarts_effet_fixe():
    """Δpart = part du match − moyenne des AUTRES matchs du même joueur dans la même version."""
    rows = []
    for m, part in enumerate([30, 20, 10]):
        rows.append({"groupe": "v5 ligue", "player_id": "p", "fixture_id": f"f{m}", "team_id": "A", "minutes": 30, "part": part,
                     "pts36": 10, "fga36": 10, "fgm": 4, "fga": 10})
    x = L.ecarts(pd.DataFrame(rows))
    assert list(x.d_part.round(6)) == [15.0, 0.0, -15.0]
    assert list(x.autres) == [2, 2, 2]


if __name__ == "__main__":
    n = 0
    for nom, fn in sorted(globals().items()):
        if nom.startswith("test_") and callable(fn):
            fn()
            n += 1
    print(f"{n} tests OK")

"""Vente d'après la rotation (22/12/2026, pipelines/vente_rotation.py). Sans base. python -I pipelines/test_vente_rotation.py"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etat_jour as ej  # noqa: E402
import passage_quotidien as pq  # noqa: E402
import plan_court as pc  # noqa: E402
import vente_rotation as vr  # noqa: E402

V = ej.charger_offres()["vente_rotation"]
P = vr.POSTES


def effectif(n=11, **chg):
    """n joueurs j00… : ajustement 60 − i à leur poste (i % 5), 20 de moins ailleurs ; le dernier est donc dehors."""
    fits = {(f"j{i:02d}", p): 60 - i - (0 if P[i % 5] == p else 20) for i in range(n) for p in P}
    js = [dict(pid=f"j{i:02d}", nom=f"Joueur {i:02d}", poste=P[i % 5], age=25, talent=5, en_vente=False, disponible=True) for i in range(n)]
    js[-1].update(chg)
    return fits, js


def test_onzieme_a_vendre():
    f, js = effectif()
    d = vr.decider(f, js, V)
    assert [j["nom"] for j in d["vendre"]] == ["Joueur 10"] and d["gardes"] == [], d
    assert len(set(d["titulaires"].values()) | set(d["remplacants"].values())) == 10  # une place par joueur


def test_dix_joueurs_ou_moins_aucune_vente():
    for n in (4, 8, 10):
        d = vr.decider(*effectif(n), V)
        assert d["vendre"] == [] and d["gardes"] == [], (n, d)


def test_jeune_garde_selon_le_talent():
    v = lambda **k: [j["nom"] for j in vr.decider(*effectif(**k), V)["vendre"]]  # noqa: E731
    assert v(age=17, talent=8) == [] and v(age=17, talent=None) == [] and v(age=17, talent=7) == ["Joueur 10"]
    assert v(age=19, talent=10) == ["Joueur 10"] and v(age=None) == []
    assert v(en_vente=True) == []


def test_polyvalent_reste():
    """Le 11e est gardé s'il vaut mieux qu'un autre à un poste à compléter : c'est l'autre qui sort."""
    f, js = effectif()
    f[("j10", "C")] = 58
    d = vr.decider(f, js, V)
    assert "Joueur 10" in list(d["titulaires"].values()) + list(d["remplacants"].values()) and len(d["vendre"]) == 1, d


def test_neuf_disponibles_au_moins():
    f, js = effectif()
    for j in js[:2]:
        j["disponible"] = False  # 9 disponibles : vendre en laisserait 8
    d = vr.decider(f, js, V)
    assert d["vendre"] == [] and "8 joueurs disponibles" in d["gardes"][0][1], d
    assert vr.decider(*effectif(), V, "ne pas vendre joueur 10")["vendre"] == []


def donnees(age=25, talent=5):
    f, js = effectif()
    js[-1].update(age=age, talent=talent)
    noms = {j["pid"]: j for j in js}
    return {"slot_fit": (["player_id", "name", "position", "slot", "fit"], [[p, noms[p]["nom"], noms[p]["poste"], s, x] for (p, s), x in f.items()]),
            "vendre": (["player_id", "name", "position", "age", "ps", "on_transfer_list"], [[j["pid"], j["nom"], j["poste"], j["age"], 50, False] for j in js]),
            "talents": (["player_id", "potential_est"], [[j["pid"], j["talent"]] for j in js]),
            "prix_cases": (["ps_band", "age_band", "n", "median"], [[b, a, 50, 400000] for b in (45, 50) for a in ("≤18", "≤21", "19-21", "22-25")])}


def test_ligne_du_plan_et_police():
    d = vr.depuis_donnees(donnees())
    t = pc.ligne_transferts({"achats": {"decisions": {}}, "ventes_rotation": d})
    assert "vends Joueur 10 (PG, 25 ans), hors des 10 places" in t and "accord écrit" in t and "à valider" not in t, t
    assert d["vendre"][0]["prix"] == 400000 and "police d'abord" in t, d
    c = pq.candidats_plan(donnees(), {}, dt.datetime(2026, 12, 22, 14, 0))
    assert [(x["nom"], x["type"]) for x in c] == [("Joueur 10", "vente")], c
    g = pc.ligne_transferts({"achats": {"decisions": {}}, "ventes_rotation": vr.depuis_donnees(donnees(17, 8))})
    assert "ventes : aucune — Joueur 10 hors rotation mais gardé (17 ans, talent 8)" in g, g
    assert "non évalué" in vr.texte(vr.depuis_donnees({}))


def test_matchs_joues_departagent():
    """Bonnet contre Bourdon : à niveau proche, celui qui produit reste ; sans matchs lus, compétences seules."""
    d = donnees()
    noms = [r[0] for r in d["vendre"][1]]
    d["matchs_60j"] = (["player_id", "minutes", "evaluation"], [[p, 360, 360 if p == "j10" else 0 if p == "j05" else 150] for p in noms])
    b = vr.bonus_matchs([dict(zip(d["matchs_60j"][0], r)) for r in d["matchs_60j"][1]])
    assert b["j10"] == 2 and b["j05"] < 0, b
    d["slot_fit"][1][:] = [r[:4] + [54.5 if (r[0], r[3]) == ("j10", "PG") else r[4]] for r in d["slot_fit"][1]]  # j05 vaut 55 au PG
    assert vr.depuis_donnees(d)["vendre"][0]["nom"] == "Joueur 05"
    d.pop("matchs_60j")
    assert vr.depuis_donnees(d)["vendre"][0]["nom"] == "Joueur 10"


if __name__ == "__main__":
    ko = 0
    for nom, f in sorted(globals().items()):
        if nom.startswith("test_"):
            try:
                f()
                print("OK ", nom)
            except Exception as e:  # noqa: BLE001
                ko += 1
                print("ECHEC", nom, type(e).__name__, str(e)[:500])
    sys.exit(1 if ko else 0)

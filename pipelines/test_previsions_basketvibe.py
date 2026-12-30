"""Prévisions de fiche, étalement des marqueurs et leurre (22/12/2026). Sans base.
Lancer : python -I pipelines/test_previsions_basketvibe.py
"""
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conseils_basketvibe as cs  # noqa: E402
import fiche_ligue_basketvibe as fl  # noqa: E402
import previsions_basketvibe as pv  # noqa: E402

CFG = fl.charger_config()
P = CFG["fiche"]["previsions"]
CAS = Path(__file__).resolve().parent / "jeu_essai" / "fiche_ligue" / "bc-gelrode-09-12-2026-12-09-1113.json"


def hist(fga, fg3a, n=6, role=3, focus=3, tir=3):
    return [dict(min=36, fga=fga + (i % 2) * 2 - 1, fg3a=fg3a + (i % 2) * 2 - 1, role=role, focus=focus, tir=tir) for i in range(n)]


def test_attendu_suit_les_reglages():
    j = {"nom": "A", "historique": hist(15, 5)}
    n = pv._joueur(j, dict(role=3, focus=3, tir=3), "tirs36", P)
    h = pv._joueur(j, dict(role=5, focus=5, tir=3), "tirs36", P)
    assert n["attendu"] == 15.0 and n["bas"] < 15 < n["haut"] and round(h["attendu"] - n["attendu"], 1) == 8.0, (n, h)  # 2 × 2,80 + 2 × 1,19
    assert pv._joueur(j, dict(role=3, focus=3, tir=1), "tirs3_36", P)["attendu"] == 0  # 5 − 2 × 2,73 : jamais négatif
    deja = {"nom": "A", "historique": hist(15, 5, role=5)}  # matchs joués à Rôle 5 : ramenés au neutre
    assert pv._joueur(deja, dict(role=5, focus=3, tir=3), "tirs36", P)["attendu"] == 15.0
    assert pv._joueur({"nom": "A", "historique": hist(15, 5, n=4)}, dict(role=3, focus=3, tir=3), "tirs36", P) is None
    assert pv._joueur({"nom": "A"}, dict(role=3, focus=3, tir=3), "tirs36", P) is None


def test_zone():
    adv = {"adresse_adv": {"X": dict(r2=50, t2=100, r3=30, t3=100)}}
    m = pv._zone(adv, {"X": (3, "Middle")}, P)
    p = pv._zone(adv, {"X": (3, "Perimeter")}, P)
    assert [round(b["attendu"] - a["attendu"], 1) for a, b in zip(m, p)] == [2.5, -2.5], (m, p)
    assert pv._zone({"adresse_adv": {}}, {}, P) == []  # adversaire sans match en base


def test_jugement_et_bilan():
    att = [dict(qui="Bonnet", mesure="tirs36", attendu=20, bas=16, haut=24), dict(qui="Boyer", mesure="tirs36", attendu=10, bas=8, haut=12),
           dict(qui="Banc", mesure="tirs36", attendu=10, bas=8, haut=12)]
    c = dict(pv.conseils([("Rôle et Off. focus", att)], {}, P)[0], statut="ouvert")
    d = {"joueurs": [dict(name="Thibault Bonnet", min=36, fga=22, fg3a=5), dict(name="Naël Boyer", min=24, fga=12, fg3a=1),
                     dict(name="Un Banc", min=4, fga=1, fg3a=0)], "adverses": [], "match": {}}
    statut, detail = cs.juger(c, d)
    assert statut == "non conforme" and "(1 sur 2 dans l'intervalle)" in detail[0] and "Boyer 18,0 au lieu de 10,0" in detail[0], detail
    assert pv.bilan([dict(c, statut=statut, detail=detail)]) == {"Rôle et Off. focus": (1, 2, 1)}
    assert "aucune jugée" in pv.ligne_bilan([]) and "1 sur 2 en 1 match" in pv.ligne_bilan([dict(c, statut=statut, detail=detail)])
    assert cs.juger(c, dict(d, joueurs=[]))[0] == "non testé"  # personne n'a joué : jamais un échec
    z = pv.conseils([("Zone", [dict(qui="adversaire", mesure="adv3", attendu=30, bas=20, haut=40)])], {}, P)[0]
    assert cs.juger(z, dict(d, adverses=[dict(fgm=10, fga=20, fg3m=5, fg3a=10)]))[0] == "non conforme"
    assert cs.juger(z, dict(d, adverses=[dict(fgm=10, fga=20)]))[0] == "non testé"  # ancien rapport sans tirs à 3


def test_marqueurs_etales():
    noms = "ABCDEFGHIJ"
    d = {"joueurs": [dict(nom=n, age=25, pts_ligue=p, min_ligue=360) for n, p in zip(noms, (300, 280, 260, 240, 50, 40, 30, 20, 10, 5))]}
    S = fl.POSTES
    cinq = {"Q1": dict(zip(S, "ABCDE")), "Q2": dict(zip(S, "ABCDE")), "Q3": dict(zip(S, "FGHIJ")), "Q4": dict(zip(S, "FGHIJ")), "Prol.": dict(zip(S, "ABCDE"))}
    c, manque = fl.etaler_marqueurs(cinq, d, CFG)
    assert manque == {} and all(len(set("ABCD") & set(c[q].values())) == 2 for q in ("Q1", "Q2", "Q3", "Q4")), c
    compte = lambda x: {n: sum(n in x[q].values() for q in ("Q1", "Q2", "Q3", "Q4")) for n in noms}  # noqa: E731
    assert compte(c) == compte(cinq) and all(len(set(x.values())) == 5 for x in c.values())  # minutes inchangées
    jeunes = {"joueurs": [dict(j, age=18, academie=True) for j in d["joueurs"]]}
    assert fl.etaler_marqueurs(cinq, jeunes, CFG) == (cinq, {"Q3": 0, "Q4": 0})  # aucun échange de jeune : dit, pas caché
    un = {"joueurs": [dict(j, pts_ligue=j["pts_ligue"] if j["nom"] == "A" else None) for j in d["joueurs"]]}
    assert fl.etaler_marqueurs(cinq, un, CFG) == (cinq, {})  # un seul marqueur connu : rien


def test_mesures_appris():
    """28/12 (« tu dois apprendre des choses ») : ce que le relevé du jour établit de neuf est rendu en clair, comparé au relevé d'avant, pas à lui-même."""
    import datetime as dt
    import tempfile
    from types import SimpleNamespace as NS
    import passage_quotidien as pq
    import reponse_finale as rf
    l = lambda x: f"points par tir | {x} | +0.02 [-0.01 ; +0.05] | -0.06 [-0.09 ; -0.03] * | +0.00 [-0.02 ; +0.02]"  # noqa: E731
    sortie = lambda x: lambda c, **k: NS(returncode=0, stdout=l(x) if "curseurs" in c[-1] else "", stderr="")  # noqa: E731
    with tempfile.TemporaryDirectory() as d:
        assert not [x for x in pq.mesures_tactique(dt.date(2026, 12, 28), sortie("+0.09 [-0.01 ; +0.17]"), d) if x.startswith("appris")]
        for _ in range(2):  # relancé le même jour : même réponse
            r = pq.mesures_tactique(dt.date(2026, 12, 29), sortie("+0.09 [+0.01 ; +0.17] *"), d)
            assert r[1:] == ["appris : points par tir, un cran de Rôle : établi (+0,09 [+0,01 ; +0,17])"], r
    t = rf.construire(dt.date(2026, 12, 29), dt.datetime(2026, 12, 29, 0, 30), "", [], [], "Agents : aucun", [], "poussé", None, exports_avant=["le Marché (toutes les pages)"],
                      appris=["défense, zone Rim, réussite adverse à 2 : établi (−3,4)", "tirs / 36, un cran de Off. focus : établi (+1,3)"])
    assert "- Défense zone Rim : −3,4 % de réussite adverse à 2 points, c’est sûr" in t and "- Focus offensif, un cran de plus : +1,3 tir pour 36 min, c’est sûr" in t \
        and rf.fautes(t) == [], (t, rf.fautes(t))


def test_mesures_du_lundi():
    import datetime as dt
    import tempfile
    from types import SimpleNamespace as NS
    import passage_quotidien as pq
    faux = lambda c, **k: NS(returncode=int("defense" in c[-1]), stdout="tableau", stderr="panne")  # noqa: E731
    with tempfile.TemporaryDirectory() as d:
        assert pq.mesures_tactique(dt.date(2026, 12, 22), faux, d)[0].startswith("mesures de la tactique : mesures-tactique-2026-12-22.md")  # un mardi : chaque jour depuis le 28/12
        r = pq.mesures_tactique(dt.date(2026, 12, 28), faux, d)
        assert r == ["mesures de la tactique : mesures-tactique-2026-12-28.md ; en échec : defense_adversaires"], r
        assert "tableau" in (Path(d) / "mesures-tactique-2026-12-28.md").read_text(encoding="utf-8")


def test_leurre():
    d = json.loads(CAS.read_text(encoding="utf-8"))
    d["neutralisation"] = {"indice": dict(equipe="X", n=12, moyenne=-8, ic=[-10, -6], details=[], exclus=0), "temoin": dict(n=900, moyenne=-2.5, ic=[-3, -2])}
    cinq = fl.composer(d, CFG)
    fat = fl.disponibles(d, CFG)[2]
    reg, ant = fl.reglages_joueurs(d, CFG, cinq, fat)
    calme = copy.deepcopy(d)
    calme["neutralisation"]["indice"]["ic"] = [-9, 3]
    regc, _ = fl.reglages_joueurs(calme, CFG, cinq, fat)
    # Lefebvre (24,0 pts/36) visé : leurre ; Legrand (16,8, deuxième marqueur) prend le jeu ; sans neutralisation, plan A
    assert regc["Lefebvre"][:2] == (5, 5) and reg["Lefebvre"][:2] == (3, 3) and reg["Legrand"][:2] == (5, 5), (reg, regc)
    assert sum(r[1] == 5 for r in reg.values()) == 1 and any("leurre" in x for x in ant), reg


if __name__ == "__main__":
    echecs = 0
    for nom, f in sorted(globals().items()):
        if nom.startswith("test_"):
            try:
                f()
                print("OK ", nom)
            except AssertionError as e:
                echecs += 1
                print("ECHEC", nom, str(e)[:600])
    sys.exit(1 if echecs else 0)

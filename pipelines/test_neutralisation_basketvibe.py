"""Tests de l'indice de neutralisation (pipelines/neutralisation_basketvibe.py) et de la section « Anticipation » de la fiche de
ligue (09/12/2026). Données figées, sans base.
Lancer : python -I pipelines/test_neutralisation_basketvibe.py   (code 1 si un cas se trompe)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_ligue_basketvibe as fl  # noqa: E402
import neutralisation_basketvibe as nb  # noqa: E402

REEL = nb.charger_config()
A = dict(REEL, matchs_min=2)  # données de synthèse à 2 matchs ; le vrai seuil (5) : test_peu_de_matchs_inconnu
CFG = fl.charger_config()
FIGE = Path(__file__).resolve().parent / "jeu_essai" / "neutralisation" / "bc-gelrode-2026-12-09.json"


def _r(fx, day, team, pid, pts, mn=36):
    return {"fixture_id": fx, "day": day, "team": team, "player_id": pid, "name": pid, "position": "SF", "min": mn, "pts": pts}


def donnees_synthese():
    """G joue f1 (contre H) et f3 (contre K). H1 : 36 pts/36 hors f1, 18 en f1 → −18 ; K1 : 30 hors f3, 20 en f3 → −10.
    Les joueurs de G n'ont que 72 min (36 hors du match) : sous min_saison, leurs matchs ne comptent pas comme défenseur adverse."""
    L = []
    for fx, d, eq in [("f1", "2026-11-01", ("G", "H")), ("f2", "2026-11-02", ("H", "K")), ("f3", "2026-11-03", ("G", "K")),
                      ("f4", "2026-11-04", ("K", "H"))]:
        pts = {"f1": {"H1": 18, "H2": 10, "G1": 20}, "f2": {"H1": 36, "H2": 10, "K1": 30, "K2": 5},
               "f3": {"K1": 20, "K2": 5, "G1": 20}, "f4": {"H1": 36, "H2": 10, "K1": 30, "K2": 5}}[fx]
        L += [_r(fx, d, p[0], p, v) for p, v in pts.items()]
    return {"saison": "s", "jour": "2026-11-05", "lignes": L}


def test_indice_synthese():
    ind = nb.indice(donnees_synthese(), "G", A)
    assert ind["n"] == 2 and ind["moyenne"] == -14.0, ind
    assert [d["joueur"] for d in ind["details"]] == ["H1", "K1"] and [d["ecart"] for d in ind["details"]] == [-18.0, -10.0]
    assert ind["ic"][0] >= -18.0 and ind["ic"][1] <= -10.0, ind["ic"]


def test_temoin_et_verdict():
    tem = nb.temoin(donnees_synthese(), A)
    assert tem["n"] == 6 and tem["moyenne"] == 0.0 and tem["exclus"] == 2, tem
    ind = nb.indice(donnees_synthese(), "G", A)
    assert nb.verdict(ind, tem) == "neutralise plus que la ligue"
    assert nb.verdict(nb.indice(donnees_synthese(), "G", REEL), tem) == "inconnu"  # 28/12 : 2 matchs < matchs_min
    assert nb.verdict(dict(ind, ic=(-5.0, 3.0)), tem) == "indistinct de la ligue"
    assert nb.verdict(dict(ind, ic=None), tem) == "inconnu"
    assert "(déduit)" in nb.resume(ind, tem)


def test_deux_saisons_moyennes_separees():
    """28/12 (utilisateur : « tu regardes plusieurs matchs ») : la saison précédente compte ; la moyenne d'un joueur est celle de la même saison."""
    s1 = [dict(r, saison="s1") for r in donnees_synthese()["lignes"]]
    s2 = [dict(r, saison="s2", fixture_id="b" + r["fixture_id"], day="2026-12-" + r["day"][-2:], pts=r["pts"] / 2) for r in donnees_synthese()["lignes"]]
    ind = nb.indice({"lignes": s1 + s2}, "G", A)
    assert ind["n"] == 4 and [d["ecart"] for d in ind["details"]] == [-18.0, -10.0, -9.0, -5.0], ind


def test_lire_deux_saisons():
    """28/12 : les deux dernières saisons commencées avant le match, une tranche de 7 jours par requête."""
    vues = []

    def executer(q):
        vues.append(q)
        if "limit" in q:
            return ["season_id", "debut"], [("s2", "2026-12-01"), ("s1", "2026-11-20")]
        return ["fixture_id", "saison", "day", "team", "player_id", "name", "position", "min", "pts"], []
    d = nb.lire("2026-12-28", executer)
    assert d["saison"] == "s2" and "limit 2" in vues[0] and "'2026-12-28'" in vues[0], vues[0]
    assert len(vues) == 1 + 6 and "between '2026-11-20' and '2026-11-26'" in vues[1] and all("in ('s2', 's1')" in q for q in vues[1:]), vues[1]


def test_match_sans_repere_compte_par_la_moyenne_de_la_ligue():
    """28/12 : club d'une autre ligue dont seuls quelques matchs sont exportés, joueurs d'en face jamais vus ailleurs : le meilleur marqueur du match
    contre la moyenne des meilleurs marqueurs (f1 à f4 : 20, 18, 36, 30, 20, 20, 36, 30 = 26,25 ; avec z1 20 et 15 : 24,5), sur l'échelle du témoin."""
    d = donnees_synthese()
    d["lignes"] += [_r("z1", "2026-11-05", "Z", "Z1", 20), _r("z1", "2026-11-05", "W", "W1", 15)]
    ind, tem = nb.indice(d, "Z", A), nb.temoin(d, A)
    assert ind["n"] == 1 and ind["details"][0]["repere"] == "ligue" and ind["details"][0]["joueur"] == "W1", ind
    assert ind["details"][0]["ecart"] == round(15 - 24.5 + tem["moyenne"], 1), ind
    assert "moyenne des meilleurs marqueurs" in nb.lignes(ind, tem)[1]


def test_trait_reel_une_moitie_predit_l_autre():
    """28/12 : preuve que l'indice dit quelque chose d'une équipe (données figées du 09/12) : corrélation entre moitiés de matchs."""
    d = json.loads(FIGE.read_text(encoding="utf-8"))
    par = {}
    for x in nb._ecarts(d["lignes"], None, A)[1]:
        par.setdefault(x["defense"], []).append(x["ecart"])
    p = [(sum(v[::2]) / len(v[::2]), sum(v[1::2]) / len(v[1::2])) for v in par.values() if len(v) >= 8]
    mx, my = sum(a for a, _ in p) / len(p), sum(b for _, b in p) / len(p)
    r = sum((a - mx) * (b - my) for a, b in p) / (sum((a - mx) ** 2 for a, _ in p) * sum((b - my) ** 2 for _, b in p)) ** 0.5
    assert len(p) == 71 and 0.4 < r < 0.65, (len(p), r)


def test_indice_meme_resultat_a_chaque_lancement():
    d = donnees_synthese()
    assert nb.indice(d, "G", A)["ic"] == nb.indice(d, "G", A)["ic"]  # graine fixe


def _ant(verdict_ic):
    j = [{"nom": "Bonnet", "pts_ligue": 300, "min_ligue": 400}, {"nom": "Lefebvre", "pts_ligue": 260, "min_ligue": 400},
         {"nom": "Richard", "pts_ligue": 80, "min_ligue": 400}, {"nom": "Gimenez", "pts_ligue": 170, "min_ligue": 400},
         {"nom": "Fournier", "pts_ligue": 120, "min_ligue": 400}, {"nom": "Baron", "pts_ligue": 0, "min_ligue": 0}]
    cinq = {q: {"PG": "Richard", "SG": "Bonnet", "SF": "Gimenez", "PF": "Lefebvre", "C": "Fournier"} for q in ["Q1", "Q2", "Q3", "Q4"]}
    of_ = {"Bonnet": 5, "Lefebvre": 3, "Richard": 1, "Gimenez": 3, "Fournier": 3, "Baron": 3}
    neu = {"indice": {"equipe": "BC Gelrode", "n": 15, "moyenne": -6.0, "ic": verdict_ic, "exclus": 0, "details": []},
           "temoin": {"n": 1000, "moyenne": -2.0, "ic": (-2.5, -1.5), "exclus": 0}}
    return fl.anticipation({"joueurs": j, "neutralisation": neu}, CFG, cinq, of_)


def test_anticipation_plan_b_applique_si_neutralise_plus():
    L, plan_b = _ant((-9.0, -3.0))
    t = "\n".join(L)
    assert "Anticipation" in L[0] and "avant le match" in L[1] and "(déduit)" in t
    # étude du Match Engine du 09/12 (docs/etudes/2026-12-09-match-engine.md) : −9,79 [−13,53 ; −6,20], 13 joueurs-matchs, 10 matchs
    assert "Perte possible si Intense : -9,8 pts/36 [-13,5 ; -6,2] (13 joueurs-matchs, 10 matchs)" in t, t
    assert "2026-12-09-match-engine.md" in t and "-8,8 pts/36" not in t  # l'ancienne valeur ne sert plus d'estimation
    assert "si Intense, ≈ 17,2 pts/36 [13,5 ; 20,8]" in t, t  # 27,0 − 9,79 ; 27,0 − 13,53 ; 27,0 − 6,20
    assert "Bonnet (Off. focus 5, 27,0 pts/36" in t and "Lefebvre (Off. focus 3, 23,4" not in t  # 23,4 < 24 et pas Primary
    assert "volume repris par Lefebvre" in t, t
    assert plan_b == {"Bonnet": 3, "Lefebvre": 5}, plan_b  # 22/12 (utilisateur) : le marqueur visé sert de leurre, le deuxième prend le jeu


def test_anticipation_relais_deuxieme_marqueur():
    """Cas du 09/12 (BC Gelrode) : Lefebvre et Legrand tous deux Primary. 22/12 (utilisateur) : un seul leurre, le meilleur marqueur ;
    le relais est le deuxième marqueur, visé ou non ; les autres gardent le plan A."""
    j = [{"nom": n, "pts_ligue": p, "min_ligue": 360} for n, p in [("Lef", 240), ("Leg", 168), ("Ber", 135), ("Fou", 107), ("Ric", 77)]]
    cinq = {q: {"PG": "Ric", "SG": "Ber", "SF": "Leg", "PF": "Lef", "C": "Fou"} for q in ["Q1", "Q2", "Q3", "Q4"]}
    of_ = {"Lef": 5, "Leg": 5, "Ber": 3, "Fou": 3, "Ric": 1}
    neu = {"indice": {"equipe": "X", "n": 15, "moyenne": -6.0, "ic": (-9.0, -3.0), "exclus": 0, "details": []},
           "temoin": {"n": 1000, "moyenne": -2.0, "ic": (-2.5, -1.5), "exclus": 0}}
    L, plan_b = fl.anticipation({"joueurs": j, "neutralisation": neu}, CFG, cinq, of_)
    assert any(l.startswith("- Lef") and "volume repris par Leg" in l for l in L), L
    assert plan_b == {"Lef": 3, "Leg": 5}, plan_b


def test_anticipation_plan_a_garde_si_indistinct():
    L, plan_b = _ant((-8.0, 1.0))
    assert plan_b == {} and any("non appliqué (indistinct de la ligue)" in l and l.startswith("Anticipation (hypothèse) : ") for l in L)


def test_anticipation_sans_indice():
    L, plan_b = fl.anticipation({"joueurs": [{"nom": "A", "pts_ligue": 300, "min_ligue": 360}]}, CFG,
                                {q: {"PG": "A", "SG": "x", "SF": "y", "PF": "z", "C": "w"} for q in ["Q1", "Q2", "Q3", "Q4"]}, {"A": 5})
    assert plan_b == {} and any("inconnu" in l for l in L)


def test_annexe_sans_lignes_perimees():
    for f in sorted((Path(__file__).resolve().parent / "jeu_essai" / "fiche_ligue").glob("*.md")):
        t = f.read_text(encoding="utf-8")
        assert "3 partout" not in t and "Perimeter pour tous" not in t, f.name


def test_fige_reel_bc_gelrode():
    """Données réelles figées le 09/12 (saison de ligue avant le match contre BC Gelrode) : effectif et cohérence."""
    if not FIGE.exists():
        raise AssertionError(f"{FIGE} absent")
    d = json.loads(FIGE.read_text(encoding="utf-8"))
    ind, tem = nb.indice(d, "BC Gelrode", A), nb.temoin(d, A)
    assert ind["n"] >= 10 and tem["n"] > 10 * ind["n"], (ind["n"], tem["n"])
    assert all(x["defense"] == "BC Gelrode" and x["attaque"] != "BC Gelrode" for x in ind["details"])
    assert ind["ic"][0] <= ind["moyenne"] <= ind["ic"][1]


if __name__ == "__main__":
    echecs = 0
    for nom, f in sorted(globals().items()):
        if nom.startswith("test_"):
            try:
                f()
                print("OK ", nom)
            except AssertionError as e:
                echecs += 1
                print("ECHEC", nom, e)
    sys.exit(1 if echecs else 0)

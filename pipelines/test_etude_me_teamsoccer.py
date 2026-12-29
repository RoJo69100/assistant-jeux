"""Étude du moteur Team Soccer : calculs sur des matchs inventés, sans base.

  python -I pipelines/test_etude_me_teamsoccer.py   (code 1 si un cas se trompe)
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etude_me_teamsoccer as e  # noqa: E402

PASSER, DRIBBLER = "Passer → milieux", "Dribbler"
CASES = ("Dégager", PASSER, PASSER, "Passer → attaquants", "Tirer")
MILIEU = {"player_id": 7, "name": "Milieu Sept", "team_id": 18, "zone": "MIL", "passing": 60, "dribbling": 62, "crosses": 40,
          "finishing": 50}


def avec(k, valeur, cases=CASES):
    return cases[:k] + (valeur,) + cases[k + 1:]


def match(i, **autres):
    m = {"match_id": i, "my_team_id": 18, "match_date": f"2026-12-{1 + i % 28:02d}T18:00:00+00:00", "competition": "ligue",
         "venue": "domicile", "home_team": "Cows", "away_team": "BOT", "home_score": 1, "away_score": 0, "is_bot": True,
         "note_adv": 60, "note_nous": 70}
    m.update(autres)
    return m


def evenements(actions):
    """[(équipe, joueur, issue)] -> événements au format lu ; issue : 'tir', 'but', 'perdu', 'vole' (dernier événement à l'adversaire)."""
    res, but = [], 0

    def ajoute(type_, equipe, n, joueur=None):
        res.append([str(len(res) + 1), type_, equipe, f"p{n}", None if joueur is None else str(joueur), None, None, None, str(but), "0"])
    for n, (equipe, joueur, issue) in enumerate(actions):
        ajoute("play_buildup", equipe, n, joueur)
        if issue in ("tir", "but"):
            ajoute("play_resolution", equipe, n, joueur)
            but += issue == "but"
            ajoute("goal" if issue == "but" else "save", equipe, n, joueur)
        else:
            ajoute("play_lost_intercept", {"vole": {"local": "visitor", "visitor": "local"}[equipe]}.get(issue, equipe), n)
    return res


def compo(i, cases=CASES, formation="1-4-4-2", etiquette="MC"):
    return {"match_id": i, "team_id": 18, "formation": formation, "style": "neutral", "joueurs": {7: (etiquette, cases)}}


def essai_consigne(tirs_passe, tirs_dribble, matchs=12, actions=10):
    """`matchs` matchs par consigne, `actions` actions du joueur 7 par match, dont `tirs_*` finissent par un tir (± 1 d'un match à l'autre)."""
    lu, compos = {"matchs": [], "actions": []}, []
    for i in range(2 * matchs):
        dribble = i % 2
        tirs = (tirs_dribble if dribble else tirs_passe) + (i // 2) % 2
        lu["matchs"].append(match(i))
        lu["actions"].append({"match_id": i, "version": "v3", "evts": evenements(
            [("local", 7, "tir" if n < tirs else "perdu") for n in range(actions)] + [("visitor", None, "tir")])})
        compos.append(compo(i, avec(2, DRIBBLER) if dribble else CASES))
    return lu, compos


def test_une_action_appartient_a_l_equipe_qui_la_commence():
    """Une attaque adverse interceptée par nous n'est pas une attaque à nous (et le rapport le compte)."""
    m = match(1)
    actions = e.actions_du_match(m, evenements([("local", 7, "but"), ("visitor", 90, "vole"), ("local", 7, "vole")]))
    assert [a["nous"] for a in actions] == [True, False, True] and [a["mixte"] for a in actions] == [False, True, True]
    r = e.rapport_match(m, actions)
    assert (r["my_attacks"], r["opp_attacks"], r["my_shots"], r["my_lost"], r["my_team_id"]) == (2, 1, 1, 1, 18), r
    assert actions[0]["but"] and not actions[2]["but"]


def test_ecart_sur_seulement_avec_des_matchs_des_deux_cotes():
    a = [(i, 2 + i % 2, 10) for i in range(10)]
    b = [(100 + i, 6 + i % 2, 10) for i in range(10)]
    x = e.ecart({"s": (a, b)})
    assert abs(x["ecart"] - 0.4) < 1e-9 and x["bas"] > 0.2 and x["actions"] == (100, 100) and x["matchs"] == (10, 10), x
    assert e.ecart({"s": (a, [(100, 6, 10)])}) is None  # un seul match d'un côté : aucune marge d'erreur, donc aucun écart
    assert e.ecart({"s": (a, [])}) is None


def test_plus_de_comparaisons_plus_large():
    a = [(i, 2 + i % 3, 10) for i in range(6)]
    b = [(100 + i, 4 + i % 3, 10) for i in range(6)]
    seul, dix = e.ecart({"s": (a, b)}), e.ecart({"s": (a, b)}, 10)
    assert dix["bas"] < seul["bas"] and dix["haut"] > seul["haut"]


def test_consigne_mesuree_remplace_la_regle_fixe():
    et = e.mesurer(*essai_consigne(2, 6), [MILIEU])
    assert "erreur" not in et, et
    assert e.remplacer(et, "MC", 2, PASSER, MILIEU) == DRIBBLER
    assert e.remplacer(et, "MC", 3, PASSER, MILIEU) == PASSER and e.remplacer(et, "DL", 2, PASSER, MILIEU) == PASSER
    assert e.remplacer(None, "MC", 2, PASSER, MILIEU) == PASSER
    faible = dict(MILIEU, dribbling=20)  # plus faible en Conduite que le joueur mesuré : la mesure ne dit rien de lui
    assert e.remplacer(et, "MC", 2, PASSER, faible) == PASSER
    phrases = " | ".join(e.phrases(et))
    assert "mesures sûres appliquées" in phrases and "Milieu, zone Médiane : Dribbler mieux que Passer → milieux, +40 points de tirs [" in phrases, phrases


def test_ecart_faible_ou_trop_peu_d_actions_garde_la_regle_fixe():
    for lu, compos in (essai_consigne(3, 3), essai_consigne(1, 8, matchs=5)):
        et = e.mesurer(lu, compos, [MILIEU])
        assert et["regles"] == {} and e.remplacer(et, "MC", 2, PASSER, MILIEU) == PASSER
    assert "pas encore mesuré : 50 actions sur 80" in e.etat_consignes(et), e.etat_consignes(et)


def test_deux_consignes_changees_a_la_fois_ne_se_comparent_pas():
    lu, compos = essai_consigne(2, 6)
    for c in compos:
        if c["joueurs"][7][1][2] == DRIBBLER:
            c["joueurs"][7] = ("MC", avec(3, DRIBBLER, c["joueurs"][7][1]))
    et = e.mesurer(lu, compos, [MILIEU])
    assert et["regles"] == {} and "0 action sur 80" in e.etat_consignes(et), e.etat_consignes(et)


def test_un_axial_ne_centre_jamais_meme_mesure():
    """Règle confirmée le 23/10 : seuls les latéraux et les ailiers centrent ; un central ne dribble pas."""
    et = {"regles": {("milieu", 3, "Passer → attaquants"): [("Centrer → attaquants", -99, "")],
                     ("défenseur central", 2, PASSER): [(DRIBBLER, -99, "")]}}
    assert e.remplacer(et, "MC", 3, "Passer → attaquants", MILIEU) == "Passer → attaquants"
    assert e.remplacer(et, "ML", 3, "Passer → attaquants", MILIEU) == "Centrer → attaquants"
    assert e.remplacer(et, "DC", 2, PASSER, MILIEU) == PASSER


def formations(buts_a, buts_b, matchs, bot_b=True):
    lu, compos = {"matchs": [], "actions": []}, []
    for i in range(2 * matchs):
        b = i % 2
        lu["matchs"].append(match(i, home_score=(buts_b if b else buts_a) + (i // 2) % 2, is_bot=not b or bot_b,
                                  away_team="BOT" if not b or bot_b else "Humains FC"))
        lu["actions"].append({"match_id": i, "version": "v3", "evts": evenements([("local", 7, "tir"), ("visitor", None, "tir")])})
        compos.append(compo(i, formation="1-3-5-2" if b else "1-4-4-2"))
    return lu, compos


def test_formation_mesuree_a_adversaire_egal():
    et = e.mesurer(*formations(1, 3, 12), [MILIEU])
    assert e.formation_mesuree(et, "1-4-4-2")[0] == "1-3-5-2" and e.formation_mesuree(et, "1-3-5-2")[0] == "1-3-5-2"
    assert "+2" in e.formation_mesuree(et, "1-4-4-2")[1], e.formation_mesuree(et, "1-4-4-2")
    et = e.mesurer(*formations(1, 1, 12), [MILIEU])
    assert "formations : pas de différence sûre" in e.phrases(et)[0] and "aucune différence sûre" in e.etat_formations(et), e.phrases(et)
    et = e.mesurer(*formations(1, 3, 6), [MILIEU])
    assert e.formation_mesuree(et, "1-4-4-2") == ("1-4-4-2", None) and "6 matchs sur 10" in e.etat_formations(et), e.etat_formations(et)
    et = e.mesurer(*formations(1, 3, 12, bot_b=False), [MILIEU])  # l'une contre des BOT, l'autre contre des humains : rien à comparer
    assert e.formation_mesuree(et, "1-4-4-2") == ("1-4-4-2", None) and "0 match sur 10" in e.etat_formations(et)
    assert e.formation_mesuree(None, "1-4-4-2") == ("1-4-4-2", None)


XI = [("GB", {"player_id": 1, "name": "Gardien"}, ("Dégager",) * 5),
      ("DC", {"player_id": 2, "name": "Central", "passing": 50, "dribbling": 50}, CASES),
      ("ML", {"player_id": 8, "name": "Loin", "passing": 30, "dribbling": 90}, avec(2, DRIBBLER)),
      ("MC", MILIEU, CASES)]


def test_prochain_test_une_seule_consigne():
    """Le milieu dont Passe et Conduite sont les plus proches ; une seule case change ; le nombre de matchs vient de ses actions."""
    lu, compos = essai_consigne(2, 6, matchs=1)
    et = e.mesurer({"matchs": lu["matchs"][:1], "actions": lu["actions"][:1]}, compos[:1], [MILIEU])
    t = e.prochain_test(et, XI, "1-4-4-2", "neutral")
    assert (t["player_id"], t["zone"], t["valeur"], t["habituelle"]) == (7, 2, DRIBBLER, PASSER), t
    assert t["matchs"] == 8 + 7, t  # 10 actions par match : 80 avec la consigne changée, 70 encore avec l'habituelle
    assert "Milieu Sept" in t["texte"] and "Médiane" in t["texte"] and "environ 15 matchs" in t["texte"], t["texte"]
    # un match joué avec la consigne changée de plus que l'habituelle : le suivant sert de témoin
    et = e.mesurer({"matchs": lu["matchs"][1:], "actions": lu["actions"][1:]}, compos[1:], [MILIEU])
    t = e.prochain_test(et, XI, "1-4-4-2", "neutral")
    assert t["player_id"] == 7 and t["valeur"] == PASSER and "témoin" in t["texte"], t
    # sans match lu pour ce poste, aucun nombre inventé
    et = e.mesurer({"matchs": lu["matchs"][:1], "actions": lu["actions"][:1]}, [], [MILIEU])
    t = e.prochain_test(et, XI, "1-4-4-2", "neutral")
    assert t["matchs"] is None and "calculé après sa première page" in t["texte"], t


def test_question_tranchee_on_passe_a_la_suivante():
    et = e.mesurer(*essai_consigne(2, 6), [MILIEU])
    t = e.prochain_test(et, XI, "1-4-4-2", "neutral")
    assert t is None or t["zone"] != 2 or t["player_id"] != 7, t


def test_competence_qui_va_avec_les_tirs():
    """Un joueur = une observation ; sans assez de joueurs, aucune compétence n'est citée."""
    joueurs = [dict(MILIEU, player_id=i, name=f"J{i}", dribbling=50 + 5 * i, passing=60 + (i % 2)) for i in range(10)]
    obs = [{"pid": i, "club": 18, "match": m, "n": 10, "tirs": min(9, i), "etiquette": "MC"} for i in range(10) for m in range(3)]
    r = e.competences_utiles(obs, joueurs)["MIL"]
    assert r["joueurs"] == 10 and r["liens"][0][0] == "dribbling" and r["liens"][0][2] > 0, r
    assert e.competences_utiles(obs[:9], joueurs)["MIL"]["liens"] == []


def test_formation_adverse_lue_dans_les_notes():
    postes = [{"match_id": 1, "side": "away", "pos": p, "n": n} for p, n in (("POR", 1), ("LAT", 2), ("DFC", 2), ("EXT", 2), ("MC", 2), ("DEL", 2))]
    assert e.formations_lues(postes) == {(1, "away"): "1-4-4-2"}
    assert e.formations_lues(postes + [{"match_id": 1, "side": "away", "pos": "XYZ", "n": 1}]) == {}


def test_rapport_dit_ses_limites_et_ses_chiffres():
    lu, compos = essai_consigne(2, 6)
    lu["postes"] = [{"match_id": 0, "side": "away", "pos": p, "n": n} for p, n in (("POR", 1), ("DFC", 4), ("MC", 4), ("DEL", 2))]
    lu["champs"] = [{"champ": "zone", "n": 3, "exemple": "media"}, {"champ": "type", "n": 3, "exemple": "goal"}]
    lu["actions"][0]["evts"].append(["99", "type_inconnu", "local", "p1", None, None, None, None, "0", "0"])
    t = e.rapport(e.mesurer(lu, compos, [MILIEU]), "29/12 15:00", {"joues": 24, "sans_page": 0, "illisibles": 0, "introuvables": 1})
    for mot in ("29/12 15:00", "Médiane", "Dribbler", "1-4-4-2", "type_inconnu", "zone (ex. media)", "ne dit pas dans quelle zone", "à joueur égal"):
        assert mot in t, (mot, t[:3000])
    assert "None" not in t and "nan" not in t, t


def test_lecture_en_echec_partielle_ou_vide():
    """Une lecture en échec, vide ou trop longue ne lève rien : l'étude dit pourquoi, en une phrase."""
    def casse(sql):
        raise RuntimeError("canceling statement due to statement timeout")
    for executer in (casse, lambda sql: (["v"], []), lambda sql: sys.exit("erreur SQL")):
        et = e.mesurer(e.lire(executer), [], [])
        assert et["erreur"] and e.phrases(et) == [f"étude : lecture impossible aujourd'hui ({et['erreur']})"], et
        assert e.remplacer(et, "MC", 2, PASSER, MILIEU) == PASSER and e.prochain_test(et, XI, "1-4-4-2", "neutral") is None
        assert e.formation_mesuree(et, "1-4-4-2") == ("1-4-4-2", None)
    debut = time.monotonic()
    et = e.mesurer(e.lire(lambda sql: time.sleep(5), delai=0.2), [], [])
    assert et["erreur"] and time.monotonic() - debut < 2, et
    # une lecture secondaire en échec n'arrête pas l'étude
    lu, compos = essai_consigne(2, 6)

    def partiel(sql):
        nom = next(n for n, q in e.REQUETES.items() if q in sql)
        if nom not in lu:
            raise RuntimeError("délai")
        return ["v"], [(x,) for x in lu[nom]]
    et = e.mesurer(e.lire(partiel), compos, [MILIEU])
    assert "erreur" not in et and "lecture impossible aujourd'hui" in e.rapport(et, "x", {})


def test_donnee_inattendue_ne_leve_rien():
    et = e.mesurer({"matchs": [match(1)], "actions": [{"match_id": 1, "evts": [["x"]]}]}, [compo(1)], [MILIEU])
    assert et["erreur"].startswith("calcul arrêté"), et
    et = e.mesurer(*essai_consigne(2, 6), [MILIEU])
    del et["types"]
    dites, texte = e.conclure(et, "x", {}, [])
    assert dites == ["étude : lecture impossible aujourd'hui (calcul arrêté par une donnée inattendue)"] and "règle fixe" in texte, dites


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    tests = [(n, f) for n, f in list(globals().items()) if n.startswith("test_") and callable(f)]
    ko = 0
    for n, f in tests:
        try:
            f()
            print("OK   ", n)
        except Exception as x:  # noqa: BLE001
            ko += 1
            print("ECHEC", n, ":", type(x).__name__, str(x)[:900])
    print(f"{len(tests) - ko}/{len(tests)}")
    sys.exit(1 if ko else 0)

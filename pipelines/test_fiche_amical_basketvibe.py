"""Tests du générateur de fiche d'amical (étape 1b, 02/12/2026) : python -I pipelines/test_fiche_amical_basketvibe.py

Sans base : données figées dans pipelines/jeu_essai/fiche_amical/<cas>.json (lire_donnees --figer) ; fiches attendues <cas>.md.
Cas : Cordoba (29/11 21:00 porte fermée ; 30/11 13:32), Benyo (30/11 11:55), Hannover (01/12 10:49 porte fermée ; 22:02).
"""
import copy
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conseils_basketvibe as cs  # noqa: E402
import fiche_amical_basketvibe as fa  # noqa: E402
import que_faire_blocs as qfb  # noqa: E402
import valider_fiche_basketvibe as vf  # noqa: E402

ESSAI = Path(__file__).resolve().parent / "jeu_essai" / "fiche_amical"
CFG = fa.charger_config()
REGLES = vf.charger_regles()

# 15/12 (règle N_MAX_A_JOUER) : les cas figés (E1, E5) testent le rendu du générateur ; ils lisent une copie du YAML d'expériences
# sans `n_requis` (mécanique d'avant : manque de `ordre`). Le vrai YAML est lu par cas_regle_n_max.
import aujourdhui_sources as _src  # noqa: E402
import tempfile  # noqa: E402

import yaml  # noqa: E402

YAML_REEL = _src.FICHIER_EXPERIENCES  # 28/12 : lu tel quel par cas_test_tireurs
_conf = yaml.safe_load(YAML_REEL.read_text(encoding="utf-8"))
_ferme = Path(tempfile.mkdtemp()) / "experiences-file-fermee.yaml"  # aucun test : nos réglages de ligue seuls (cas_reglages_reels)
_ferme.write_text(yaml.safe_dump({**{k: v for k, v in _conf.items() if k != "test_defense"}, "tests_en_pause": {"depuis": "2026-12-28"}}, allow_unicode=True), encoding="utf-8")
SANS_DEFENSE = Path(tempfile.mkdtemp()) / "experiences-sans-test-de-defense.yaml"  # 28/12 : le test d'attaque seul
SANS_DEFENSE.write_text(yaml.safe_dump({k: v for k, v in _conf.items() if k != "test_defense"}, allow_unicode=True), encoding="utf-8")
_conf["experiences"] = [{k: v for k, v in e.items() if k != "servi_par_la_base"} for e in _conf["experiences"]]
# VRAI_YAML = le vrai fichier d'expériences sans la marque `servi_par_la_base` : la fiche d'un test E3 niveau A reste testée
VRAI_YAML = Path(tempfile.mkdtemp()) / "experiences-e3-proposee.yaml"
VRAI_YAML.write_text(yaml.safe_dump(_conf, allow_unicode=True), encoding="utf-8")
_conf["experiences"] = [{k: v for k, v in e.items() if k != "n_requis"} for e in _conf["experiences"]]
SANS_N_REQUIS = Path(tempfile.mkdtemp()) / "experiences-sans-n-requis.yaml"
SANS_N_REQUIS.write_text(yaml.safe_dump(_conf, allow_unicode=True), encoding="utf-8")
_src.FICHIER_EXPERIENCES = SANS_N_REQUIS


def charger(cas):
    return json.loads((ESSAI / f"{cas}.json").read_text(encoding="utf-8"))


def ecrans(texte):
    f = vf.va.lire_fiche(texte, vf.ECRANS)  # 03/12 : lecture des tableaux dans validateur.py
    return f["ecran1"], f["ecran2"], f["ecran3"]


def donnees_validateur(d, texte):
    """Données du validateur construites à partir de la fixture (sans base) : effectif, taille, aperçu, test du code."""
    t = fa.test_du_match(d)
    joueurs = [{"nom": j["nom"], "poste": j["poste"], "fatigue": None, "jour_releve": None, "blesse_jusqu_au": j.get("blesse_jusqu_au")}
               for j in fa.ordre_ecran(d["joueurs"])]
    donnees = {"genre": "amical", "date_match": d["match"]["day"][:10], "joueurs": joueurs, "height_eff": d["height_eff"],
               "adversaires": [{"nom": a["nom"], "poste": a["poste"], "part_tirs": None} for a in d["apercu"]],
               "test_attendu": {"id": t[0]["id"], "niveau": t[1], "deja_saisi": False} if t else None, "autres_fiches": []}
    return vf.completer_test(donnees, REGLES)


def avec_fait(d, exp, niveau, adversaire, jour, jour_registre):
    """Copie des données avec un fait de registre de plus (« [clé=<adversaire> jj/mm] [expérience=<exp>:<niveau>] »)."""
    d = copy.deepcopy(d)
    d["faits"].append({"id": exp, "niveau": niveau, "jour": jour_registre, "fichier": f"fait-{jour_registre}.md",
                       "cle": {"nom": adversaire, "date": jour, "jour": jour_registre, "fichier": f"fait-{jour_registre}.md"}})
    return d


def cas_fixtures():
    # 17/12 (utilisateur) : porte_page_amical_precedent = avertissement : fiche générée + ligne d'annexe, plus d'Étape 0
    for cas, code_attendu, e0 in [("cordoba-29-11-2100", 0, "page de l'amical LA TreePlanter (29/11) pas en base : le compteur E3 ne le compte pas encore"),
                                  ("hannover-01-12-1049", 0, "page de l'amical Cordoba Knicks (01/12) pas en base : le compteur E3 ne le compte pas encore"),
                                  ("cordoba-30-11-1332", 0, None), ("benyo-30-11-1155", 0, None), ("hannover-01-12-2202", 0, None)]:
        d = charger(cas)
        code, texte = fa.generer(d, CFG)
        yield f"{cas} : code {code_attendu}", code == code_attendu
        if e0:
            yield f"{cas} : fiche générée avec l'avertissement « {e0} »", f"⚠ {e0}" in texte and "Étape 0" not in texte
            yield f"{cas} : forme de la fiche avec avertissement", qfb.controle_forme_fiche(texte) == []
            bloque = fa.generer(d, {**CFG, "fiche": {**CFG["fiche"], "porte_page_amical_precedent": "blocage"}})
            yield f"{cas} : mode blocage = ancienne porte", bloque == (fa.PORTE, "Étape 0 : exporte la page de l'amical " + e0.split("amical ")[1].split(" pas en base")[0])
            continue
        yield f"{cas} : fiche identique à la fiche figée", texte == (ESSAI / f"{cas}.md").read_text(encoding="utf-8")
        yield f"{cas} : forme (que_faire_blocs.controle_forme_fiche)", qfb.controle_forme_fiche(texte) == []
        ecarts = vf.verifier(texte, donnees_validateur(d, texte), REGLES)
        yield f"{cas} : validateur sans écart bloquant ({[e['regle'] for e in ecarts if e['bloquante']]})", \
            not [e for e in ecarts if e["bloquante"]]
        yield f"{cas} : même données, même fiche (deux appels, effectif mélangé)", \
            fa.generer(dict(d, joueurs=list(reversed(d["joueurs"]))), CFG) == (code, texte)
        e1, e2, _ = ecrans(texte)
        quarts = {l[""]: [l[s] for s in fa.POSTES] for l in e1}
        yield f"{cas} : 5 joueurs différents par quart (Q1-Q4, Prol.)", all(len(set(v)) == 5 for v in quarts.values()) and len(quarts) == 5
        mins = {l["Joueur"]: int(l["Min"]) for l in e2}
        yield f"{cas} : au plus 36 min, total 240", max(mins.values()) <= 36 and sum(mins.values()) == 240
        poste = {j["nom"]: j["poste"] for j in d["joueurs"]}
        voisins = CFG["fiche"]["postes_voisins"]
        ok = all(n == "" or poste[n] == s or (s in voisins[poste[n]] and d["height_eff"][n][s] >= 95)
                 for v in quarts.values() for s, n in zip(fa.POSTES, v))
        yield f"{cas} : chaque emplacement au poste de l'effectif ou voisin (height_eff ≥ 95)", ok
        jeunes = [j["nom"] for j in d["joueurs"] if j["age"] <= 21]
        yield f"{cas} : jeunes d'abord (15 emplacements sur 20 pour les 5 jeunes)", sum(mins[n] for n in jeunes) == 180
        yield f"{cas} : réglages neutres (Off. focus, Rôle, Tir, Agress. 3 ; focus 3, Perimeter)", \
            all((l["Off. focus"], l["Rôle"], l["Tir"], l["Agress."]) == ("3", "3", "3", "3") for l in e2) \
            and "focus 3 et zone Perimeter (1) pour tous" in texte
        yield f"{cas} : test du code en ligne 3 (E1 niveau A)", vf.test_declare(texte) == ("E1", "A")
        yield f"{cas} : en-tête machine", re.search(r"^<!-- généré le \d{4}-\d\d-\d\d \d\d:\d\d Paris ; effectif capturé \d\d/\d\d \d\d:\d\d"
                                                    r"[^;]* ; aperçu adverse (\d\d/\d\d \d\d:\d\d|absent) -->$", texte, re.M) is not None


def cas_composition():
    b = charger("benyo-30-11-1155")
    _, texte = fa.generer(b, CFG)
    _, e2, _ = ecrans(texte)
    mins = {l["Joueur"]: int(l["Min"]) for l in e2}
    yield "Benyo : ligue J14 le 02/12 20:00 (< 24 h) : titulaires ménagés Richard, Bonnet, Gimenez à 0 min", \
        (mins["Richard"], mins["Bonnet"], mins["Gimenez"]) == (0, 0, 0)
    yield "Benyo : ménagés pris en dernier seulement pour remplir (Lefebvre PF, Fournier C : 12 min chacun)", \
        (mins["Lefebvre"], mins["Fournier"]) == (12, 12) and "Titulaires de ligue ménagés (pris en dernier)" in texte
    yield "Benyo : aucun ménagé en prolongation", next(l for l in texte.splitlines() if l.startswith("| Prol.")) \
        == "| Prol. | Baron | Leclerc | Bourdon | Legrand | Bernard |"
    c = charger("cordoba-30-11-1332")
    yield "Cordoba : ligue le 02/12 20:00 à plus de 24 h de l'amical : aucun titulaire ménagé", \
        "Aucun titulaire ménagé : pas de ligue dans les 24 h" in fa.generer(c, CFG)[1]
    # blessé : exclu de l'écran 1, 0 min, ligne gardée à l'écran 2
    bl = copy.deepcopy(c)
    next(j for j in bl["joueurs"] if j["nom"] == "Baron")["blesse_jusqu_au"] = "2026-12-10"
    code, t = fa.generer(bl, CFG)
    e1, e2, _ = ecrans(t)
    yield "blessé (Baron jusqu'au 10/12) : absent de l'écran 1, 0 min, ligne à l'écran 2", code == 0 \
        and all("Baron" not in l.values() for l in e1) and next(l for l in e2 if l["Joueur"] == "Baron")["Min"] == "0"
    yield "blessé : cité dans l'annexe", "Blessés exclus : Baron" in t
    # trop peu de joueurs : génération impossible
    peu = dict(c, joueurs=c["joueurs"][:5])
    code, t = fa.generer(peu, CFG)
    yield "5 joueurs disponibles : génération impossible (emplacements non couverts)", code == fa.IMPOSSIBLE and "emplacement" in t


def cas_releves():
    b = fa.generer(charger("benyo-30-11-1155"), CFG)[1]
    yield "Benyo : effectif capturé après la génération (30/11 21:47 > 11:55) : forme et fatigue inconnues", \
        "effectif capturé 30/11 21:47 (après la génération : forme et fatigue inconnues)" in b and "Baron : forme inconnue, fatigue inconnue" in b
    h = fa.generer(charger("hannover-01-12-2202"), CFG)[1]
    yield "Hannover 22:02 : relevé de 20:39 cité avec son heure", "Baron : forme 5, fatigue 3,0 (relevé 01/12 20:39)" in h
    sans = copy.deepcopy(charger("hannover-01-12-2202"))
    sans["joueurs"][0]["releve"] = None
    yield "relevé absent : forme et fatigue inconnues", f"{sans['joueurs'][0]['nom']} : forme inconnue, fatigue inconnue" in fa.generer(sans, CFG)[1]


def cas_adversaires():
    h = fa.generer(charger("hannover-01-12-2202"), CFG)[1]
    _, _, e3 = ecrans(h)
    noms = [a["nom"] for a in charger("hannover-01-12-2202")["apercu"]]
    yield "Hannover 22:02 : 14 noms de l'aperçu du 01/12 19:08, dans l'ordre de l'écran", [l["Adversaire"] for l in e3] == noms and len(noms) == 14
    c = fa.generer(charger("cordoba-30-11-1332"), CFG)[1]
    yield "Cordoba : aucun aperçu, ligne « Tous les joueurs de Cordoba Knicks »", \
        "| Tous les joueurs de Cordoba Knicks | tous | 3 | Perimeter (1) |" in c and "aperçu adverse absent" in c


def cas_tests():
    h = charger("hannover-01-12-2202")
    base = fa.generer(h, CFG)[1]
    # 15/12 : le niveau vient du compteur corrigé (réglage joué en base, version de l'amical du 03/12 : groupe « v5 ou v6 non
    # prouvé », du 29/11 au 04/12), plus du registre. Les données figées du 01/12 n'ont ni agress_uniforme ni zone : rien n'y compte.
    def en_base(d, lignes):
        d = copy.deepcopy(d)
        d["joues"] = [{"fixture_id": f"x{i}", "match_day": j, "opponent": f"Club {i}", "agress_uniforme": True, "agress_cran": c,
                       "zone": z, "primary_quarts": 0, "tir_cran4_joueurs": 0} for i, (j, c, z) in enumerate(lignes)]
        return d
    e1_finie = [("2026-11-29", 2, "Middle"), ("2026-11-30", 2, "Middle"), ("2026-12-01", 4, "Middle"), ("2026-12-02", 4, "Middle")]
    h4 = en_base(avec_fait(h, "E1", "A", "Cordoba Knicks", "2026-12-01", "2026-11-30"), e1_finie)
    t = fa.test_du_match(h4)
    yield "E1 complète en base (A 2, B 2), Perimeter jamais joué : test E5 niveau A, pas C", t is not None and (t[0]["id"], t[1]) == ("E5", "A")
    code, t5 = fa.generer(h4, CFG)
    yield "Hannover E5 A : réglage neutre, écrans 1 à 3 identiques à la fiche E1 A", code == 0 and ecrans(t5) == ecrans(base)
    yield "Hannover E5 A : ligne 3 « test E5 niveau A », aucune zone Rim", vf.test_declare(t5) == ("E5", "A") and "Rim" not in t5
    yield "Hannover sans ce fait : E1 niveau A, aucune zone Rim", vf.test_declare(base) == ("E1", "A") and "Rim" not in base
    # E1 B : A joué 2 fois en base (29 et 30/11), B jamais
    hb = en_base(h, [("2026-11-29", 2, "Perimeter"), ("2026-11-30", 2, "Perimeter")])
    tb = fa.test_du_match(hb)
    code, txt = fa.generer(hb, CFG)
    _, e2, _ = ecrans(txt)
    yield "E1 B (A 2 sur 2 en base, B 0) : Agress. 5 pour tous, le reste neutre", tb is not None \
        and (tb[0]["id"], tb[1]) == ("E1", "B") and all(l["Agress."] == "5" and l["Tir"] == "3" for l in e2) and "Perimeter (1)" in txt
    # E5 B (Middle) après un E5 A (Perimeter) joué en base
    h5 = en_base(h, [("2026-11-29", 2, "Perimeter")] + [(j, c, "mixte") for j, c, _ in e1_finie[1:]])  # zone mixte : ne sert pas E5
    code, txt = fa.generer(h5, CFG)
    yield "E5 B après E5 A joué : zone Middle (3) pour tous, focus 3", code == 0 and vf.test_declare(txt) == ("E5", "B") \
        and "focus 3 et zone Middle (3) pour tous" in txt
    # réglage par joueur inconnu du générateur : jamais deviné
    ex = {"id": "EX", "joue": {"A": {"rebond_min": 2}}, "niveaux": {"A": "x"}}
    try:
        fa.reglages((ex, "A"), CFG["fiche"])
        ok = False
    except fa.Impossible:
        ok = True
    yield "réglage de test inconnu : génération impossible, rien n'est deviné", ok


def cas_regle_n_max():
    """15/12 (point 1) : avec le vrai YAML, la fiche et le validateur reçoivent la décision de experiences_deduites.choix (via
    aujourdhui.test_en_cours) : jamais E1 ni E5 ; E3 niveau A (Primary par quart) n'est pas généré par le code (choix de joueurs)."""
    h = charger("hannover-01-12-2202")
    t = fa.test_du_match(h, VRAI_YAML)
    yield "vrai YAML, Hannover (03/12) : test E3 niveau A, ni E1 ni E5", t is not None and (t[0]["id"], t[1]) == ("E3", "A")
    code, txt = fa.generer(h, CFG, VRAI_YAML)
    yield "vrai YAML, données figées sans pts de ligue : E3 A IMPOSSIBLE (aucun Primary choisi à l'aveugle)", \
        code == fa.IMPOSSIBLE and "pts de ligue absents" in txt
    yield from cas_e3()
    yield from cas_reglages_reels()
    yield from cas_test_tireurs()
    yield from cas_test_defense()


# 16/12 : pts et minutes de la saison de ligue (fictifs). Gimenez a le meilleur pts/36 mais 0 min (titulaire ménagé) ; Bernard
# 40 pts en 60 min = 24,0 ; Lefebvre 80 en 156 = 18,5 ; Boyer 30 en 60 = 18,0 ; Fournier 50 en 144 = 12,5 ; Legrand et Bourdon
# sous 60 min = inconnu.
PTS = {"Gimenez": (100, 156), "Bernard": (40, 60), "Lefebvre": (80, 156), "Boyer": (30, 60), "Fournier": (50, 144),
       "Legrand": (30, 48), "Bourdon": (20, 48), "Richard": (60, 144), "Bonnet": (40, 144)}


def avec_pts(d, pts=PTS):
    d = copy.deepcopy(d)
    d["pts_ligue"] = [{"nom": n, "pts": p, "min": m} for n, (p, m) in pts.items()]
    return d


def cas_e3():
    """16/12 (point 1) : E3 niveau A généré. Candidats = joueurs qui jouent ; premier = meilleur pts/36 (≥ 60 min de ligue),
    égalité ou inconnu : plus de minutes ; second seulement pour un quart sans Primary ; jamais trois ; tout le reste neutre."""
    h = avec_pts(charger("hannover-01-12-2202"))
    code, txt = fa.generer(h, CFG, VRAI_YAML)
    yield "E3 A avec pts de ligue : fiche générée, ligne 3 « test E3 niveau A »", code == 0 and vf.test_declare(txt) == ("E3", "A")
    yield "E3 A : « Primary (Off. focus 5) : Bernard (Q1-Q3), Lefebvre (Q4) ; les autres à 3 » dans « vérifie »", \
        "- [ ] Primary (Off. focus 5) : Bernard (Q1-Q3), Lefebvre (Q4) ; les autres à 3" in txt
    e1, e2, e3 = ecrans(txt)
    off = {l["Joueur"]: l["Off. focus"] for l in e2}
    yield "E3 A : Off. focus 5 pour Bernard et Lefebvre seulement, 3 pour les 9 autres", \
        {n for n, v in off.items() if v == "5"} == {"Bernard", "Lefebvre"} and all(v in ("3", "5") for v in off.values())
    yield "E3 A : Rôle 3, Tir 3, Agress. 3 pour tous ; focus 3 et Perimeter pour tous les adversaires", \
        all((l["Rôle"], l["Tir"], l["Agress."]) == ("3", "3", "3") for l in e2) \
        and all((l["Focus défensif (1-5)"], l["Zone"]) == ("3", "Perimeter (1)") for l in e3)
    yield "E3 A : Gimenez (meilleur pts/36, titulaire ménagé à 0 min) jamais Primary", off["Gimenez"] == "3" \
        and next(l for l in e2 if l["Joueur"] == "Gimenez")["Min"] == "0"
    neutre = fa.generer(h, CFG)[1]  # même données, test E1 A (YAML sans n requis)
    yield "E3 A : composition (écran 1) identique à celle du test neutre (ménagés inchangés)", ecrans(txt)[0] == ecrans(neutre)[0]
    yield "E3 A : forme de fiche conforme (que_faire_blocs.controle_forme_fiche)", qfb.controle_forme_fiche(txt) == []
    yield "E3 A : annexe « Premier Primary : Bernard » et « Second Primary : Lefebvre »", \
        "Premier Primary : Bernard" in txt and "Second Primary : Lefebvre" in txt and "Rôle reste à 3" in txt
    melange = dict(h, joueurs=list(reversed(h["joueurs"])), pts_ligue=list(reversed(h["pts_ligue"])))
    yield "E3 A : classement stable (effectif et pts mélangés : même fiche)", fa.generer(melange, CFG, VRAI_YAML) == (code, txt)
    # Q4 : Boyer, Leclerc, Bourdon, Lefebvre, Fournier couvrent chacun 1 quart manquant : départage par le classement
    eg = avec_pts(charger("hannover-01-12-2202"), {**PTS, "Boyer": (80, 156), "Lefebvre": (80, 156)})
    yield "égalité de pts/36 et de minutes (Boyer, Lefebvre) : le nom départage (Boyer)", \
        "Primary (Off. focus 5) : Bernard (Q1-Q3), Boyer (Q1, Q2, Q4)" in fa.generer(eg, CFG, VRAI_YAML)[1]
    eg2 = avec_pts(charger("hannover-01-12-2202"), {**PTS, "Boyer": (60, 108), "Lefebvre": (100, 180)})
    yield "égalité de pts/36 (20,0) : le plus de minutes de ligue (Lefebvre 180 contre Boyer 108)", \
        "Primary (Off. focus 5) : Bernard (Q1-Q3), Lefebvre (Q4)" in fa.generer(eg2, CFG, VRAI_YAML)[1]
    inc = avec_pts(charger("hannover-01-12-2202"), {n: (10, m) for n, m in [("Fournier", 50), ("Legrand", 40), ("Bernard", 30)]})
    yield "pts/36 inconnu pour tous (moins de 60 min) : le plus de minutes (Fournier 50) premier", \
        "Primary (Off. focus 5) : Fournier (Q4)" in fa.generer(inc, CFG, VRAI_YAML)[1]
    # deux Primary ne couvrent pas Q1-Q4 : IMPOSSIBLE, jamais trois
    c5 = lambda *n: dict(zip(fa.POSTES, n))  # noqa: E731
    cinq = {"Q1": c5("A", "B", "C", "D", "E"), "Q2": c5("F", "G", "H", "I", "J"), "Q3": c5("F", "B", "C", "D", "E"),
            "Q4": c5("K", "G", "H", "I", "J")}
    d = {"pts_ligue": [{"nom": "A", "pts": 100, "min": 100}]}
    try:
        fa.primaires(d, cinq, CFG)
        ok = False
    except fa.Impossible as x:
        ok = "ne couvrent pas" in str(x) and "jamais trois" in str(x)
    yield "A (Q1 seul) puis le meilleur second (2 quarts) laissent un quart : IMPOSSIBLE avec la raison", ok
    p = fa.primaires(d, {**cinq, "Q2": c5("A", "G", "H", "I", "J"), "Q4": c5("A", "G", "H", "I", "J")}, CFG)
    yield "A sur Q1, Q2, Q4 : second Primary = le meilleur couvreur de Q3 au classement (B, nom)", \
        [n for n, _ in p["primary"]] == ["A", "B"]


# 28/12 : tirs (réussis, tentés) sur 60 jours, valeurs de docs/etudes/mesures-tactique-2026-12-28.md (points par tir à 2 et à 3)
ADRESSE = {"Boyer": (1.15, 427, 0.93, 183), "Bernard": (1.00, 696, 0.68, 120), "Legrand": (1.20, 752, 0.74, 149), "Fournier": (0.98, 354, 1.16, 101),
           "Leclerc": (1.03, 429, 0.85, 336), "Baron": (1.01, 248, 0.97, 124), "Bourdon": (0.99, 148, 1.18, 112), "Lefebvre": (1.20, 700, 1.02, 200)}


def avec_tirs(d):
    """Données d'amical avec l'adresse au tir et la Passe de nos joueurs, et les tirs d'un adversaire connu."""
    d = avec_pts(d)
    for j in d["joueurs"]:
        a = ADRESSE.get(j["nom"])
        j["adresse"] = {"r2": a[0] * a[1] / 2, "t2": a[1], "r3": a[2] * a[3] / 3, "t3": a[3]} if a else {}
        j["passe"] = {"Richard": 69, "Baron": 61, "Boyer": 53}.get(j["nom"], 40)
    d["zones"] = {d["apercu"][0]["nom"]: (100.0, 50.0)} if d["apercu"] else {}
    return d


def cas_reglages_reels():
    """28/12 (utilisateur : « les réglages pour mon équipe, tout à 3 alors qu'on est à la saison 3, c'est inadmissible ») : sans test en
    cours, un amical prend les réglages de ligue par joueur ; Agress. et focus défensif neutres ; zone par adversaire."""
    h = avec_tirs(charger("hannover-01-12-2202"))
    code, txt = fa.generer(h, CFG, _ferme)
    e1, e2, e3 = ecrans(txt)
    l = {x["Joueur"]: x for x in e2}
    joue = [n for n, x in l.items() if int(x["Min"])]
    yield "file fermée : fiche générée, aucun test déclaré à la ligne 3", code == 0 and vf.test_declare(txt) is None and "réglages de ligue par joueur" in txt.splitlines()[2]
    yield "réglages réels : jamais tout à 3 (Off. focus, Rôle et Tir varient)", all(len({l[n][c] for n in joue}) > 1 for c in ("Off. focus", "Rôle", "Tir"))
    yield "Tir : 1 pour Boyer, Bernard, Legrand, Leclerc ; 2 pour Baron ; 3 pour Bourdon", \
        [l[n]["Tir"] for n in ("Boyer", "Bernard", "Legrand", "Leclerc", "Baron", "Bourdon")] == ["1", "1", "1", "1", "2", "3"]
    yield "Rôle : les deux meilleurs points par tir 5 et 4, le meneur meilleur passeur (Baron) 1", (l["Lefebvre"]["Rôle"], l["Legrand"]["Rôle"], l["Baron"]["Rôle"]) == ("5", "4", "1")
    yield "Off. focus : 5 au meilleur pts/36 connu du quart (Bernard Q1-Q3)", l["Bernard"]["Off. focus"] == "5"
    yield "Agress. 3 pour tous, focus défensif 3 pour tous", {x["Agress."] for x in e2} == {"3"} and {x["Focus défensif (1-5)"] for x in e3} == {"3"}
    yield "zone : Perimeter pour l'adversaire à 50 % de tirs à 3, Middle pour les inconnus", e3[0]["Zone"] == "Perimeter (1)" and {x["Zone"] for x in e3[1:]} == {"Middle (3)"}
    yield "composition identique à celle du test (seuls les réglages changent)", e1 == ecrans(fa.generer(h, CFG, VRAI_YAML)[1])[0]
    yield "forme de fiche conforme", qfb.controle_forme_fiche(txt) == []
    d = donnees_validateur(h, txt)
    d["test_attendu"] = None
    ko = [e["regle"] for e in vf.verifier(txt, vf.completer_test(d, REGLES), REGLES) if e["bloquante"]]
    yield f"validateur : aucun écart bloquant ({ko})", ko == []
    neutre = fa.generer(h, {**CFG, "fiche": {**CFG["fiche"], "sans_test": "neutre"}}, _ferme)[1]
    yield "sans_test: neutre = ancien comportement (tout à 3)", {(x["Off. focus"], x["Rôle"], x["Tir"]) for x in ecrans(neutre)[1]} == {("3", "3", "3")}
    yield "données d'avant le 28/12 (sans adresse) : neutre, jamais une erreur", fa.generer(avec_pts(charger("hannover-01-12-2202")), CFG, _ferme)[0] == 0


def cas_test_tireurs():
    """28/12 (utilisateur : « traiter ces données et en faire quelque chose ») : vrai YAML, nos réglages de ligue + E2 niveau A : Tir 5 pour les
    deux joueurs dont on ne sait pas encore s'ils rapportent plus à 3 ou à 2 points."""
    h = avec_tirs(charger("hannover-01-12-2202"))
    code, txt = fa.generer(h, CFG, SANS_DEFENSE)
    sans = fa.generer(h, CFG, _ferme)[1]
    e1, e2, e3 = ecrans(txt)
    l, s = {x["Joueur"]: x for x in e2}, {x["Joueur"]: x for x in ecrans(sans)[1]}
    t5 = sorted(n for n, x in l.items() if x["Tir"] == "5")
    yield "E2 A : fiche générée, test déclaré à la ligne 3 avec les deux noms", code == 0 and vf.test_declare(txt) == ("E2", "A") \
        and "(Baron et Bourdon), le reste = nos réglages de ligue" in txt.splitlines()[2]
    yield "E2 A : Tir 5 pour Baron et Bourdon seulement (écart de points par tir non tranché)", t5 == ["Baron", "Bourdon"]
    cols = ("Off. focus", "Rôle", "Tir", "Agress.")
    yield "E2 A : tout le reste = nos réglages de ligue (même composition, mêmes réglages, même écran 3)", e1 == ecrans(sans)[0] and e3 == ecrans(sans)[2] \
        and all(l[n][c] == s[n][c] for n in l for c in cols if not (n in t5 and c == "Tir")) and len({l[n]["Rôle"] for n in l}) > 1
    yield "E2 A : « vérifie » nomme les deux tireurs, page à exporter pour lire le test", "- [ ] Test : Tir 5 pour Baron et Bourdon" in txt and "pour lire le test." in txt
    yield "E2 A : l'annexe donne l'écart, son intervalle et ce que le résultat change", "- Baron : points par tir à 3 moins points par tir à 2 = −0,04, entre −0,32 et +0,24" in txt \
        and "Ce que ça change : son Tir de ligue est recalculé" in txt
    yield "E2 A : forme de fiche conforme", qfb.controle_forme_fiche(txt) == []
    d = donnees_validateur(h, txt)
    regles = lambda x: sorted({e["regle"] for e in vf.verifier(x, vf.completer_test(dict(d, test_attendu={"id": "E2", "niveau": "A"}), REGLES), REGLES) if e["bloquante"]})  # noqa: E731
    yield "E2 A : validateur sans écart bloquant", regles(txt) == []
    yield "E2 A : un seul tireur à Tir 5 = refusé", regles(_case(txt, "Baron", "Tir", 2)) == ["tir_test"]
    br = fa.conseils_fiche(h, CFG, fa.test_du_match(h, YAML_REEL), fa.reglages(fa.test_du_match(h, YAML_REEL), CFG["fiche"]))
    yield "E2 A : le conseil nomme les deux tireurs", len(br) == 1 and "(Baron et Bourdon)" in br[0]["reglage"]
    import experiences_deduites as xd
    r = reglage_073(tactique_jouee(txt), "e2a", h["match"]["day"][:10], h["match"]["opponent"])
    comptes = xd.compter([r], yaml.safe_load(YAML_REEL.read_text(encoding="utf-8")))[0]["comptes"]
    yield "E2 A joué : compté E2 A et, par nos réglages de ligue, E3 A", ("E2", "A") in comptes and ("E3", "A") in comptes
    yield "E2 A sans tirs dans les données : impossible, jamais au hasard", fa.generer(avec_pts(charger("hannover-01-12-2202")), CFG, YAML_REEL)[0] == fa.IMPOSSIBLE


def cas_test_defense():
    """28/12 (utilisateur : « pourquoi la défense tout à 3 ? tu ne peux pas faire 2 tests en même temps ? ») : vrai YAML = test d'attaque E2 A + test de
    défense E6 dans le même amical : à chaque poste, un adversaire sur deux en Perimeter, l'autre en Rim."""
    h = avec_tirs(charger("hannover-01-12-2202"))
    code, txt = fa.generer(h, CFG, YAML_REEL)
    seul = fa.generer(h, CFG, SANS_DEFENSE)[1]
    (a1, a2, a3), (s1, s2, s3) = ecrans(txt), ecrans(seul)
    zones = {x["Adversaire"]: x["Zone"] for x in a3}
    postes = {}
    for x in a3:
        postes.setdefault(x["Poste"], []).append(x["Zone"])
    yield "E6 : la zone n'est plus la même pour tous (Perimeter et Rim, jamais Middle)", code == 0 and set(zones.values()) == {"Perimeter (1)", "Rim (5)"}
    yield "E6 : à chaque poste de deux adversaires ou plus, les deux zones", any(len(z) > 1 for z in postes.values()) and all(len(set(z)) == 2 for z in postes.values() if len(z) > 1)
    yield "E6 : composition et consignes de nos joueurs inchangées, focus défensif 3", (a1, a2) == (s1, s2) and {x["Focus défensif (1-5)"] for x in a3} == {"3"}
    yield "E6 : les deux tests sont dits à la ligne 3, le test d'attaque reste celui déclaré", vf.test_declare(txt) == ("E2", "A") and "en plus, test E6 en défense" in txt.splitlines()[2]
    controle = next(l for l in txt.splitlines() if l.startswith("- [ ] Adversaires"))
    yield "E6 : « vérifie » donne les noms par zone", "Perimeter (1) : " in controle and "Rim (5) : " in controle and all(n in controle for n in zones)
    yield "E6 : l'annexe dit ce qu'on cherche et ce que ça change", "### Test E6 en défense, en même temps" in txt and "Ce que ça change" in txt.split("### Test E6")[1]
    yield "E6 : forme de fiche conforme", qfb.controle_forme_fiche(txt) == []
    d = dict(donnees_validateur(h, txt), test_attendu={"id": "E2", "niveau": "A"})
    ko = [e["regle"] for e in vf.verifier(txt, vf.completer_test(d, REGLES), REGLES) if e["bloquante"]]
    yield f"E6 : validateur sans écart bloquant ({ko})", ko == []
    import experiences_deduites as xd
    r = reglage_073(tactique_jouee(txt), "e6", h["match"]["day"][:10], h["match"]["opponent"])
    comptes = xd.compter([r], yaml.safe_load(YAML_REEL.read_text(encoding="utf-8")))[0]["comptes"]
    yield "E6 : le test d'attaque E2 A reste compté quand les zones alternent", ("E2", "A") in comptes
    code, txt = fa.generer(dict(h, apercu=[]), CFG, YAML_REEL)  # 30/12 : aucun export demandé avant l'amical, le test se saisit par place
    lignes = [l for l in txt.splitlines() if l.startswith(tuple(f"| {n} |" for n in ("1er PG", "2e PG", "3e PG", "1er C")))]
    yield "E6 : sans les noms adverses, une ligne par place et les deux zones à chaque poste", code == 0 and len(lignes) == 4 \
        and len({l.split("|")[4].strip() for l in lignes[:3]}) == 2 and "Tous les joueurs" not in txt.split("## Annexe")[0]
    yield "E6 : la fiche ne demande aucun export avant de saisir", "aucun export à faire" in txt and "avant de saisir" not in txt
    d = dict(donnees_validateur(dict(h, apercu=[]), txt), test_attendu={"id": "E2", "niveau": "A"}, adversaires=[{"nom": "Un Nom", "poste": "PG", "part_tirs": None}])
    ko = [e["regle"] for e in vf.verifier(txt, vf.completer_test(d, REGLES), REGLES) if e["bloquante"]]
    yield f"E6 : fiche par place conforme même si les noms arrivent après ({ko})", ko == [] and qfb.controle_forme_fiche(txt) == []


def _case(texte, nom, colonne, valeur):
    """Fiche avec la case `colonne` de la ligne `nom` de l'écran 2 remplacée par `valeur`."""
    lignes = texte.splitlines()
    tete = next(l for l in lignes if l.startswith("| Joueur | Poste"))
    cols = [c.strip() for c in tete.strip("|").split("|")]
    i = cols.index(colonne)
    res = []
    for l in lignes:
        c = l.strip("|").split("|")
        if l.startswith(f"| {nom} |") and len(c) == len(cols):
            c[i] = f" {valeur} "
            l = "|" + "|".join(c) + "|"
        res.append(l)
    return "\n".join(res) + "\n"


def cas_e3_validateur():
    """16/12 (point 2) : le validateur accepte la fiche E3 A du générateur ; il refuse un quart sans Primary, un Primary à 0 min,
    trois Primary et tout autre réglage non neutre (Rôle, Tir, Agress., zone, focus)."""
    h = avec_pts(charger("hannover-01-12-2202"))
    _, txt = fa.generer(h, CFG, VRAI_YAML)

    def regles(texte):
        d = donnees_validateur(h, texte)
        d["test_attendu"] = {"id": "E3", "niveau": "A", "deja_saisi": False}
        e = vf.verifier(texte, vf.completer_test(d, REGLES), REGLES)
        return sorted({x["regle"] for x in e if x["bloquante"]})
    yield "validateur : fiche E3 A du générateur acceptée (aucun écart bloquant)", regles(txt) == []
    yield "validateur : Lefebvre remis à 3 → Q4 sans Primary refusé (primary_quart)", \
        regles(_case(txt, "Lefebvre", "Off. focus", 3)) == ["primary_quart"]
    yield "validateur : Gimenez (0 min) à Off. focus 5 → refusé (primary_zero_minute, primary_nombre)", \
        regles(_case(txt, "Gimenez", "Off. focus", 5)) == ["primary_nombre", "primary_zero_minute"]
    yield "validateur : Rôle 5 pour Bernard (Primary) → refusé (reglage_non_neutre)", \
        regles(_case(txt, "Bernard", "Rôle", 5)) == ["reglage_non_neutre"]
    yield "validateur : Tir 4 pour Leclerc → refusé", regles(_case(txt, "Leclerc", "Tir", 4)) == ["reglage_non_neutre"]
    yield "validateur : Agress. 5 pour Baron → refusé", regles(_case(txt, "Baron", "Agress.", 5)) == ["reglage_non_neutre"]
    yield "validateur : Off. focus 1 (Low) pour Boyer → refusé", regles(_case(txt, "Boyer", "Off. focus", 1)) == ["reglage_non_neutre"]
    yield "validateur : zone Rim sur un adversaire → refusé (zone_test)", \
        regles(txt.replace("| Chester | PG | 3 | Perimeter (1) |", "| Chester | PG | 3 | Rim (5) |")) == ["zone_test"]
    yield "validateur : focus 4 sur un adversaire → refusé (focus_test)", \
        regles(txt.replace("| Chester | PG | 3 | Perimeter (1) |", "| Chester | PG | 4 | Perimeter (1) |")) == ["focus_test"]


def tactique_jouee(texte):
    """Ligne de silver.bv_match_tactics telle que le jeu l'enregistre si la fiche est saisie à l'identique (crans = écran − 1,
    docs/fiches/basketvibe/match.md:19) ; identifiant de joueur = nom."""
    e1, e2, e3 = ecrans(texte)
    zones = CFG["fiche"]["zones_ecran"]
    return {"lineup_by_quarter": [[l[s] for s in fa.POSTES] for l in e1],
            "player_directives": [{"player_id": l["Joueur"], "offensive_focus_tier": int(l["Off. focus"]) - 1,
                                   "defense_tier": int(l["Agress."]) - 1, "shot_tier": int(l["Tir"]) - 1} for l in e2],
            "defensive_focus": [{"area_step": zones[vf._zone(l["Zone"])]} for l in e3]}


def reglage_073(t, fixture_id, match_day, opponent):
    """Réplique ligne à ligne de sql/gold/073_bv_amical_reglage.sql pour une ligne de tactique (q, j, p, z puis select)."""
    q = [(i, d) for i, ids in enumerate(t["lineup_by_quarter"], 1) for d in t["player_directives"] if i <= 4 and d["player_id"] in ids]
    ag = [d["defense_tier"] for _, d in q]
    primary_quarts = len({i for i, d in q if d["offensive_focus_tier"] == 4})
    tir = len({d["player_id"] for _, d in q if d["shot_tier"] == 4})
    steps = {f["area_step"] for f in t["defensive_focus"]}
    zone = ["Perimeter", "Perimeter", "Middle", "Middle", "Rim"][min(steps) - 1] if len(steps) == 1 else "mixte"
    return {"fixture_id": fixture_id, "match_day": match_day, "opponent": opponent, "agress_uniforme": min(ag) == max(ag),
            "agress_cran": min(ag) if min(ag) == max(ag) else None, "zone": zone, "tir_cran4_joueurs": tir,
            "primary_quarts": primary_quarts}


def cas_e3_compteur():
    """16/12 (point 3) : un amical joué selon la fiche E3 A sort de gold.bv_amical_reglage avec primary_quarts = 4 et
    experiences_deduites.etats le compte E3 niveau A, sans aucune ligne de registre fait-*.md (registre vide)."""
    import experiences_deduites as xd
    h = avec_pts(charger("hannover-01-12-2202"))
    _, txt = fa.generer(h, CFG, VRAI_YAML)
    conf = yaml.safe_load(VRAI_YAML.read_text(encoding="utf-8"))
    jour = h["match"]["day"][:10]
    r = reglage_073(tactique_jouee(txt), "e3a", jour, h["match"]["opponent"])
    yield "fiche E3 A jouée : primary_quarts 4, agressivité uniforme cran 2, zone Perimeter, aucun Tir 5", \
        (r["primary_quarts"], r["agress_uniforme"], r["agress_cran"], r["zone"], r["tir_cran4_joueurs"]) == (4, True, 2, "Perimeter", 0)
    st = xd.etats([r], conf, dt.date.fromisoformat(jour))
    yield f"etats : E3 compté niveau A ({st['E3']['texte']}), registre vide", st["E3"]["etat"]["par_niveau"] == {"A": 1} \
        and xd.compter([r], conf)[0]["comptes"].count(("E3", "A")) == 1
    neutre = fa.generer(h, CFG)[1]  # test E1 A : Off. focus 3 partout
    rn = reglage_073(tactique_jouee(neutre), "n", jour, h["match"]["opponent"])
    yield "fiche neutre jouée : primary_quarts 0 → E3 niveau B (référence)", rn["primary_quarts"] == 0 \
        and xd.etats([rn], conf, dt.date.fromisoformat(jour))["E3"]["etat"]["par_niveau"] == {"B": 1}
    r3 = reglage_073(tactique_jouee(_case(txt, "Lefebvre", "Off. focus", 3)), "q3", jour, h["match"]["opponent"])
    yield "Q4 sans Primary (saisie fautive) : primary_quarts 3 → ni E3 A ni E3 B", r3["primary_quarts"] == 3 \
        and not any(i == "E3" for i, _ in xd.compter([r3], conf)[0]["comptes"])


def joue_selon(texte):
    """Données de jugement (rapport_match_basketvibe.lire_donnees) d'un amical saisi à l'identique de la fiche."""
    t = tactique_jouee(texte)
    e2 = ecrans(texte)[1]
    return {"match": {"zone_jouee": "Perimeter", "primary_par_joueur": cs.primary_par_joueur(t["lineup_by_quarter"], t["player_directives"])},
            "joueurs": [{"name": l["Joueur"], "min": float(l["Min"]), "defense_tier": int(l["Agress."]) - 1, "over_36": 0} for l in e2],
            "adverses": []}


def cas_e3_conseil():
    """16/12 (défaut 1) : le conseil de l'amical E3 A porte un critère « Off. focus 5 des Primary » par Primary de la fiche
    (type e, offensive_focus_tier = 4 sur ses quarts, même source que gold.bv_amical_reglage), en plus de l'agressivité et des 36 min."""
    h = avec_pts(charger("hannover-01-12-2202"))
    _, txt = fa.generer(h, CFG, VRAI_YAML)
    test = fa.test_du_match(h, VRAI_YAML)
    reg = fa.reglages(test, CFG["fiche"])
    br = fa.conseils_fiche(h, CFG, test, reg)
    crit = br[0]["critere"] if br else []
    prim = [k for k in crit if k.get("champ") == "offensive_focus"]
    yield "conseil E3 A : agressivité + 36 min + un critère par Primary (Bernard, Lefebvre)", len(crit) == 4 \
        and [k["mesure"] for k in crit if k.get("champ") != "offensive_focus"] == [cs.crit_agressivite(2)["mesure"], cs.crit_minutes_max()["mesure"]] \
        and sorted(k["joueur"] for k in prim) == ["Bernard", "Lefebvre"]
    yield "critère Primary : type e, quarts de la fiche (Bernard Q1-Q3, Lefebvre Q4), seuil = nombre de quarts", \
        {k["joueur"]: (k["type"], k["quarts"], k["seuil"], k["comparaison"]) for k in prim} \
        == {"Bernard": ("e", [1, 2, 3], 3, "="), "Lefebvre": ("e", [4], 1, "=")}
    c = {"id": "C-x", "critere": crit}
    yield "match joué avec les Primary conformes : conforme", cs.juger(c, joue_selon(txt))[0] == "conforme"
    sans = _case(_case(txt, "Bernard", "Off. focus", 3), "Lefebvre", "Off. focus", 3)
    yield "match joué sans aucun quart Primary : non conforme", cs.juger(c, joue_selon(sans))[0] == "non conforme"
    yield "Lefebvre seul à 3 (Q4 sans Primary) : non conforme", cs.juger(c, joue_selon(_case(txt, "Lefebvre", "Off. focus", 3)))[0] == "non conforme"
    yield "tactique non lue (primary_par_joueur absent) : non testé, jamais conforme", \
        cs.juger(c, {**joue_selon(txt), "match": {"zone_jouee": "Perimeter"}})[0] == "non testé"
    neutre_br = fa.conseils_fiche(h, CFG, fa.test_du_match(h), fa.reglages(fa.test_du_match(h), CFG["fiche"]))
    yield "test sans Primary (E1 A) : aucun critère Off. focus", not any(k.get("champ") == "offensive_focus" for k in neutre_br[0]["critere"])
    sans_pts = charger("hannover-01-12-2202")  # E3 A sans pts de ligue : Primary non choisis → ancien conseil, aucune exception
    t2 = fa.test_du_match(sans_pts, VRAI_YAML)
    b2 = fa.conseils_fiche(sans_pts, CFG, t2, fa.reglages(t2, CFG["fiche"]))
    yield "Primary impossibles à choisir : conseil sans critère Off. focus (ancien comportement), sans exception", \
        len(b2) == 1 and len(b2[0]["critere"]) == 2
    yield "critères Primary acceptés par refus_conseil (types valides)", cs.refus_conseil(br[0]["reglage"], crit) == []


def cas_date_conseil():
    """16/12 (défaut 2) : un conseil de fiche (amical, ligue, coupe) est daté du jour de génération (heure de Paris), pas du
    <jour> passé au générateur (jour du match quand la commande vient de etat_jour.commande_fiche) ; jamais une date future."""
    d = {"jour": "2026-12-17", "maintenant": "2026-12-16T12:37"}
    auj = dt.date(2026, 12, 16)
    yield "généré le 16/12 pour le match du 17/12 : conseil daté 2026-12-16", fa.jour_conseil(d, auj) == "2026-12-16"
    yield "--maintenant dans le futur : jamais au-delà d'aujourd'hui", fa.jour_conseil({**d, "maintenant": "2026-12-18T09:00"}, auj) == "2026-12-16"
    yield "--maintenant dans le passé (rejeu) : jour de --maintenant", fa.jour_conseil({**d, "maintenant": "2026-12-10T09:00"}, auj) == "2026-12-10"
    yield "maintenant illisible : repli sur <jour> (ancien comportement)", fa.jour_conseil({"jour": "2026-12-17", "maintenant": "x"}, auj) == "2026-12-17"
    yield "aucun aujourd'hui : jour de maintenant", fa.jour_conseil(d) == "2026-12-16"
    src = (Path(fa.__file__).read_text(encoding="utf-8"), (Path(fa.__file__).parent / "fiche_ligue_basketvibe.py").read_text(encoding="utf-8"))
    yield "amical et ligue/coupe : enregistrer reçoit jour_conseil", all("jour_conseil(donnees" in s.split("cs.enregistrer(")[1].split("\n")[0]
                                                                      for s in src)


def cas_porte():
    c = charger("cordoba-29-11-2100")
    yield "porte : page de LA TreePlanter capturée le 30/11 11:46, après 29/11 21:00 : fermée", \
        fa.porte(c, CFG["duree_match_h"]) == "Étape 0 : exporte la page de l'amical LA TreePlanter (29/11)"
    c2 = dict(c, maintenant="2026-11-30T11:50")
    yield "porte : même fixture à 30/11 11:50 (page capturée à 11:46) : ouverte", fa.porte(c2, CFG["duree_match_h"]) is None
    h = charger("hannover-01-12-1049")
    yield "porte : Benyo (02/12) pas encore joué à 01/12 10:49 : seul Cordoba (01/12 08:00) compte", \
        fa.porte(h, CFG["duree_match_h"]).endswith("Cordoba Knicks (01/12)")
    h2 = dict(h, maintenant="2026-12-01T09:59")
    yield "porte : Cordoba pas fini à 09:59 (08:00 + 2 h) : le précédent est Real Clube (page en base) : ouverte", \
        fa.porte(h2, CFG["duree_match_h"]) is None


def cas_cle():
    yield "clé de match = etat_jour._cle_fichier", fa.cle_de("Real Clube Garça e Laço", dt.date(2026, 11, 30)) == "real-clube-garca-e-laco-30-11"


def cas_barre_adversaire():
    """18/12 (fiche NEC | Ascendant du 19/12 refusée : Focus None, Zone None) : une barre « | » dans le nom de l'adversaire est
    échappée (\\|) dans les tableaux ; le validateur relit le nom entier et accepte la fiche."""
    d = charger("benyo-30-11-1155")
    d["match"]["opponent"] = "NEC | Ascendant"
    code, texte = fa.generer(d, CFG)
    yield "barre : fiche générée", code == 0
    yield "barre : ligne d'Écran 3 échappée", "| Tous les joueurs de NEC \\| Ascendant | tous |" in texte
    _, _, e3 = ecrans(texte)
    yield "barre : Écran 3 relu (Adversaire, Focus, Zone)", \
        [(l["Adversaire"], l["Focus défensif (1-5)"], vf._zone(l["Zone"])) for l in e3] == [("Tous les joueurs de NEC | Ascendant", "3", "Perimeter")]
    ecarts = vf.verifier(texte, donnees_validateur(d, texte), REGLES)
    yield f"barre : validateur sans écart bloquant ({[(e['regle'], e['case']) for e in ecarts if e['bloquante']]})", \
        not [e for e in ecarts if e["bloquante"]]
    yield "barre : forme de la fiche", qfb.controle_forme_fiche(texte) == []


def cas_fiche_gardee():
    """22/12 : l'ordre des quarts seul ne change pas une fiche déjà donnée ; une minute ou un réglage différent, si."""
    code, texte = fa.generer(charger("benyo-30-11-1155"), CFG)
    l = texte.splitlines()
    i, j = (next(k for k, x in enumerate(l) if x.startswith(f"| {q} |")) for q in ("Q1", "Q2"))
    autre = list(l)
    autre[i], autre[j] = l[j].replace("| Q2 |", "| Q1 |"), l[i].replace("| Q1 |", "| Q2 |")
    autre = "\n".join(autre).replace("généré le 20", "généré le 21", 1)
    g = fa.garder_ancienne(texte, autre)
    yield "gardée : quarts de l'ancienne fiche, horodatage de la nouvelle", g is not None and l[i] in g and "généré le 21" in g
    yield "refaite si un réglage change", fa.garder_ancienne(texte, autre.replace("| 36 | 3 |", "| 36 | 5 |", 1)) is None
    yield "refaite si les minutes changent", fa.garder_ancienne(texte, autre.replace("| 36 |", "| 24 |", 1)) is None
    yield "refaite si l'ancienne est illisible", fa.garder_ancienne("vide", autre) is None


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    jeux = [c for f in (cas_fiche_gardee, cas_fixtures, cas_composition, cas_releves, cas_adversaires, cas_tests, cas_regle_n_max, cas_e3_validateur, cas_e3_compteur, cas_e3_conseil, cas_date_conseil, cas_porte, cas_cle, cas_barre_adversaire) for c in f()]
    echecs = 0
    for nom, ok in jeux:
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)

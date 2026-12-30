"""Test de pipelines/aujourdhui_hockeynation.py sur le relevé figé du 2026-11-06 (sans réseau ni base).

Jeu d'essai : pipelines/jeu_essai/hockeynation/2026-11-06/ (8 requêtes du jour, registre, journal des enseignements).
Un cas par critère H1 à H6 de docs/journal-aujourdhui.md ; les cas « deux matchs sans équipe » et « lineup à
18 cases vides » sont fabriqués ici à partir du relevé (la base du jour n'en contient pas).
Lancer : python -I pipelines/test_aujourdhui_hockeynation.py   (code 1 si un cas se trompe)
"""
import contextlib
import datetime as dt
import json
import re
import sys
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent
sys.path.insert(0, str(DOSSIER))
import aujourdhui_hockeynation as hn  # noqa: E402
import forme  # noqa: E402

JOUR = dt.date(2026, 11, 6)
ESSAI = DOSSIER / "jeu_essai" / "hockeynation" / "2026-11-06"
FAIT = hn.auj.lire_fait(JOUR, base=ESSAI).splitlines()  # 03/12 : registre unique (aujourdhui.lire_fait)
LEARNINGS = (ESSAI / "learnings.md").read_text(encoding="utf-8")
DEPUIS = dt.date(2026, 11, 4)


def charger():
    brut = json.loads((ESSAI / "donnees.json").read_text(encoding="utf-8"))
    return {n: (v["cols"], [tuple(r) for r in v["rows"]]) for n, v in brut.items()}


def modifier(d, nom, fonction):
    cols, rows = d[nom]
    lst = [dict(zip(cols, r)) for r in rows]
    fonction(lst)
    cols = list(cols)
    for x in lst:  # 16/12 : une colonne ajoutée par la fonction (equipe_nom) est gardée
        cols += [c for c in x if c not in cols]
    d[nom] = (cols, [tuple(x.get(c) for c in cols) for x in lst])
    return d


def ajoute_divers(d, k, v):
    return modifier(d, "divers", lambda l: l.append({"k": k, "v": json.dumps(v, ensure_ascii=False)}))


def plan(d, fait=None, depuis=DEPUIS):
    return hn.plan_du_jour(d, JOUR, FAIT if fait is None else fait, LEARNINGS, depuis)


def lignes_table(texte, debut):
    """Lignes de données du tableau dont l'en-tête commence par `debut`."""
    out, dans = [], False
    for l in texte.splitlines():
        if l.startswith("| " + debut):
            dans = True
            continue
        if dans and l.startswith("|---"):
            continue
        if dans and l.startswith("|"):
            out.append([c.strip() for c in l.strip("|").split("|")])
        elif dans:
            break
    return out


def vieillir(ecran, age, statut="🟧 à refaire"):
    """Export `ecran` (préfixe) à `age` heures dans la ligne « export » de divers."""
    def f(l):
        for r in l:
            if r["k"] == "export":
                e = json.loads(r["v"])
                if e["ecran"].startswith(ecran):
                    e["age_h"], e["statut"] = age, statut
                    r["v"] = json.dumps(e, ensure_ascii=False)
    return f


def avec_match_pro(d):
    """26/12 : Roster et Lineups PRO ne sont demandés qu'avec un match PRO à préparer ; les cas de fraîcheur en posent un."""
    return modifier(d, "jeux", lambda l: l.append(match_a_venir("PRO", "2026-11-06T21:00:00", "Ours")))


def charger_frais():
    """16/12 : relevé où tous les exports du plan sont sous leur seuil (le Classement du 06/11 a 70 h, seuil 48 h du yaml)."""
    return modifier(charger(), "divers", vieillir("Classement", 5, "🟩 à jour"))


def h1():
    base = charger_frais()
    a, faire = hn.bloc_exports(base, FAIT, JOUR, hn.lignes(base, "jeux"))
    yield "H1 : tout est à jour, aucun export demandé", a == [] and faire == []
    d = modifier(avec_match_pro(charger_frais()), "divers", vieillir("Roster", 30))
    a, faire = hn.bloc_exports(d, [], JOUR, hn.lignes(d, "jeux"))
    yield "H1 : Roster à refaire et absent du registre = demandé", faire == ["Roster"] and "Exporte Roster" in a[0][1]
    a, faire = hn.bloc_exports(d, FAIT, JOUR, hn.lignes(d, "jeux"))
    yield "H1 : Roster cité refait dans le registre mais vieux en base = redemandé (porte : la base fait foi, 16/12)", faire == ["Roster"]
    d = modifier(charger_frais(), "divers", vieillir("Scouting staff", 30))
    a, faire = hn.bloc_exports(d, FAIT, JOUR, hn.lignes(d, "jeux"))
    yield "H1 : Scouting staff à refaire mais cité refait dans le registre = jamais redemandé", faire == []
    d = modifier(charger_frais(), "jeux", lambda l: [x for x in l if x["equipe"] == "PRO" and x["my_result"]][-1].update(detail=False))
    a, faire = hn.bloc_exports(d, [], JOUR, hn.lignes(d, "jeux"))
    yield "H1 : page du dernier match PRO absente = demandée", any(f.startswith("page du match PRO") for f in faire)
    a, faire = hn.bloc_exports(d, FAIT, JOUR, hn.lignes(d, "jeux"))
    yield "H1 : l'export des matchs du registre couvre les pages de match", faire == []
    fait_change = FAIT + ["- [23:00 utc] entraînement modifié : nouveaux choix saisis"]
    a, faire = hn.bloc_exports(charger(), fait_change, JOUR, hn.lignes(charger(), "jeux"))
    yield "H1 : Training demandé si son journal est plus vieux que le dernier changement", "Training" in faire
    a, faire = hn.bloc_exports(charger(), FAIT, JOUR, hn.lignes(charger(), "jeux"))
    yield "H1 : Training non demandé sans changement plus récent", "Training" not in faire


def h2():
    d = charger()
    s = hn.bloc_scouts(d, FAIT)
    yield "H2 : une ligne par scout (6)", len(s) == 6 and len({x[0] for x in s}) == 6
    yield "H2 : la cible est sans rapport", all(x[5] == 0 for x in s)

    def uden(l):
        l.append({"scout": "Patrik Táborský", "categorie": "A poste + nation", "rang": 1, "joueur": "Kevin Uden", "poste": "C", "nation": "Netherlands", "rapports": 0})

    d2 = modifier(charger(), "cibles", uden)
    yield "H2 : Uden est la cible quand rien ne le retire", [x for x in hn.bloc_scouts(d2, []) if x[0] == "Patrik Táborský"][0][1].endswith("Kevin Uden")
    ligne = "- [15:25 utc] kevin uden déjà scouté : à retirer des cibles — source : déclaré par l'utilisateur"
    yield "H2 : « déjà scouté » du registre retire la cible", not [x for x in hn.bloc_scouts(d2, [ligne]) if "Uden" in x[1]]
    d3 = ajoute_divers(charger(), "declare", {"name": "Kevin Uden", "detail": "déjà scouté", "kind": "x"})
    d3 = modifier(d3, "cibles", uden)
    yield "H2 : une déclaration en base retire aussi la cible", not [x for x in hn.bloc_scouts(d3, []) if "Uden" in x[1]]


def h3():
    d = charger()
    jeux = hn.lignes(d, "jeux")
    attendu = len([j for j in jeux if j["my_result"] and j["equipe"] in hn.EQUIPES and hn.vers_date(j["scheduled_at"]) > DEPUIS])
    tab, defs, reg, inc = hn.bloc_matchs(d, JOUR, DEPUIS, dt.date(2026, 10, 25))
    yield "H3 : une ligne par match joué des 4 équipes depuis le dernier passage", len(tab) == attendu and attendu >= 4
    yield "H3 : les 4 équipes du club sont présentes", {r[0].split(" ")[0] for r in tab} >= set(hn.EQUIPES_CLUB)
    yield "H3 : résultat en mot, jamais le score brut", all(r[2] in ("Victoire", "Défaite") for r in tab) and not any(re.search(r"(?<![\d-])\d{1,2}-\d{1,2}(?![\d-])", " ".join(r[:3])) for r in tab)
    yield "H3 : « mérité ou non » donne le nombre de matchs de la comparaison", all(re.search(r"sur \d+ matchs|indéterminé", r[3]) for r in tab)
    yield "H3 : FRM, U21, U17 marqués « expérience sans notre choix »", all("expérience sans notre choix" in r[0] for r in tab if not r[0].startswith("PRO"))
    yield "H3 : chaque défaite a oui / non / indéterminé et oui / non pour la structure", len(defs) == len([r for r in tab if r[2] == "Défaite"]) and all(
        re.match(r"(oui|non|indéterminé)", x[3]) and re.match(r"(oui|non)", x[4]) for x in defs)
    yield "H3 : un taux indéterminé affiche son intervalle", all("IC95" in x[3] for x in defs if x[3].startswith("indéterminé"))
    # deux matchs sans équipe (jours 10 et 11) : fabriqués en vidant l'équipe de deux matchs PRO réels

    def vide(l):
        for x in l:
            if x["equipe"] == "PRO" and re.search(r"Forest Hills|Helsinki", x["home"] + x["away"]):
                x["equipe"] = None

    def vide_detail(l):
        ids = {j["game_id"] for j in hn.lignes(d2, "jeux") if j["equipe"] is None}
        for x in l:
            if x["game_id"] in ids:
                x["team_level"] = None

    d2 = modifier(charger(), "jeux", vide)
    d2 = modifier(d2, "details", vide_detail)
    tab2, defs2, _, inc2 = hn.bloc_matchs(d2, JOUR, dt.date(2026, 11, 1), dt.date(2026, 10, 25))
    inconnus = [r for r in tab2 if r[0] == "équipe inconnue"]
    yield "H3 : les deux matchs sans équipe sont des lignes « équipe inconnue »", len(inconnus) == 2 and inc2
    yield "H3 : aucun match ignoré quand l'équipe est inconnue", len(tab2) >= len(tab) - 0 and all(r[2] in ("Victoire", "Défaite") for r in inconnus)
    # jugement : oui, non, indéterminé
    m = {"game_id": "x", "my_result": "L", "bn": 0, "tn": 40, "bo": 3, "te": 20, "xn": 3.0, "xe": 1.0}
    gb = (30, 250, 220, 250, 5)  # réalisation moyenne 12 %, arrêts moyens 88 %
    yield "H3 : volume pour nous et réalisation décelablement basse = « oui »", hn.rmh.juge_match(m, gb, None)[1].startswith("oui")
    m2 = {"game_id": "y", "my_result": "L", "bn": 1, "tn": 20, "bo": 4, "te": 40, "xn": 1.0, "xe": 3.0}
    yield "H3 : dominé en xG et en tirs = « non »", hn.rmh.juge_match(m2, gb, None)[1].startswith("non")
    m3 = {"game_id": "z", "my_result": "L", "bn": 2, "tn": 20, "bo": 3, "te": 20, "xn": 2.0, "xe": 2.5}
    yield "H3 : le reste = « indéterminé » avec l'intervalle", hn.rmh.juge_match(m3, gb, None)[1].startswith("indéterminé") and "IC95" in hn.rmh.juge_match(m3, gb, None)[1]


def h4():
    d = charger()
    p = plan(d)
    yield "H4 : aucun déclencheur = bloc tactique absent", p["motifs"] == [] and not any(a[1] == "Tactique" for a in p["actions"])

    def vides(l):
        for k in range(18):
            l.append({"k": "case", "v": json.dumps({"lineup": "A", "line": f"L{k}", "slot": "C", "joueur": None, "controle": "vide"})})

    d2 = modifier(charger(), "divers", vides)
    p2 = plan(d2)
    yield "H4 : lineup à 18 cases vides = tactique déclenchée", any("18 case(s)" in m for m in p2["motifs"]) and any(a[1] == "Tactique" for a in p2["actions"])
    d3 = ajoute_divers(charger(), "controle", {"controle": "hors poste", "valeur": 2, "etat": "à corriger"})
    yield "H4 : un joueur hors poste déclenche la tactique", any("hors poste" in m for m in plan(d3)["motifs"])
    ancien = hn.charger_conseils  # 03/12 : les tests sont des conseils de outputs/hockeynation/conseils.yaml (échéance en matchs)
    vrais = ancien()
    hn.charger_conseils = lambda: [dict(c, statut="ouvert", echeance=dict(c["echeance"], matchs=4)) if c["id"] == "C-064" else c for c in vrais]
    try:
        yield "H4 : un conseil arrivé à échéance déclenche la tactique", any("conseil arrivé à échéance : C-064" in m for m in plan(charger())["motifs"])
        for statut in ("conforme", "non conforme", "réglage modifié", "clos sans verdict"):  # 03/12 : jugé ou clos = plus de tactique
            hn.charger_conseils = lambda s=statut: [dict(c, statut=s, echeance=dict(c["echeance"], matchs=4)) for c in vrais]
            yield f"H4 : conseil à échéance déjà « {statut} » = pas de tactique", not any("conseil arrivé à échéance" in m for m in plan(charger())["motifs"])
    finally:
        hn.charger_conseils = ancien

    def deux_defaites(l):
        frm = [x for x in l if x["equipe"] == "FRM" and x["game_type"] == "League" and x["my_result"]]
        for x in frm[-2:]:
            x["my_result"] = "L"

    yield "H4 : deux défaites de suite d'une équipe déclenchent la tactique", any("deux défaites de suite" in m for m in plan(modifier(charger(), "jeux", deux_defaites))["motifs"])
    fait = FAIT + ["- [17:00 utc] lineup modifiée : nouveau montage"]
    yield "H4 : lineup exportée plus vieille que le dernier changement = déclenchée", any("plus vieille" in m for m in plan(charger(), fait)["motifs"])
    d4 = modifier(charger(), "divers", lambda l: [x.update(v=json.dumps({"cap_space": -250000, "salary_cap": 57500000})) for x in l if x["k"] == "cap"])
    p4 = plan(d4)
    yield "H4 : plafond négatif = première ligne 🟥, seule alerte hors plan", p4["actions"][0][0] == "🟥 URGENT" and p4["temps1"].split("\n")[2].startswith("| Priorité")


def h5():
    d = charger()
    ent = hn.bloc_entrainement(d)
    yield "H5 : un tableau par équipe, les 4 équipes", all(ent[eq] for eq in hn.EQUIPES_CLUB)
    yield "H5 : aucune compétence plafonnée proposée", not any("plafonn" in str(c[2]).lower() for eq in ent.values() for c in eq)
    yield "H5 : le joueur sans compétence ouverte est en fin de liste, sans coach", all(c[0] == "fin de liste" and c[3] == "" for eq in ent.values() for c in eq if c[2] == "aucune compétence ouverte")
    ordres = [c[0] for c in ent["PRO"] if isinstance(c[0], int)]
    yield "H5 : l'ordre de choix est croissant", ordres == sorted(ordres) and ordres[0] == 1
    t2 = plan(d)["temps2"]
    yield "H5 : le rendu a un tableau par équipe dans l'ordre PRO, FRM, U21, U17", [t2.find(f"Ordre de choix {eq}") for eq in hn.EQUIPES_CLUB] == sorted(t2.find(f"Ordre de choix {eq}") for eq in hn.EQUIPES_CLUB) and -1 not in [t2.find(f"Ordre de choix {eq}") for eq in hn.EQUIPES_CLUB]


def h6():
    d = charger_frais()
    p = plan(d)
    texte = p["temps1"] + "\n" + p["temps2"]
    yield "H6 : le rendu passe forme.py", forme.fautes_de(texte, "hockeynation") == []
    yield "H6 : aucun code interne (règle, saison, vue)", not re.search(r"\b[LC]-\d{3}\b|\bS2[67]\b|\bgold\.|\bsilver\.|\bhn_", texte)
    yield "H6 : le registre est dit en mots", "réalisation, pas volume" in texte and "L-001" not in texte
    yield "H6 : en_mots retire les codes", hn.en_mots("L-018 Kovalev P3 en S27 / S26") == "Kovalev P3 en saison en cours / saison précédente"
    yield "H6 : Rendu en deux temps, temps 1 se termine par la consigne « actions »", "Dis « actions » pour passer au temps 2." in p["temps1"]
    yield "H6 : dernière ligne = exports à faire aujourd'hui (aucun si tout est à jour)", p["temps1"].splitlines()[-1] == "Exports à faire aujourd'hui : aucun"
    d2 = modifier(charger(), "divers", lambda l: [l.append({"k": "case", "v": json.dumps({"controle": "vide"})}) for _ in range(3)])
    acts = plan(d2)["temps2"].split("Ordre de choix")[0]
    yield "H6 : au plus 5 actions dans le temps 2", len([r for r in lignes_table(acts, "Priorité")]) <= hn.ACTIONS_MAX


def h7():
    yield "H7 : le relevé figé est couvert par les requêtes (10 au plus)", set(charger()) <= set(hn.REQUETES) and len(hn.REQUETES) <= 10
    yield "H7 : le relevé date du 2026-11-06", (ESSAI / "fait-2026-11-06.md").exists() and (ESSAI / "learnings.md").exists()

    def lent(sql):  # 25/11 : un délai HTTPS (TimeoutError) arrêtait tout le plan au lieu d'une vue illisible
        raise TimeoutError("The read operation timed out")
    d, err, _ = hn.auj.lire_tout(lent, requetes=hn.REQUETES)  # 03/12 : lecteur unique (aujourdhui.lire_tout)
    yield "H7 : un délai réseau donne une vue illisible, jamais un arrêt", all(v is None for v in d.values()) and len(err) == len(hn.REQUETES)


def xg_absent():
    """01/12 : une page de match sans xG (page ancienne ou match en cours) faisait planter le plan."""
    m = {"xn": None, "xe": None, "bn": 2, "tn": 30, "te": 35, "my_result": "L"}
    try:
        r = hn.rmh.juge_match(m, (60, 600, 500, 550, 10), None)
        yield "xG absent : pas de plantage, verdict indéterminé", r[0].startswith("indéterminé")
    except TypeError:
        yield "xG absent : pas de plantage, verdict indéterminé", False


def porte_fraicheur():
    """30/11 : la fiche PRO a été calculée sur la lineup du 27/11 ; Lineups PRO ou Roster de plus de 24 h = étape 0, pas de tactique."""
    def vieillir(ecran):
        def f(l):
            for r in l:
                if r["k"] == "export":
                    e = json.loads(r["v"])
                    if e["ecran"].startswith(ecran):
                        e["age_h"], e["statut"] = 82, "🟧 à refaire"
                        r["v"] = json.dumps(e, ensure_ascii=False)
        return f
    d = avec_match_pro(charger())
    d["divers"] = None   # 01/12 : vue illisible (délai) affichée « absent de la base »
    t2 = plan(d)["temps2"]
    yield "porte : vue illisible dite illisible, jamais « absent de la base »", "absent de la base" not in t2 and "illisible" in t2
    frais = plan(avec_match_pro(charger()))["temps2"]
    yield "porte : exports frais, pas d'étape 0", "Étape 0" not in frais
    for ecran in ("Lineups PRO", "Roster"):
        t2 = plan(modifier(avec_match_pro(charger()), "divers", vieillir(ecran)))["temps2"]
        yield f"porte : {ecran} à 82 h → étape 0 en tête", t2.split("\n", 3)[2].startswith("## Étape 0") and ecran in t2
        yield f"porte : {ecran} à 82 h → aucune ligne de saisie de lineup PRO", \
            "Saisis la lineup PRO" not in t2 and "Fiche PRO à venir" not in t2


def depuis_passage():
    """30/11 : learnings.md arrêté au 04/11 faisait remonter 100 matchs ; le dernier passage (fait- ou aujourdhui-) prime."""
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        base = Path(t)
        (base / "fait-2026-11-25.md").write_text("x", encoding="utf-8")
        (base / "aujourdhui-2026-11-27.md").write_text("x", encoding="utf-8")
        (base / "fait-2026-11-30.md").write_text("x", encoding="utf-8")
        jour = dt.date(2026, 11, 30)
        yield "depuis : dernier passage avant le jour, veille comprise", hn.depuis_defaut(LEARNINGS, jour, base) == dt.date(2026, 11, 26)
        yield "depuis : learnings plus récent que le passage l'emporte", \
            hn.depuis_defaut("**Dernier match analysé : 2026-11-28 18:00", jour, base) == dt.date(2026, 11, 28)
        vide = base / "vide"
        vide.mkdir()
        yield "depuis : sans passage ni learnings, repli à J-2", hn.depuis_defaut("", jour, vide) == dt.date(2026, 11, 28)


def news():
    """03/12 : le plan lit les News du club (vue silver.hn_club_news, ligne « news » de divers)."""
    def uden(l):
        l.append({"scout": "Patrik Táborský", "categorie": "A poste + nation", "rang": 1, "joueur": "Kevin  Uden", "poste": "C", "nation": "Netherlands", "rapports": 0})

    d = modifier(charger(), "cibles", uden)
    d = ajoute_divers(d, "news", {"quand": "2026-11-06T08:00:12+00:00", "type": "scoute", "joueur": "kevin uden", "scout": "Ruben Koelewijn", "ligue": "League 3.3"})
    d = ajoute_divers(d, "news", {"quand": "2026-11-06T08:00:20+00:00", "type": "competence_max", "joueur": "Tomi Ahtola", "competence": "Skating", "niveau": 10})
    d = ajoute_divers(d, "news", {"quand": "2026-11-06T18:10:14+00:00", "type": "xp_joueur", "joueur": "Vít Kabát"})
    d = ajoute_divers(d, "news", {"quand": "2026-11-06T08:00:41+00:00", "type": "coach_plus", "joueur": None, "coach": "Anders Skaug", "competence": "Discipline", "niveau": 6})
    yield "news : joueur scouté retiré des cibles (nom normalisé)", not [x for x in hn.bloc_scouts(d, []) if "Uden" in x[1]]
    b = hn.bloc_news(d)
    yield "news : une ligne par news, du plus récent au plus ancien", len(b) == 4 and b[0][2] == "Vít Kabát"
    yield "news : news de coach sans joueur, coach nommé", any(r[2] == "Anders Skaug" and "Discipline" in r[3] for r in b)
    res = hn.plan_du_jour(d, JOUR, FAIT, LEARNINGS, DEPUIS)
    yield "news : section rendue dans le temps 1", "News depuis hier" in res["temps1"] and "Vít Kabát" in res["temps1"]
    yield "news : compétence au maximum signalée à l'entraînement", "Skating au maximum" in res["temps2"]
    d2 = ajoute_divers(charger(), "export", {"age_h": 30, "ecran": "News du club", "ordre": 15, "statut": "🟧 à refaire",
                                             "pour_quoi": "x", "dernier_paris": "2026-11-05T08:00:00"})
    a, _ = hn.bloc_exports(d2, [], JOUR, hn.lignes(d2, "jeux"))
    yield "news : News du club à refaire → ligne Export", any("News du club" in x[1] for x in a)
    base = hn.plan_du_jour(charger(), JOUR, FAIT, LEARNINGS, DEPUIS)
    yield "news : sans news en base, pas de section", "News depuis hier" not in base["temps1"]

    # 23/12 : les News paraissent à 09:00 ; un relevé de 08:02 est « à jour » en âge mais n'a pas les nouvelles du jour
    def demandees(releve, maintenant, fait=()):
        d3 = modifier(charger(), "divers", lambda l: l.__setitem__(slice(None), [x for x in l if "News du club" not in x["v"]]))
        d3 = ajoute_divers(d3, "export", {"age_h": 3, "ecran": "News du club", "ordre": 15, "statut": "🟩 à jour",
                                          "pour_quoi": "x", "dernier_paris": releve})
        d3["maintenant"] = dt.datetime.fromisoformat(maintenant)
        return any("News du club" in x[1] for x in hn.bloc_exports(d3, list(fait), JOUR, hn.lignes(d3, "jeux"))[0])

    yield "news : relevé avant 09:00, demandées après 09:00", demandees("2026-11-06T08:02:00", "2026-11-06T11:27:00")
    yield "news : relevé après 09:00, pas redemandées", not demandees("2026-11-06T09:05:00", "2026-11-06T11:27:00")
    yield "news : avant 09:00, le relevé de la veille après 09:00 suffit", not demandees("2026-11-05T11:00:00", "2026-11-06T08:30:00")
    yield "news : « déjà exporté » au registre ne couvre pas la parution de 09:00", \
        demandees("2026-11-06T08:02:00", "2026-11-06T11:27:00", ["- news exporté — source : déclaré par l'utilisateur"])

    # 23/12 : relevés de la veille 11:29, « 24 h à jour » au passage de 11:27 puis périmés dans l'heure
    for ecran in ("Scouting staff",):
        d4 = modifier(charger(), "divers", lambda l: l.__setitem__(slice(None), [x for x in l if ecran not in x["v"]]))
        d4 = ajoute_divers(d4, "export", {"age_h": 24, "ecran": ecran, "ordre": 6, "statut": "🟩 à jour",
                                          "pour_quoi": "x", "dernier_paris": "2026-11-05T11:29:00"})
        d4["maintenant"] = dt.datetime(2026, 11, 6, 11, 27)
        yield f"parution : {ecran} relevé hier 11:29 = plus demandé (26/12, les News suffisent)", not any(
            f"Exporte {ecran}" in x[1] for x in hn.bloc_exports(d4, [], JOUR, hn.lignes(d4, "jeux"))[0])


def coupe_ua(equipe, n, game_type="League"):
    """16/12 : un match de coupe UA (ou de tournoi) porte le niveau de la compétition (UACUP) dans `equipe` ; le nom de notre
    équipe (silver.hn_my_teams, colonne equipe_nom) dit laquelle. Les n premiers matchs joués de `equipe` passent en UACUP."""
    def f(l):
        for x in [x for x in l if x["equipe"] == equipe and x["game_type"] == game_type and x["my_result"]][:n]:
            x["equipe"], x["equipe_nom"] = "UACUP", equipe
    return f


def ua_cup():
    """Défaut 1 du 16/12 : les matchs de coupe UA de Chomelix Cows (PRO) sortaient « équipe inconnue », sans analyse."""
    d = modifier(charger(), "jeux", coupe_ua("PRO", 1, "Friendly"))
    tab, _, _, inc = hn.bloc_matchs(d, JOUR, dt.date(2026, 10, 25), dt.date(2026, 10, 25))
    yield "coupe UA : un match PRO au niveau UACUP n'est pas « équipe inconnue »", not [r for r in tab if r[0] == "équipe inconnue"] and not inc
    j = [x for x in hn.lignes(charger(), "jeux") if x["equipe"] == "PRO" and x["game_type"] == "Friendly" and x["my_result"]][0]
    pro = [r for r in tab if r[0] == "PRO" and r[1] == f"amical n° 1 du {hn.vers_date(j['scheduled_at'])} contre {hn.adversaire(j)}"]
    yield "coupe UA : il est analysé comme un match PRO (mérité ou non sur n matchs)", len(pro) == 1 and bool(re.search(r"sur \d+ matchs", pro[0][3]))


def numeros_frm():
    """Défaut 2 du 16/12 : FRM, deux matchs de coupe UA le 07/12 (niveau UACUP) puis deux le 09/12 numérotés « n° 1 et 2 »
    au lieu de 3 et 4."""
    d = modifier(charger(), "jeux", coupe_ua("FRM", 2))
    frm = [j for j in hn.lignes(charger(), "jeux") if j["equipe"] == "FRM" and j["game_type"] == "League" and j["my_result"]]
    tab, _, _, _ = hn.bloc_matchs(d, JOUR, dt.date(2026, 10, 25), dt.date(2026, 10, 25))
    troisieme = f"match n° 3 du {hn.vers_date(frm[2]['scheduled_at'])} contre {hn.adversaire(frm[2])}"
    yield "numéros FRM : le 3e match de ligue FRM est « match n° 3 » quand les deux premiers sont au niveau UACUP", \
        any(r[0].startswith("FRM") and r[1] == troisieme for r in tab)


def exports_temps2(t2):
    """{écran: priorité} des exports du temps 2 : lignes de l'Étape 0 et dernière ligne « Exports à faire aujourd'hui »."""
    out = {}
    for l in t2.splitlines():
        m = re.match(r"\| (🟥 URGENT|🟧 IMPORTANT|🟩 SUIVI) \| Export \| exporte (.+?) — ", l)
        if m:
            out[m.group(2)] = m.group(1)
    fin = t2.splitlines()[-1].removeprefix("Exports à faire aujourd'hui : ")
    for e in ([] if fin == "aucun" else fin.split(" ; ")):
        out.setdefault(e, None)
    return out


def exports_temps1(t1):
    """{écran: priorité} du bloc 1 du temps 1 (« Exporte <écran> (relevé … »)."""
    bloc = t1.split("## 1. Exports", 1)[1].split("## 2.", 1)[0]
    return {r[2].removeprefix("Exporte ").split(" (")[0]: r[0] for r in lignes_table(bloc, "Priorité")}


def source_unique():
    """Défaut 4 du 16/12 : le temps 1 oubliait Matchs, Lineups PRO, Training et Classement, le temps 2 mettait Roster et Lineups
    en URGENT. Une seule source des seuils : fraicheur.exports_utiles de hockeynation.yaml (temps 1, temps 2, contrat_core)."""
    cfg = hn.fraicheur.config("hockeynation")
    utiles = {u["ecran"]: u for u in cfg["exports_utiles"]}
    yield "source unique : chaque export utile a son seuil max_h dans le yaml", all("max_h" in u for u in utiles.values())
    yield "source unique : seuil de Matchs (programme) = 1 jour (24 h)", utiles.get("Matchs (programme)", {}).get("max_h") == 24
    yield "source unique : la porte tactique PRO n'a aucun seuil en double (lu dans exports_utiles)", \
        all("max_h" not in s and s["ecran"] in utiles for p in cfg["portes"].values() for s in p["exports"])
    d = avec_match_pro(charger_frais())
    for ecran, age in (("Matchs (programme)", 30), ("Lineups PRO", 30), ("Training (journal)", 30), ("Classement", 50)):  # Training : voir ci-dessous (23/12)
        d = modifier(d, "divers", vieillir(ecran, age))
    _, faire = hn.bloc_exports(d, [], JOUR, hn.lignes(d, "jeux"))
    yield "temps 1 : journal Training vieux sans changement d'entraînement = pas demandé (23/12)", \
        "Training (journal)" not in faire
    yield "temps 1 : Matchs et Lineups PRO au-delà du seuil sont demandés, jamais le Classement (26/12)", \
        {"Matchs (programme)", "Lineups PRO"} <= set(faire) and "Classement" not in faire
    d = modifier(modifier(avec_match_pro(charger_frais()), "divers", vieillir("Roster", 30)), "divers", vieillir("Lineups PRO", 30))
    p = plan(d, fait=[])
    t1, t2 = exports_temps1(p["temps1"]), exports_temps2(p["temps2"])
    yield "cohérence : les deux temps listent les mêmes exports", set(t1) == set(t2) and {"Roster", "Lineups PRO"} <= set(t1)
    yield "cohérence : Roster et Lineups PRO en 🟥 URGENT dans les deux temps", \
        all(t1[e] == "🟥 URGENT" and t2[e] == "🟥 URGENT" for e in ("Roster", "Lineups PRO"))
    import contrat_core as cc
    yield "contrat_core lit le yaml : fixture 1 j, standing 2 j, training_plan 1 j, player_daily 1 j", \
        [cc.fraicheur_jours("hockeynation", e, 8) for e in ("fixture", "standing", "training_plan", "player_daily")] == [1, 2, 1, 1]
    yield "contrat_core : entité sans seuil dans le yaml ou autre jeu = seuil par défaut", \
        cc.fraicheur_jours("hockeynation", "staff", 8) == 8 and cc.fraicheur_jours("basketvibe", "standing", 8) == 8


def executer_main(dossier, argv, maintenant_paris):
    """16/12 : main() sur le relevé figé, sans base ni écriture dans le dépôt : BASE et JOURNAL dans `dossier`, heure de Paris
    fixée (heure_paris.paris), rapports de match coupés. Renvoie la sortie imprimée."""
    import contextlib
    import io
    import urllib.request
    reseau = urllib.request.urlopen

    def coupe(*a, **k):  # 30/12 : « sans base » pour de vrai ; des lectures partaient sur le réseau et la porte dépassait son délai
        raise OSError("réseau coupé pendant le test")
    urllib.request.urlopen = coupe
    sauve = (hn.BASE, hn.JOURNAL, hn.auj.lire_tout, hn.rmh.ecrire, hn.heure_paris.paris, sys.argv, hn.sv.FICHIER)
    hn.BASE, hn.JOURNAL, hn.sv.FICHIER = dossier, dossier / "journal.md", dossier / "suivi-plan.json"  # 30/12 : la mémoire du plan non plus
    hn.auj.lire_tout = lambda executer, requetes: (charger_frais(), {}, len(requetes))
    hn.rmh.ecrire = lambda *a, **k: []
    hn.heure_paris.paris = lambda utc=None: maintenant_paris
    sys.argv = ["aujourdhui_hockeynation.py"] + argv
    class Sortie(io.StringIO):
        def reconfigure(self, **k):  # main() appelle sys.stdout.reconfigure
            pass
    sortie = Sortie()
    try:
        with contextlib.redirect_stdout(sortie):
            hn.main()
    finally:
        hn.BASE, hn.JOURNAL, hn.auj.lire_tout, hn.rmh.ecrire, hn.heure_paris.paris, sys.argv, hn.sv.FICHIER = sauve
        urllib.request.urlopen = reseau
    return sortie.getvalue()


def heure_de_paris():
    """Défaut 5 du 16/12 : « généré le » (fichier) et la ligne du journal étaient à l'heure UTC du conteneur (12:04 pour 13:04)."""
    import tempfile
    paris = dt.datetime(2026, 12, 17, 0, 30, tzinfo=dt.timezone(dt.timedelta(hours=1)))  # 16/12 23:30 UTC
    with tempfile.TemporaryDirectory() as t:
        dossier = Path(t)
        executer_main(dossier, ["--temps", "1"], paris)
        f = dossier / "aujourdhui-2026-12-17.md"
        yield "heure de Paris : sans --jour, le jour est celui de Paris (17/12 00:30 à Paris)", f.exists()
        yield "heure de Paris : « généré le » à l'heure de Paris", f.exists() and f.read_text(encoding="utf-8").startswith("<!-- généré le 2026-12-17 00:30 -->")
        journal = (dossier / "journal.md").read_text(encoding="utf-8") if (dossier / "journal.md").exists() else ""
        yield "heure de Paris : ligne du journal à l'heure de Paris", journal.startswith("| 2026-12-17 00:30 | hockeynation temps 1 (2026-12-17)")


def que_faire():
    """Défaut 6 du 16/12 : la porte P (avancement.porte_plan) compte outputs/hockeynation/que-faire-AAAA-MM-JJ.md ; le script
    n'écrivait que aujourdhui-AAAA-MM-JJ.md. Il écrit aussi le que-faire du jour, plan court du temps 1 (deux temps : décision
    de l'utilisateur, skill hockeynation-aujourdhui)."""
    import tempfile
    import avancement
    paris = dt.datetime(2026, 11, 6, 18, 0)
    with tempfile.TemporaryDirectory() as t:
        dossier = Path(t)
        executer_main(dossier, ["--temps", "1", "--jour", "2026-11-06"], paris)
        f = dossier / "que-faire-2026-11-06.md"
        yield "que-faire : le script écrit que-faire-AAAA-MM-JJ.md", f.exists()
        ok, preuve = avancement.porte_plan(dossier, dt.date(2026, 11, 6))
        yield "que-faire : la porte passage-7j compte 1 jour sur 7 après une exécution", "1/7 que-faire" in preuve
        texte = f.read_text(encoding="utf-8") if f.exists() else ""
        lignes = texte.splitlines()
        yield "que-faire : passe forme.py", texte != "" and forme.fautes_de(texte, "hockeynation") == []
        aujourdhui = (dossier / "aujourdhui-2026-11-06.md").read_text(encoding="utf-8") if (dossier / "aujourdhui-2026-11-06.md").exists() else ""
        yield "que-faire : renvoie au plan complet aujourdhui-AAAA-MM-JJ.md (toujours écrit)", "aujourdhui-2026-11-06.md" in texte and "temps 2" in aujourdhui
    d = modifier(modifier(avec_match_pro(charger_frais()), "divers", vieillir("Roster", 30)), "divers", vieillir("Matchs (programme)", 30))
    q = hn.plan_du_jour(d, JOUR, [], LEARNINGS, DEPUIS)["que_faire"]
    yield "que-faire : les exports du temps 1 y sont, Roster compris", "## Exports à faire" in q and "| Roster |" in q and "| Matchs (programme) |" in q


PROGRAMMES = {"PRO": "50cf5f9e-4fb2-4469-9f57-e291fe5ce3cd", "FRM": "9c3df9ae-5e1b-4b3b-a9d3-3b593b5c18e9",
              "U21": "e44a02bc-bc7a-42de-b853-2271d74a00bd", "U17": "02b15998-21ca-4b55-94d2-64d65037c83a",
              "ISL": "b19873de-482d-431f-9cb8-f62aa7a16572", "ISL21": "e403da50-d117-4276-8554-2130789f460d",
              "HUA": "18f5fa55-a9ae-4ece-ba1c-a2866ff8d280"}


def ajoute_programmes(d, ages):
    """16/12 : lignes « programme » de divers (dernière capture de /team/:id/schedule par équipe), âge en heures par équipe."""
    for eq, age in ages.items():
        quand = dt.datetime(2026, 11, 6, 18, 0) - dt.timedelta(hours=age)
        d = ajoute_divers(d, "programme", {"team_id": PROGRAMMES[eq], "dernier_paris": quand.isoformat(), "age_h": age})
    return d


def matchs_programme():
    """16/12 (relance sur données fraîches) : l'utilisateur a exporté les programmes de PRO, FRM, U21 et U17 (route
    /team/:id/schedule, lue par silver.hn_games) ; gold.hn_exports_state ne regarde que /club/:id/game-overview et le plan
    redemandait « Matchs (programme) » à 162 h."""
    club = {"PRO": 1, "FRM": 1, "U21": 1, "U17": 1}
    d = ajoute_programmes(modifier(charger_frais(), "divers", vieillir("Matchs (programme)", 162)), club)
    _, faire = hn.bloc_exports(d, [], JOUR, hn.lignes(d, "jeux"))
    yield "programme : les 4 programmes du club exportés il y a 1 h = Matchs (programme) à jour", "Matchs (programme)" not in faire
    p = plan(d, fait=[])
    yield "programme : les deux temps ne demandent plus Matchs (programme)", \
        "Matchs (programme)" not in p["temps1"] and "Matchs (programme)" not in p["temps2"]
    d = ajoute_programmes(modifier(charger_frais(), "divers", vieillir("Matchs (programme)", 162)), {"PRO": 1, "FRM": 1, "U21": 1})
    _, faire = hn.bloc_exports(d, [], JOUR, hn.lignes(d, "jeux"))
    yield "programme : un programme du club manquant (U17) = Matchs (programme) toujours demandé", "Matchs (programme)" in faire
    d = ajoute_programmes(modifier(charger_frais(), "divers", vieillir("Matchs (programme)", 162)), {**club, "U17": 30})
    a, faire = hn.bloc_exports(d, [], JOUR, hn.lignes(d, "jeux"))
    yield "programme : le plus vieux des 4 programmes (30 h) fait l'âge de Matchs (programme)", \
        "Matchs (programme)" in faire and any("30 h)" in x for _, x in a)


def numeros_par_competition():
    """Relance du 16/12 : U21 avait deux « match n° 7 » (coupe amicale le 09/12, playoffs le 15/12) et PRO un « match n° 3 » le
    10/12 (coupe UA) après 13 matchs de ligue : le rang est compté par compétition, la compétition doit être dite."""
    def f(l):
        u21 = [x for x in l if x["equipe"] == "U21" and x["game_type"] == "League" and x["my_result"]]
        for x in u21[-2:]:
            x["game_type"] = "Playoffs"
        pro = [x for x in l if x["equipe"] == "PRO" and x["game_type"] == "League" and x["my_result"]]
        pro[-1]["game_type"] = "UA Cup"
    d = modifier(charger(), "jeux", f)
    tab, _, _, _ = hn.bloc_matchs(d, JOUR, dt.date(2026, 10, 25), dt.date(2026, 10, 25))
    yield "numéros : un match de playoffs est « match de playoffs n° k »", any(r[0].startswith("U21") and r[1].startswith("match de playoffs n° 1 ") for r in tab)
    yield "numéros : un match de coupe UA est « match de coupe UA n° k »", any(r[0] == "PRO" and r[1].startswith("match de coupe UA n° 1 ") for r in tab)
    yield "numéros : un match de ligue reste « match n° k »", any(r[0] == "PRO" and r[1].startswith("match n° 1 ") for r in tab)


NOMS_EQUIPES = ("PRO", "FRM", "U21", "U17", "Islande", "Islande U21", "Huaraz Lamas")


def match_hors_club(eq, quand, passe, status="upcoming", resultat=None):
    """16/12 : un match d'Islande, d'Islande U21 ou de Huaraz Lamas ajouté à la requête « jeux » (le relevé du 06/11 n'en a pas)."""
    def f(l):
        l.append({"game_id": f"essai-{eq}-{quand}", "equipe": eq, "game_type": "WC" if eq.startswith("ISL") else "Tournament",
                  "scheduled_at": quand, "my_result": resultat, "home": None, "away": None, "home_is_mine": None, "detail": False,
                  "status": status, "passe": passe})
    return f


def couverture_de(texte):
    """{équipe: (matchs, fiche)} du tableau « Équipe | Matchs … | Fiche tactique »."""
    return {r[0]: (r[1], r[2]) for r in lignes_table(texte, "Équipe | Matchs") if len(r) >= 3}


def blocs_jamais_vides():
    """Point 7 du 16/12 : rien sur le scouting, l'Islande, l'Islande U21 et Huaraz Lamas. Chaque bloc (Scouts ; matchs et fiche
    tactique de nos 7 équipes) affiche son contenu ou « vide : <cause> », dans le temps 1, le temps 2 et le que-faire."""
    p = plan(charger_frais(), fait=[])
    for ou in ("temps1",):
        c = couverture_de(p[ou])
        yield f"couverture ({ou}) : une ligne par équipe, les 7, aucune case vide", \
            set(c) == set(NOMS_EQUIPES) and all(m.strip() and f.strip() for m, f in c.values())
    c = couverture_de(p["temps1"])
    yield "couverture : Islande sans match en base = « vide : aucun match … »", c.get("Islande", ("",))[0].startswith("vide : aucun match")
    yield "couverture : fiche FRM = « vide : » avec sa cause", c.get("FRM", ("", ""))[1].startswith("vide : ")
    yield "couverture : le temps 2 dit la fiche de chacune des 7 équipes", set(couverture_de(p["temps2"])) == set(NOMS_EQUIPES)
    yield "scouts : le que-faire montre le tableau des scouts (une ligne par scout)", len(lignes_table(p["que_faire"], "Scout")) == 6
    yield "que-faire : les 7 équipes sont nommées, aucun bloc effacé en silence", all(n in p["que_faire"] for n in NOMS_EQUIPES)
    d = charger_frais()
    d["scouts"], d["cibles"] = (["scout", "nb_total"], []), (["scout", "categorie", "rang", "joueur", "poste", "nation", "rapports"], [])
    p = plan(d, fait=[])
    yield "scouts : aucun scout en base = ligne « vide : <cause> » (temps 1 et que-faire)", \
        all(re.search(r"Scouts.*vide : ", p[ou]) for ou in ("temps1", "que_faire"))
    d = ajoute_programmes(modifier(charger_frais(), "jeux", match_hors_club("HUA", "2026-11-05T18:00:00", True)), {"HUA": 170})
    p = plan(d, fait=[])
    yield "Huaraz : match passé encore « à venir » = export du programme de Huaraz Lamas dans les deux temps", \
        "programme de Huaraz Lamas" in p["temps1"] and "programme de Huaraz Lamas" in p["temps2"].splitlines()[-1]
    yield "Huaraz : la case matchs dit la cause (sans résultat, relevé du programme)", \
        "sans résultat" in couverture_de(p["temps1"]).get("Huaraz Lamas", ("",))[0] and "relevé" in couverture_de(p["temps1"])["Huaraz Lamas"][0]
    d = modifier(charger_frais(), "jeux", match_hors_club("ISL", "2026-11-04T18:00:00", True, status="ended"))
    c = couverture_de(plan(d, fait=[])["temps1"])
    yield "Islande : match terminé sans résultat en base = cause dite (pas d'export demandé)", \
        "terminé" in c.get("Islande", ("",))[0] and "programme d'Islande" not in plan(d, fait=[])["temps1"]
    d = modifier(charger_frais(), "jeux", match_hors_club("HUA", "2026-11-07T00:15:00", False))
    p = plan(d, fait=[])
    yield "Huaraz : match demain sans fiche du jour = ligne « Fiche Huaraz Lamas à venir », sans commande", "Fiche Huaraz Lamas à venir" in p["temps2"] and "fiche_tactique_hockeynation.py" not in p["temps2"]
    yield "Huaraz : case fiche « à générer » avec la date du match", couverture_de(p["temps2"]).get("Huaraz Lamas", ("", ""))[1].startswith("à générer")
    d = modifier(charger_frais(), "jeux", match_hors_club("HUA", "2026-11-06T14:00:00", False))
    modifier(d, "jeux", lambda l: l[-1].update(modifiable=False))
    p = plan(d, fait=[])
    yield "Huaraz : match déjà verrouillé (coup d'envoi − 1 h passé) = pas de fiche à générer", \
        "Fiche Huaraz Lamas à venir" not in p["temps2"] and not couverture_de(p["temps2"]).get("Huaraz Lamas", ("", ""))[1].startswith("à générer")
    with nations(True):
        t1 = plan(modifier(charger_frais(), "jeux", match_hors_club("ISL", "2026-11-05T18:00:00", True)), fait=[])["temps1"]
    yield "accord : « programme d'Islande », jamais « de Islande »", "programme d'Islande" in t1 and "de Islande" not in t1
    yield "requête jeux : les matchs d'Islande et d'Islande U21 (ni à domicile ni à l'extérieur « à nous ») sont lus par leur id", \
        all(hn.Q_JEUX.count(i) >= 2 for i in PROGRAMMES.values())


def cible_suivante():
    """23/12 (fusion de la tâche scouts dans le plan) : cible suivante, talents non vus de la draft devant, scouts au temps 2."""
    cols = ["scout", "categorie", "rang", "joueur", "poste", "nation", "rapports"]
    d = charger_frais()
    d["scouts"] = (["scout", "nb_total"], [["A", 2], ["B", 1]])
    d["cibles"] = (cols, [["A", "A poste + nation", 1, "Un Proche", "C", "Norway", 0],
                          ["A", "C nation", 40, "Draft Voulu", "LD", "Norway", 0],
                          ["B", "B poste", 7, "Seul Restant", "RD", "Latvia", 0]])
    s = hn.bloc_scouts(d, [])
    yield "suivante : la 2e cible du scout est donnée", s[0][1].endswith("Un Proche") and s[0][-1].endswith("Draft Voulu")
    yield "suivante : « plus de cible » quand il n'en reste qu'une", s[1][-1] == "plus de cible"
    d["priorite"] = ["draft voulu"]
    s = hn.bloc_scouts(d, [])
    yield "draft : une cible prioritaire passe devant la catégorie", s[0][1].endswith("Draft Voulu") and s[0][-1].endswith("Un Proche")
    p = plan(d, fait=[])
    yield "temps 2 : le tableau des scouts y figure avec la cible suivante", "Suivante" in p["temps2"] and "Un Proche" in p["temps2"]
    l = [(60, 50, "Vu Fort", "C", 1, "", "SHO / -DEF", None), (80, 60, "Draft Voulu", "LD", 1, "", "non vus", None),
         (90, 70, "Ecarte", "LD", 1, "", "non vus", "faible DEF"), (50, 80, "Draft Ensuite", "RD", 1, "", "non vus", None)]
    yield "draft : priorité = conformes aux talents non vus, meilleur score d'abord", \
        hn.noms_prioritaires([l]) == ["draft voulu", "draft ensuite"]


def regles_26_12():
    """26/12 (utilisateur) : « pk tu veux le classement », « pk scouting staff avec le news tu peux pas t'en sortir »."""
    d = modifier(charger(), "divers", vieillir("Classement", 300))
    d = modifier(d, "divers", vieillir("Scouting staff", 300))
    faire = plan(d, fait=[])["a_faire"]
    yield "26/12 : Classement jamais demandé à l'âge (le plan ne le lit pas)", "Classement" not in faire
    yield "26/12 : Scouting staff jamais demandé à l'âge (les News suffisent)", "Scouting staff" not in faire

    # Roster et Lineups PRO : seulement s'il y a un match PRO à préparer (aujourd'hui ou demain)
    d = modifier(modifier(charger_frais(), "divers", vieillir("Roster", 48)), "divers", vieillir("Lineups PRO", 48))
    sans = modifier(d, "jeux", lambda l: l.__setitem__(slice(None), [x for x in l if x["equipe"] != "PRO" or x["my_result"]]))
    p = plan(sans, fait=[])
    yield "26/12 : sans match PRO à préparer, ni Roster ni Lineups PRO demandés", \
        not {"Roster", "Lineups PRO"} & set(p["a_faire"])
    yield "26/12 : sans match PRO à préparer, pas d'Étape 0 au temps 2", "Étape 0" not in p["temps2"]
    d = modifier(modifier(charger_frais(), "divers", vieillir("Roster", 48)), "divers", vieillir("Lineups PRO", 48))
    avec = modifier(d, "jeux", lambda l: l.append(match_a_venir("PRO", "2026-11-06T21:00:00", "Ours")))
    yield "26/12 : match PRO le jour même, Roster et Lineups PRO demandés", \
        {"Roster", "Lineups PRO"} <= set(plan(avec, fait=[])["a_faire"])

    # « quels matchs pro ? » : les matchs sans résultat sont nommés ; l'heure limite de saisie est dite en tête
    passe = dict(match_a_venir("PRO", "2026-11-05T00:00:00", "Cold Lake Crows"), game_id="passe-pro", passe=True)
    d = modifier(charger_frais(), "divers", vieillir("Matchs (programme)", 48))
    d = modifier(d, "jeux", lambda l: l.append(passe))
    ligne = next((a for _, a in hn.bloc_exports(d, [], JOUR, hn.lignes(d, "jeux"))[0] if "Matchs (programme)" in a), "")
    yield "26/12 : l'export des matchs nomme le match sans résultat", "PRO 05/11 00:00 contre Cold Lake Crows" in ligne
    d = modifier(charger_frais(), "jeux", lambda l: l.append(match_a_venir("HUA", "2026-11-06T19:45:00", "Mud Sharks")))
    p = plan(d, fait=[])
    attendu = "Huaraz Lamas : match à 19:45, saisie avant 18:45"
    yield "26/12 : heure limite du jour en tête du temps 1 et du que-faire", \
        attendu in p["temps1"].split("## 1.")[0] and "contre Mud Sharks, 19:45 — avant 18:45" in p["que_faire"]

    # « pk tu me redonnes tjrs les scouts » : un scout en mission n'a rien à placer tant que les News ne le libèrent pas
    def scouts(news, fait=()):
        d = charger_frais()
        d["scouts"] = (["scout", "nb_total"], [["A", 2], ["B", 2]])
        d["cibles"] = (["scout", "categorie", "rang", "joueur", "poste", "nation", "rapports"],
                       [("A", "B poste", 1, "Un", "C", "Norway", 0), ("B", "B poste", 2, "Deux", "C", "Norway", 0)])
        for s in ("A", "B"):
            d = ajoute_divers(d, "mission", {"scout": s, "day": "2026-11-05"})
        for n in news:
            d = ajoute_divers(d, "news", n)
        return plan(d, fait=list(fait))
    fini = {"quand": "2026-11-06T09:00:00", "type": "scoute", "joueur": "Autre", "scout": "A"}
    p = scouts([fini])
    yield "26/12 : seul le scout libéré par les News reçoit une cible", \
        [(l[0], l[2]) for l in lignes_table(p["que_faire"], "Scout |")] == [("A", "n° 1 Un"), ("B", "—")]
    yield "26/12 : les autres sont dits en mission, rien à placer", "En mission, rien à placer : B" in p["que_faire"]
    p = scouts([fini], fait=["- 11:00 — scouts faits (déclaré par l'utilisateur)."])
    yield "26/12 : cible déclarée placée après la News = plus redonnée", \
        not lignes_table(p["temps1"], "Scout |") and "En mission, rien à placer : A, B" in p["temps1"]
    p = scouts([dict(fini, quand="2026-11-05T09:00:00")])
    yield "26/12 : News antérieure à la mission en cours = scout toujours en mission", not lignes_table(p["temps2"], "Scout |")

    sans = modifier(charger_frais(), "jeux", lambda l: l.__setitem__(slice(None), [x for x in l if x["equipe"] != "PRO" or x["my_result"]]))
    sans = modifier(sans, "divers", lambda l: [l.append({"k": "case", "v": json.dumps({"controle": "vide"})}) for _ in range(3)])
    p = plan(sans, fait=[])
    yield "26/12 : sans match PRO à préparer, aucune fiche ni lineup PRO annoncée, même déclencheur présent", \
        "Fiche PRO à venir" not in p["temps2"] and "Saisis la lineup PRO" not in p["temps2"] and "déclencheur PRO" not in p["temps1"]

    # 02/12 puis 26/12 : comparer à ce qui est saisi en jeu, ne demander que ce qui change
    def entrainement(ordre, reglage):
        d = charger_frais()
        d["plan"] = (["team_level", "ordre", "joueur", "competence", "coach"],
                     [("PRO", 1, "Alpha", "SKA", "Coach"), ("PRO", 2, "Beta", "DEF", "Coach"), ("PRO", 3, "Gamma", "PAS", "Coach")])
        d = ajoute_divers(d, "saisi_ordre", {"team_level": "PRO", "noms": ordre, "releve": "2026-11-05T14:42:00"})
        d = ajoute_divers(d, "saisi_reglage", {"team_level": "PRO", "reglage": reglage, "releve": "2026-11-05T14:42:00"})
        return plan(d, fait=[])["temps2"]
    t2 = entrainement(["Alpha", "Beta", "Gamma"], {"Alpha": "SKA", "Beta": "DEF", "Gamma": "PAS"})
    yield "26/12 : ordre et compétences déjà saisis = aucune action d'entraînement", \
        "| Entraînement |" not in t2 and "Ordre de choix PRO" not in t2
    yield "26/12 : l'entraînement conforme est dit, avec la date du relevé", \
        "Entraînement PRO : rien à changer (relevé du jeu le 05/11 14:42)" in t2
    t2 = entrainement(["Beta", "Alpha", "Gamma"], {"Alpha": "DEF", "Beta": "DEF", "Gamma": "PAS"})
    yield "30/12 : toute l'équipe est dans l'ordre à saisir, ce qui change est marqué, le reste aussi est là", lignes_table(t2, "Rang | Joueur") == [
        ["🔁 1", "Alpha", "SKA", "rang 2, DEF"], ["🔁 2", "Beta", "DEF", "rang 1, DEF"], ["3", "Gamma", "PAS", "rang 3, PAS"]]
    yield "26/12 : une seule action d'entraînement, comptée", \
        "Change l'entraînement PRO : 2 cases, tableau ci-dessous" in t2 and "ressaisis" not in t2
    t2 = entrainement(["Alpha", "Beta"], {"Alpha": "SKA", "Beta": "DEF"})
    yield "30/12 : un joueur absent de l'ordre du jeu est à classer, il n'est plus oublié", "PRO : 1 case, tableau" in t2 and \
        ["🔁 3", "Gamma", "PAS", "pas classé, pas réglée"] in lignes_table(t2, "Rang | Joueur")

    # une fiche comparée au jeu sans aucune case à changer n'est pas une action
    lue = "Lineup A lue dans l'export Lineups du 05/11 22:14. 🔁 = case à changer.\n\n| poste | dans le jeu | à saisir |\n|---|---|---|\n"
    yield "26/12 : fiche sans case à changer = rien à saisir", hn.rien_a_saisir(lue + "| L1 C | Un | Un |\n")
    yield "26/12 : fiche avec une case à changer = à saisir", not hn.rien_a_saisir(lue + "| L1 C | Un | 🔁 Deux |\n")
    yield "26/12 : fiche sans lineup lue (composition idéale) = à saisir", \
        not hn.rien_a_saisir("**Lineups absent ou vide**\n| L1 C | | Un |\n")


def forme_basketvibe():
    """26/12 : « te rapprocher de celui de BasketVibe » (maquette approuvée) : saisie d'abord, puis une ligne par sujet."""
    def court(d, fait=()):
        return plan(d, fait=list(fait))["que_faire"]

    def sans_cap(d):
        return modifier(d, "divers", lambda l: l.__setitem__(slice(None), [x for x in l if x["k"] != "cap"]))

    def base():
        return sans_cap(modifier(charger_frais(), "jeux", lambda l: l.append(match_a_venir("HUA", "2026-11-06T19:45:00", "Mud Sharks"))))
    q = court(ajoute_divers(base(), "cap", {"captured_at": "2026-11-04T19:23:00", "cap_space": 1740000}))
    titres = ["Exports à faire", "## À saisir aujourd'hui", "### Huaraz Lamas contre Mud Sharks, 19:45 — avant 18:45", "### Scouts", "\n---\n",
              "Matchs : ", "News : ", "Décisions : ", "Finances : ", "Prochain match : ",
              "À exporter pour demain : ", "Détail : "]
    pos = [q.find(t) for t in titres]
    yield "forme : les blocs de la maquette, dans l'ordre", -1 not in pos and pos == sorted(pos)
    yield "forme : titre « Que faire — Hockey Nation — JJ/MM/AAAA »", q.startswith("# Que faire — Hockey Nation — 06/11/2026")
    yield "forme : aucun tableau de priorités", "| Priorité |" not in q
    yield "forme : marge sous le plafond dite avec sa date", \
        "Finances : marge sous le plafond 1 740 000 $ (relevé du 04/11) — rien à faire" in q
    yield "forme : passe forme.py", forme.fautes_de(q, "hockeynation") == []
    q = court(ajoute_divers(base(), "cap", {"captured_at": "2026-11-04T19:23:00", "cap_space": -5000}))
    yield "forme : plafond négatif en tête et dans les décisions", \
        -1 < q.find("🟥 URGENT") < q.find("## À saisir") and "\n- repasser sous le plafond salarial" in q
    yield "forme : salary cap non relevé = dit", "Finances : vide : salary cap absent de la base" in court(base())
    q = court(modifier(charger_frais(), "jeux", lambda l: l.append(match_a_venir("HUA", "2026-11-07T00:15:00", "Goats"))))
    yield "forme : match de demain daté, limite la veille", "Huaraz Lamas contre Goats, 07/11 00:15 — avant 06/11 23:15" in q
    vide = modifier(charger_frais(), "jeux", lambda l: l.__setitem__(slice(None), []))
    for cle in ("plan", "scouts", "cibles"):
        vide[cle] = (vide[cle][0], [])
    q = court(vide)
    yield "forme : rien à saisir = dit, aucun titre vide", "Rien à saisir." in q and "### Entraînement" not in q

    def entrainement(n, ordre):
        d = charger_frais()
        d["plan"] = (["team_level", "ordre", "joueur", "competence", "coach"],
                     [("U21", i, f"J{i}", "SKA", "Coach") for i in range(1, n + 1)])
        d = ajoute_divers(d, "saisi_ordre", {"team_level": "U21", "noms": ordre, "releve": "2026-11-05T14:54:00"})
        return court(d)
    q = entrainement(4, ["J2", "J1", "J4", "J3"])
    yield "forme : un joueur par ligne, jamais un tableau qui défile de droite à gauche (30/12)", "| Rang | Joueur | Dans le jeu |" in q and "| 🔁 4 | J4 | rang 3 |" in q \
        and "| Rang | 1 | 2 |" not in q and "4 cases à changer" in q
    yield "forme : entraînement conforme = « rien à changer » daté", \
        "Entraînement U21 : rien à changer (relevé du jeu le 05/11 14:54)" in entrainement(2, ["J1", "J2"])


def _coach(nom, somme, age=50, xp=5, rating=60, entrain=50):
    q, reste = divmod(somme, 5)
    return {"name": nom, "age": age, "xp": xp, "rating": rating, "training_rating": entrain,
            **{k: q + (i < reste) for i, k in enumerate(("ofp", "dfp", "bat", "pp", "pk"))}}


def _entree_decisions(**plus):
    import test_fiche_tactique_hockeynation as tf
    staff = [{**_coach(f"Nous {eq} {h}", 20), "team_level": eq, "head_coach": h} for eq in ("PRO", "FRM", "U21", "U17") for h in (True, False)]
    agent = lambda n, note, prix, age=20: {"name": n, "age": age, "rating": note, "positions": ["C"], "fa_salary": prix,  # noqa: E731
                                           "skills": [{"id": "END", "lvl": 8}]}
    return {"roster": tf.roster(), "en_route": [], "agents": [agent("Cher Star", 90, 9000000), agent("Bon Marché", 68, 2000000), agent("Trop Faible", 40, 1)],
            "coachs": [_coach("Vieux Maître", 45, age=64), _coach("Grand Chef", 34), _coach("Second Couteau", 30)], "staff": staff,
            "releve_agents": "2026-11-06T12:04:00", "releve_coachs": "2026-11-06T10:06:00", **plus}


def decisions_28_12():
    """28/12 (utilisateur) : « Décisions » n'est plus « aucune » par défaut : nom, gain, coût, date ; trop vieux = « non regardé »."""
    dh, quand = hn.dh, dt.datetime(2026, 11, 6, 18)
    ls = dh.lignes(_entree_decisions(), 3000000, quand, 13)
    t = "\n".join(ls)
    yield "point 4 : head coach = nom, gain, coût, date", \
        "Head coach PRO : Grand Chef (50 ans, note 60, 34 en match) à la place de Nous PRO True (20) : gain +14" in t and "relevé du 06/11 10:06" in t
    yield "point 4 : un coach n'est proposé qu'à un poste, la retraite proche est écartée", t.count("Grand Chef") == 1 and "Vieux Maître" not in t
    yield "point 4 : agent libre sous la marge = nom, sortant, gain, coût, date", \
        "à ta portée : Bon Marché" in t and "J 3 (61) sort : gain +7, demande 2 000 000 $, marge restante 1 000 000 $ (relevé du 06/11 12:04)" in t
    yield "point 4 : agent libre au-dessus de la marge dit hors budget", "hors budget : Cher Star" in t and "6 000 000 $ de trop" in t
    t = "\n".join(dh.lignes(_entree_decisions(agents=[]), 3000000, quand, 13))
    yield "point 4 : aucun renfort = dit avec le nombre comparé", "aucun renfort sous la marge de 3 000 000 $, 0 joueurs comparés" in t
    yield "coachs : droits U17 et U21 (note et expérience)", (not dh.eligible({"rating": 65, "xp": 10}, "U21")
        and dh.eligible({"rating": 69, "xp": 7}, "U21") and not dh.eligible({"rating": 55, "xp": 1}, "U17") and dh.eligible({"rating": 49, "xp": 10}, "FRM"))
    etat = [{"eq": e, "nom": n, "age": 50, "note": 60, "xp": 5, "retraite": r, "interim": i, "poste": n}
            for e, n, r, i in (("PRO", "True", False, True), ("U21", "False", False, False), ("FRM", "True", True, False))]
    staff = [{**_coach("Nous PRO True", 20), "team_level": "PRO", "head_coach": True}, {**_coach("Jeune False", 40), "team_level": "U21", "head_coach": False},
             {**_coach("Vieux True", 45), "team_level": "FRM", "head_coach": True}]
    promo = "\n".join(dh.lignes_coachs({"staff": staff, "etat": [{**etat[0]}, {**etat[1], "nom": "False"}, {**etat[2]}], "coachs": [_coach("Grand Chef", 30)],
                                        "releve_coachs": "2026-11-06T10:06:00"}, quand, 30, lambda n: ""))
    yield "coachs : promotion vers un poste d'intérimaire, jamais un partant", "Jeune False, promu de U21" in promo and "Vieux True, promu" not in promo
    u21 = {"staff": [{**_coach("Nous U21 False", 17, entrain=37), "team_level": "U21", "head_coach": False}], "etat": [], "releve_coachs": "2026-11-06T10:06:00",
           "coachs": [_coach("Bernie Vieux", 25, age=60, xp=6, entrain=66)]}
    yield "29/12 : ni coach âgé ni sans compétences de match en U21 (Wilton)", "Bernie Vieux" not in "\n".join(dh.lignes_coachs(u21, quand, 30, lambda n: ""))
    jeune_ok = {**u21, "coachs": [_coach("Jeune Complet", 32, age=40, xp=2, entrain=55)]}
    yield "29/12 : jeune coach complet proposé en U21", "Jeune Complet" in "\n".join(dh.lignes_coachs(jeune_ok, quand, 30, lambda n: ""))
    skaug = [{"eq": "FRM", "nom": n, "age": 50, "note": 60, "xp": 5, "retraite": n == "Blake", "interim": False, "poste": n} for n in ("Skaug", "Blake")]
    offert = {"staff": [{**_coach(f"Nous {n}", 29), "team_level": "FRM", "head_coach": False} for n in ("Skaug", "Blake")], "etat": skaug,
              "offres_coachs": [{"nom": "Rask", "poste": "Skaug"}], "releve_coachs": "2026-11-06T10:06:00",
              "coachs": [_coach("Edward Rask", 31, age=57), _coach("Autre Jeune", 45, age=40, xp=2)]}
    t = "\n".join(dh.lignes_coachs(offert, quand, 30, lambda n: ""))
    yield "29/12 : une offre faite ne se remplace ni ne se déplace", \
        "Edward Rask" in t and "à la place de Nous Skaug" in t and "déplacer" not in t and "Autre Jeune (40 ans, note 60, 45 en match) à la place de Nous Skaug" not in t
    fort, mou = {"strongest": ["Offensive Play", "Puck Battling"], "weakest": "Stick"}, {"strongest": ["Skating", "Pads"], "weakest": "Passing"}
    trois = [{**_coach(f"Nous {n}", v), "team_level": "U17", "head_coach": False} for n, v in (("Un", 14), ("Deux", 16), ("Trois", 28))]
    en_place = [{"eq": "U17", "nom": n, "age": 43, "note": 42, "xp": 0, "retraite": False, "interim": False, "poste": n, "talents": fort} for n in ("Un", "Deux", "Trois")]
    libres = [{**_coach("Vieux Fort", 29, age=58, rating=50, xp=3), "talents": fort}, {**_coach("Jeune Alpha", 24, age=44, rating=45, xp=1), "talents": fort},
              {**_coach("Jeune Beta", 23, age=43, rating=44, xp=0), "talents": fort}, {**_coach("Jeune Mou", 27, age=40, rating=44, xp=0), "talents": mou}]
    u17 = "\n".join(dh.lignes_coachs({"staff": trois, "etat": en_place, "coachs": libres, "releve_coachs": "2026-11-06T10:06:00"}, quand, 30, lambda n: ""))
    yield "30/12 : des jeunes à fort potentiel de match remplacent chaque assistant qu ils dépassent", \
        "Jeune Alpha" in u17 and "Jeune Beta" in u17 and "à la place de Nous Un" in u17 and "à la place de Nous Deux" in u17
    yield "30/12 : en U17, jamais un coach de plus de 45 ans", "Vieux Fort" not in u17
    bons = [{**_coach("Ancien Solide", 30, age=61, rating=68, xp=7, entrain=71), "ofp": 7}, {**_coach("Jeune Faible", 22, age=44, rating=45, xp=1, entrain=39), "ofp": 7}]
    v21 = "\n".join(dh.lignes_coachs({**u21, "coachs": bons}, quand, 30, lambda n: ""))
    yield "30/12 : en U21, un bon coach même âgé passe avant un jeune faible", "Assistant U21 : Ancien Solide (61 ans" in v21 and "Assistant U21 : Jeune Faible" not in v21
    yield "30/12 : le repli est nommé si le coach prend un poste plus haut ailleurs", "repli : Jeune Faible (44 ans)" in v21
    k = lambda i, lvl, m=False, f=False: {"id": i, "lvl": lvl, "max": m, "strongest": f}  # noqa: E731
    large = [k("OFP", 3, f=True), k("DFP", 5, f=True), k("BAT", 3), k("PP", 2), k("PK", 3)]
    etroit = [k("OFP", 5, f=True), k("DFP", 6, True), k("BAT", 6, True, True), k("PP", 5, True), k("PK", 3)]
    yield "30/12 : le potentiel d un coach compte ses plafonds (BAT fort plafonné à 6 borne les autres)", (dh.plafond({"skills": large}), dh.plafond({"skills": etroit})) == (50, 33)
    nous = [{**_coach("Nous Robertson", 14), "team_level": "U17", "head_coach": False}]
    lui = [{"eq": "U17", "nom": "Robertson", "age": 42, "note": 42, "xp": 0, "retraite": False, "interim": False, "poste": "r", "talents": fort, "skills": large}]
    mou_ = {**_coach("Jeune Etroit", 25, age=44, rating=44, xp=1), "talents": fort, "skills": etroit}
    r17 = "\n".join(dh.lignes_coachs({"staff": nous, "etat": lui, "coachs": [mou_], "releve_coachs": "2026-11-06T10:06:00"}, quand, 30, lambda n: ""))
    yield "30/12 : en U17, un coach plus fort aujourd hui mais de moindre potentiel ne remplace pas (Gafarov contre Robertson)", "Jeune Etroit" not in r17
    vrai = {**_coach("Jeune Large", 16, age=40, rating=40, xp=0), "talents": fort, "skills": large}
    pauvre = [{**lui[0], "skills": etroit}]
    r18 = "\n".join(dh.lignes_coachs({"staff": nous, "etat": pauvre, "coachs": [vrai], "releve_coachs": "2026-11-06T10:06:00"}, quand, 30, lambda n: ""))
    yield "30/12 : en U17, un potentiel plus haut suffit, avec le potentiel dit", "Jeune Large" in r18 and "potentiel 50 contre 33" in r18
    pro = [{**_coach("Nous Fellner", 27), "team_level": "U21", "head_coach": False, "training_rating": 40}]
    fel = [{"eq": "U21", "nom": "Fellner", "age": 50, "note": 62, "xp": 3, "retraite": False, "interim": False, "poste": "f", "talents": {}, "skills": large}]
    mic = {**_coach("Vieux Michalak", 29, age=58, rating=61, xp=7, entrain=71), "ofp": 7, "skills": etroit}
    r21 = "\n".join(dh.lignes_coachs({"staff": pro, "etat": fel, "coachs": [mic], "releve_coachs": "2026-11-06T10:06:00"}, quand, 30, lambda n: ""))
    yield "30/12 : un gain aujourd hui ne remplace pas un coach qui peut encore monter plus haut (Michalak contre Fellner)", "Michalak" not in r21
    import aujourdhui_hockeynation as hn_
    yield "30/12 : joueur en route PRO vers U21, l entraînement des deux équipes attend", hn_.gel_entrainement({"en_mouvement": [("K J", "PRO", "U21")]}) == {"PRO", "U21"} and hn_.gel_entrainement({}) == set()
    yield "30/12 : un jeune sans talent de match ne remplace pas un coach qui en a", "Jeune Mou" not in u17
    yield "30/12 : sans jeune qui gagne, le titulaire reste", "à la place de Nous Trois" not in u17
    nul = {**u21, "coachs": [{**_coach("Pareil Fort", 17, age=40, xp=2, entrain=37), "ofp": 7, "bat": 7, "dfp": 1, "pp": 1, "pk": 1}]}
    yield "30/12 : jamais un coach à gain nul ou négatif", "Pareil Fort" not in "\n".join(dh.lignes_coachs(nul, quand, 30, lambda n: ""))
    ailleurs = {**jeune_ok, "offres_coachs": [{"nom": "Complet", "poste": "autre"}]}
    yield "29/12 : un coach déjà offert sur un poste n est pas reproposé sur un autre (Boatwright)", "Jeune Complet" not in "\n".join(dh.lignes_coachs(ailleurs, quand, 30, lambda n: ""))
    vieux = dh.lignes(_entree_decisions(releve_agents="2026-11-04T12:00:00", releve_coachs=None), 3000000, quand, 13)
    yield "point 4 : relevé trop vieux ou absent = « non regardé », sans nom", \
        len(vieux) == 2 and all("non regardé" in x for x in vieux) and not any("Chef" in x or "Marché" in x for x in vieux)
    yield "point 4 : fenêtre fermée après le jour 35", "fenêtre fermée" in dh.lignes(_entree_decisions(), 1, quand, 36)[0]
    yield "point 4 : offre déclarée = redite comme faite", "offre déjà déclarée faite" in dh.lignes(_entree_decisions(), 1, quand, 13, ["- offre à Grand Chef"])[0]
    q = plan(charger_frais(), fait=[])["que_faire"]
    yield "point 4 : sans lecture, « non regardé », jamais « aucune »", "non regardé" in q and "Décisions : aucune" not in q
    d = charger_frais()
    d["decisions"] = ls
    q = plan(d, fait=[])["que_faire"]
    yield "point 4 : accord demandé, aucun échange proposé", "aucune offre n'est faite sans ton accord" in q and "échange" not in "\n".join(ls).lower()


def negociations_28_12():
    """30/12 (utilisateur) : « ça fait la 10e fois », « tu n'as pas besoin de me donner les chiffres » ; remplace la question de chaque jour du 28/12."""
    dh, quand = hn.dh, dt.datetime(2026, 11, 6, 18)
    n = lambda nom, statut, salaire=None, ans=None: {"releve": "2026-11-06T17:00:00", "nom": nom, "statut": statut, "salaire": salaire, "ans": ans}  # noqa: E731
    negos = [n("Conte", "waiting_for_gm", 4420000, 7), n("Noke", "waiting_for_agent", 4460000, 5), n("Burns", None)]
    ls = [x for x in dh.lignes(_entree_decisions(negos=negos), 3000000, quand, 13) if "Négociations" in x]
    yield "négociations : les noms seulement, jamais un montant", ls == ["Négociations, à toi de répondre : Conte (relevé du 06/11 17:00)", "Négociations, l'agent réfléchit : Noke (relevé du 06/11 17:00)"]
    demain = dh.lignes(_entree_decisions(negos=negos), 3000000, quand + dt.timedelta(days=1), 14) + dh.lignes(_entree_decisions(negos=[]), 3000000, quand, 13)
    yield "négociations : relevé de la veille ou jamais relevé, aucune question ni export", not any("Négociations" in x or "Contract talks" in x for x in demain)
    yield "négociations : plus dites après le jour 35", not any("Négociations" in x for x in dh.lignes(_entree_decisions(negos=negos), 3000000, quand, 36))


def rendu_28_12():
    """28/12 (utilisateur) : « Affiche le que-faire tel quel, avec les liens, sans le réécrire » : le plan porte tout ce qu'il faut."""
    import test_fiche_tactique_hockeynation as tf
    r = tf.roster()
    fiche = tf.fiche_pro(r, tf.export(r, {("L1", "C"): "p3", ("L4", "C"): "p0"}), {"matchs_joues": 0})
    d = modifier(charger_frais(), "jeux", lambda l: l.__setitem__(
        slice(None), [x for x in l if x["equipe"] != "PRO" or x["my_result"]] + [match_a_venir("PRO", "2026-11-12T17:15:00", "Ours")]))
    d = ajoute_divers(d, "case", {"controle": "vide"})
    d["fiches"] = {"PRO": fiche}
    d["pages"] = {"PRO": {"url": "https://claude.ai/artifact/abc", "titre": "Lineup PRO 12/11", "empreinte": hn.ft.empreinte(fiche)}}
    q = plan(d, fait=[])["que_faire"]
    yield "point 5 : lien de la page et de la fiche dans le plan", \
        "[Lineup PRO 12/11](https://claude.ai/artifact/abc)" in q and "-tactique-pro.md](https://github.com/" in q
    yield "point 5 : chaque case à changer est dans le plan (sort, entre, gain)", \
        "| Case | Sort | Entre | Gain |" in q and "| L1 C | J 3 | J 0 | note +9, END +1 |" in q
    yield "point 5 : match visé et heure limite nommés", "### PRO contre Ours, 12/11 17:15 — avant 12/11 16:15" in q
    yield "point 5 : plus rien à finir à la main", "à venir : je la génère" not in q
    d["pages"]["PRO"]["empreinte"] = "autre"
    yield "point 5 : une page d'une autre fiche n'est pas citée", "claude.ai/artifact" not in plan(d, fait=[])["que_faire"]
    skill = (hn.RACINE / ".claude/skills/hockeynation-aujourdhui/SKILL.md").read_text(encoding="utf-8")
    yield "point 5 : la consigne « tel quel » est dans le skill", "Le que-faire se rend tel quel" in skill


def nouvelle_saison():
    """27/12 (utilisateur : « c'est une nouvelle saison, tu devrais me demander tous les effectifs ») : au jour 1, le plan
    disait « aucun export » et donnait l'entraînement sur les effectifs de la saison d'avant (aucun match PRO proche)."""
    def base(day1, releves):
        def jour1(lst):
            for x in lst:
                if x["k"] == "today":
                    v = x["v"] if isinstance(x["v"], dict) else json.loads(x["v"])
                    x["v"] = json.dumps({**v, "day1": day1}, ensure_ascii=False)
        d = modifier(modifier(charger_frais(), "divers", jour1), "divers", lambda l: [x.update(v=json.dumps(
            {**(x["v"] if isinstance(x["v"], dict) else json.loads(x["v"])), "dernier_paris": "2026-11-05T16:19:22"}, ensure_ascii=False))
            for x in l if x["k"] == "export" and "Scouting staff" in str(x["v"])])  # le jeu d'essai l'a relevé le jour même
        d = modifier(d, "jeux", lambda l: l.__setitem__(slice(None), [x for x in l if x["equipe"] != "PRO" or x["my_result"]]))
        d["plan"] = (["team_level", "ordre", "joueur", "competence", "coach"],
                     [("U21", 1, "J1", "SKA", "Coach"), ("U21", 2, "J2", "SKA", "Coach")])
        d = ajoute_divers(d, "saisi_ordre", {"team_level": "U21", "noms": ["J2", "J1"], "releve": "2026-11-05T14:54:00"})
        for eq, r in releves.items():
            d = ajoute_divers(d, "roster_equipe", {"team_level": eq, "dernier_paris": r})
        return ajoute_divers(d, "agents_libres", {"dernier_paris": releves["U17"]})
    vieux, neuf, club = "2026-11-05T15:00:00", "2026-11-06T10:00:00", ("PRO", "FRM", "U21", "U17")
    p = plan(base("2026-11-06", dict.fromkeys(club, vieux)), fait=[])
    yield "nouvelle saison : les 4 effectifs d'avant le jour 1 sont demandés, sans match PRO proche", \
        {f"Roster {eq}" for eq in club} <= set(p["a_faire"])
    yield "nouvelle saison : coachs, scouts, finances et agents libres demandés", \
        {"Coaching staff", "Scouting staff", "Club finances", "Free Agent Center"} <= set(p["a_faire"])
    yield "nouvelle saison : aucun entraînement sur un effectif de la saison d'avant", \
        "| J1 |" not in p["que_faire"] and "Entraînement U21 : après l'export Roster U21" in p["que_faire"]
    p = plan(base("2026-11-06", {"PRO": neuf, "FRM": vieux, "U21": neuf, "U17": neuf}), fait=[])
    yield "nouvelle saison : seul l'effectif pas réexporté reste demandé", \
        [f for f in p["a_faire"] if f.startswith("Roster ")] == ["Roster FRM"]
    yield "nouvelle saison : effectif réexporté = entraînement rendu", "| 🔁 1 | J1 | rang 2 |" in p["que_faire"]
    p = plan(base("2026-10-25", dict.fromkeys(club, vieux)), fait=[])
    yield "en cours de saison : effectifs relevés après le jour 1 = rien de plus", \
        not any(f.startswith("Roster") or f == "Free Agent Center" for f in p["a_faire"])


def scouting_nouvelle_saison():
    """28/12 (utilisateur : « quid du scouting, tu m'as rien demandé, c'est ultra important ») : au jour 2, le plan disait les 6 scouts « en
    mission » (missions de la saison passée) et ne demandait pas la nouvelle classe de draft."""
    def base(day1, classe, mission):
        def change(lst):
            for x in lst:
                v = x["v"] if isinstance(x["v"], dict) else json.loads(x["v"])
                if x["k"] == "today":
                    x["v"] = json.dumps({**v, "day1": day1}, ensure_ascii=False)
                if x["k"] == "export" and v.get("ecran") in ("Draft class", "Scouting budget"):
                    x["v"] = json.dumps({**v, "dernier_paris": classe}, ensure_ascii=False)
        d = modifier(charger_frais(), "divers", change)
        d = modifier(d, "divers", lambda l: l.__setitem__(slice(None), [x for x in l if x["k"] != "mission"]))
        if not [x for x in hn.divers(d, "export") if x["ecran"] == "Draft class"]:
            d = ajoute_divers(d, "export", {"ecran": "Draft class", "dernier_paris": classe, "age_h": 1, "statut": "x"})
        d = ajoute_divers(d, "roster_equipe", {"team_level": "PRO", "dernier_paris": "2026-11-06T10:00:00"})
        d["scouts"] = (["scout", "nb_total"], [["A", 1]])
        d["cibles"] = (["scout", "categorie", "rang", "joueur", "poste", "nation", "rapports"], [("A", "B poste", 1, "Un", "C", "Norway", 0)])
        return ajoute_divers(d, "mission", {"scout": "A", "day": mission})
    p = plan(base("2026-11-05", "2026-11-01T10:00:00", "2026-11-03"), fait=[])
    yield "scouting : une mission de la saison passée n'occupe plus le scout", "En mission, rien à placer" not in p["que_faire"]
    yield "scouting : la nouvelle classe de draft et le budget sont demandés", {"Draft class", "Scouting budget"} <= set(p["a_faire"])
    yield "scouting : date de la première mission (jour 4) dite, aucune cible de l'ancienne classe", \
        "première mission le 08/11 (jour 4)" in p["que_faire"] and "n° 1 Un" not in p["que_faire"] and "première mission le 08/11" in p["temps1"]
    p = plan(base("2026-10-30", "2026-10-25T10:00:00", "2026-10-20"), fait=[])
    yield "scouting : après le jour 4 sans classe = chaque jour perdu", "missions ouvertes depuis le 02/11 : chaque jour sans mission est perdu" in p["que_faire"]
    p = plan(base("2026-11-05", "2026-11-06T10:00:00", "2026-11-03"), fait=[])
    yield "scouting : classe exportée = une cible par scout", "n° 1 Un" in p["que_faire"] and "Draft class" not in p["a_faire"]


def fiche_de_saison():
    """28/12 (utilisateur : « en début de saison tu dois me faire une fiche avec les couleurs, et des projections N+1, N+2, N+3 »)."""
    import tempfile
    def base(day1):
        def change(lst):
            for x in lst:
                if x["k"] == "today":
                    v = x["v"] if isinstance(x["v"], dict) else json.loads(x["v"])
                    x["v"] = json.dumps({**v, "day1": day1}, ensure_ascii=False)
        return modifier(charger_frais(), "divers", change)
    jour = dt.date(2026, 11, 6)
    with tempfile.TemporaryDirectory() as d:
        yield "fiche de saison : due au début de la saison", "à venir, je la génère" in hn.fiche_saison(base("2026-11-05"), jour, d)
        (Path(d) / "2026-11-01-projection-s27.md").write_text("x", encoding="utf-8")
        yield "fiche de saison : celle de la saison passée ne compte pas", "à venir" in hn.fiche_saison(base("2026-11-05"), jour, d)
        (Path(d) / "2026-11-06-projection-s28.md").write_text("x", encoding="utf-8")
        yield "fiche de saison : lien dès qu'elle est écrite", "2026-11-06-projection-s28.md)" in hn.fiche_saison(base("2026-11-05"), jour, d)
        yield "fiche de saison : plus de ligne après le jour 35", hn.fiche_saison(base("2026-10-01"), jour, d) is None
    yield "fiche de saison : la ligne est dans le que-faire", "Fiche de saison" in plan(base("2026-11-05"), fait=[])["que_faire"]
    def due(day1, releve, fiches=(), le=jour):
        d = modifier(base(day1), "divers", lambda l: l.__setitem__(slice(None), [x for x in l if x["k"] != "roster_equipe"]))
        d = modifier(d, "divers", lambda l: [x.update(v=json.dumps({**(x["v"] if isinstance(x["v"], dict) else json.loads(x["v"])), "season": 28}, ensure_ascii=False)) for x in l if x["k"] == "today"])
        for eq in ("PRO", "FRM", "U21", "U17"):
            d = ajoute_divers(d, "roster_equipe", {"team_level": eq, "dernier_paris": releve})
        with tempfile.TemporaryDirectory() as t:
            for nom, texte in fiches:
                (Path(t) / nom).write_text(texte, encoding="utf-8")
            return hn.fiche_saison_due(d, le, t)
    en_base, neuf = hn.projection.EN_BASE + " le 06/11/2026.", "2026-11-05T21:00:00"
    yield "fiche de saison : écrite par le plan dès que les 4 Roster sont en base", due("2026-11-05", neuf) == 28
    yield "fiche de saison : Roster de la saison passée = on attend", due("2026-11-05", "2026-11-04T21:00:00") is None
    yield "fiche de saison : faite d'après une vieille liste = refaite depuis la base", due("2026-11-05", neuf, [("2026-11-05-projection-s28.md", "liste")]) == 28
    yield "fiche de saison : lue en base il y a moins de 7 jours = gardée, ensuite refaite", due("2026-11-05", neuf, [("2026-11-06-projection-s28.md", en_base)]) is None \
        and due("2026-11-05", neuf, [("2026-11-06-projection-s28.md", en_base)], dt.date(2026, 11, 13)) == 28
    yield "fiche de saison : plus rien après le jour 35", due("2026-10-01", neuf) is None


def match_a_venir(eq, quand, contre):
    return {"game_id": f"futur-{eq}", "equipe": eq, "game_type": "League", "scheduled_at": quand, "my_result": None,
            "home": "Nous", "away": contre, "home_is_mine": True, "detail": False, "status": "scheduled", "passe": False,
            "modifiable": True}


@contextlib.contextmanager
def nations(ouvert):
    """30/12 : interrupteur `nations.ouvert` de hockeynation.yaml, fixé pour l'essai."""
    garde, regles = hn.ee.reglages, hn.ee.reglages()
    hn.ee.reglages = lambda: {**regles, "nations": {**regles["nations"], "ouvert": ouvert}}
    try:
        yield
    finally:
        hn.ee.reglages = garde


ROUTE = hn.ds.ROUTES
RELEVES_30_12 = {ROUTE["News du club"]: "2026-12-29T11:27:00", ROUTE["Coach Center"]: "2026-12-29T13:21:00", ROUTE["Contract talks"]: "2026-12-29T11:29:00",
                 ROUTE["Salary cap"]: "2026-12-28T22:23:00", ROUTE["Roster"]: "2026-12-29T11:29:00", ROUTE["Free Agent Center"]: "2026-12-28T22:54:00",
                 hn.ds.RECHERCHE: "2026-12-29T13:17:00"}


def saison_28(jour_saison, releves, ouverts=None, jeux=(), hors_club=None):
    """Données d'un passage de 00:11 au jour voulu de la saison 28 ; {route: date} relevé, matchs, Roster hors club ({équipe: date ou None})."""
    d = modifier(charger_frais(), "jeux", lambda l: l.__setitem__(slice(None), list(jeux)))
    d = modifier(d, "divers", lambda l: [x.update(v=json.dumps({**(x["v"] if isinstance(x["v"], dict) else json.loads(x["v"])), "season_day": jour_saison, "day1": "2026-12-27",
                                                                "next_event": "frenzy" if jour_saison < 5 else "autre", "next_event_paris": "2026-12-29T21:00:00" if jour_saison < 5 else "2027-02-27T18:00:00"},
                                                               ensure_ascii=False)) for x in l if x["k"] == "today"])
    for route, quand in releves.items():
        d = ajoute_divers(d, "releve", {"route": route, "dernier": quand})
    ids = {e: i for i, e in hn.me.EQUIPES_ID.items()}
    for eq, quand in ({"ISL": "2026-11-30T10:00:00", "ISL21": "2026-11-30T10:00:00", "HUA": "2026-12-09T10:00:00"} if hors_club is None else hors_club).items():
        d = ajoute_divers(d, "roster_hors_club", {"team_id": ids[eq], "dernier_paris": quand})
    jour = dt.date(2026, 12, 27) + dt.timedelta(days=jour_saison - 1)
    d["maintenant"], d["ouverts"] = dt.datetime.combine(jour, dt.time(0, 11)), ouverts or {}
    return d, jour


def exports_de(d, jour):
    """(écrans à exporter, lignes du tableau, plan) du passage."""
    p = hn.plan_du_jour(d, jour, [], "", jour - dt.timedelta(days=2))
    return p["a_faire"], [l for l in p["que_faire"].split("## À saisir")[0].splitlines() if l.startswith("| ")][1:], p


def exports_30_12():
    """L'interrupteur des nations est fixé pour l'essai : ces cas tiennent aussi le jour où il sera ouvert."""
    with nations(False):
        yield from _exports_30_12()


def _exports_30_12():
    """30/12 (utilisateur) : relecture de la liste sortie à 00:11 ; tout vient du code, plus rien n'est ajouté à la main."""
    huaraz = [match_a_venir("HUA", "2026-12-30T17:00:00", "Eclipse")]
    pro = lambda quand: match_a_venir("PRO", quand, "Ours")  # noqa: E731
    toujours, ouverts = ["News du club", "Coach Center", "Contract talks, puis Salary cap", "Roster"], {
        "coachs": "4 refus : coachs libres à revoir", "reponses": ["Antonio Conte"], "agents_libres": True}
    d, jour = saison_28(4, RELEVES_30_12, ouverts, huaraz + [pro("2027-01-03T17:15:00")])
    faire, table_, p = exports_de(d, jour)
    yield "30/12 : les cinq lignes, ni Islande ni Huaraz", faire == toujours + ["Free Agent Center"]
    yield "30/12 : Coach Center et Contract talks disent pourquoi aujourd'hui", "| Coach Center | 4 refus : coachs libres à revoir |" in p["que_faire"] \
        and "| Contract talks, puis Salary cap | Conte : réponse à ton offre |" in p["que_faire"]
    yield "30/12 : aucune échéance de la veille, chaque ligne avec son dernier relevé", "20:00" not in "\n".join(table_) and all(re.search(r"\| \d\d/12 \d\d:\d\d \|$", l) for l in table_)
    yield "30/12 : la liste de demain suit les mêmes règles, sans refus ni réponse supposés", "À exporter pour demain : News du club (après 09:00) ; Roster ; Salary cap\n" in p["que_faire"]
    faits = {r: "2026-12-30T09:30:00" for r in RELEVES_30_12}
    d, jour = saison_28(5, faits, ouverts, huaraz)
    yield "31/12 : Free Agent Center n'est plus demandé", exports_de(d, jour)[0] == toujours
    d, jour = saison_28(5, faits, {"coachs": None, "reponses": [], "agents_libres": False}, huaraz)
    yield "31/12, ni refus, ni réponse, ni offre qui attend : News du club seulement", exports_de(d, jour)[0] == ["News du club"]
    faits = {r: "2027-02-03T09:30:00" for r in RELEVES_30_12}
    vieillis = lambda d: modifier(modifier(d, "divers", vieillir("Roster", 200)), "divers", vieillir("Lineups PRO", 200))  # noqa: E731
    d, jour = saison_28(40, faits, jeux=[pro("2027-02-08T17:15:00")])
    yield "jour 40 sans match PRO proche : News du club seulement, même avec un vieux Roster", exports_de(vieillis(d), jour)[0] == ["News du club"]
    d, jour = saison_28(40, faits, jeux=[pro("2027-02-04T20:00:00")])
    faire, _, p = exports_de(vieillis(d), jour)
    yield "jour 40 avec un match PRO : la porte de fraîcheur demande Roster et Lineups PRO", sorted(faire) == ["Lineups PRO", "News du club", "Roster"] and "Étape 0" in p["que_faire"]
    d, jour = saison_28(40, faits, jeux=[pro("2027-02-04T20:00:00")])
    yield "jour 40 avec un match PRO, Roster et Lineups frais : rien de plus", exports_de(d, jour)[0] == ["News du club"]

    # nations : rien tant que l'utilisateur n'a pas dit que leurs coachs sont choisis
    passe = lambda eq: {**match_a_venir(eq, "2026-12-29T18:00:00", "Suède"), "passe": True, "modifiable": False}  # noqa: E731
    joue = lambda eq: {**match_a_venir(eq, "2026-12-28T18:00:00", "Suède"), "game_id": f"joue-{eq}", "my_result": "L", "status": "ended", "passe": True}  # noqa: E731
    isl = [x for eq in ("ISL", "ISL21") for x in (joue(eq), passe(eq), match_a_venir(eq, "2026-12-30T20:00:00", "Suède"))]
    for ouvert in (False, True):
        with nations(ouvert):
            faire, _, p = exports_de(*saison_28(4, RELEVES_30_12, jeux=huaraz + isl))
        voulu = [x for x in faire if "Islande" in x]
        if ouvert:
            yield "nations ouvertes : page du dernier match et effectif demandés, le programme non (un match à venir est connu)", len(voulu) == 4 and "Roster Islande" in voulu and "contre Suède, 20:00" in p["que_faire"]
        else:
            yield "nations en attente : aucun export pour l'Islande ni l'Islande U21", voulu == []
            yield "nations en attente : ni fiche, ni saisie, ni heure limite", "contre Suède, 20:00" not in p["que_faire"] and not {"ISL", "ISL21"} & set(p["a_generer"]) \
                and "Islande : match à" not in p["temps1"] and "coachs des nations pas encore choisis" in p["temps1"]
            yield "nations en attente : Huaraz garde sa fiche et son heure limite", ("HUA" in p["a_generer"] or "-tactique-huaraz-lamas.md" in p["temps1"]) and "Huaraz Lamas : match à 17:00" in p["temps1"]
    yield "interrupteur livré fermé (30/12) : il s'ouvre quand l'utilisateur le dit", hn.ee.reglages()["nations"]["ouvert"] in (True, False) and "depuis" in hn.ee.reglages()["nations"]

    # Roster de Huaraz : une fois tous les 30 jours, et seulement s'il lui reste un match
    vieux = {"HUA": "2026-11-29T10:00:00"}
    faire, table_, _ = exports_de(*saison_28(4, RELEVES_30_12, jeux=huaraz, hors_club=vieux))
    yield "Roster Huaraz de 31 jours : demandé par le code, avec son relevé", faire[-1] == "Roster Huaraz Lamas" and \
        table_[-1] == "| Roster Huaraz Lamas | effectif de 30 jours ou plus | aujourd'hui | 29/11 10:00 |"
    yield "tournoi fini pour Huaraz : son Roster n'est plus demandé", "Roster Huaraz Lamas" not in exports_de(*saison_28(4, RELEVES_30_12, hors_club=vieux))[0]
    yield "Roster Huaraz jamais vu en base : demandé ; pas lu : non", "Roster Huaraz Lamas" in exports_de(*saison_28(4, RELEVES_30_12, jeux=huaraz, hors_club={"HUA": None}))[0] and \
        "Roster Huaraz Lamas" not in exports_de(*saison_28(4, RELEVES_30_12, jeux=huaraz, hors_club={}))[0]
    d, jour = saison_28(4, RELEVES_30_12, jeux=huaraz)
    d["echanges_exports"] = ["page de joueur de Sveinbjörnsson (Louisville)"]
    yield "joueur demandé en échange jamais vu : sa page est dans la liste", exports_de(d, jour)[1][-1].startswith("| Page de joueur de Sveinbjörnsson (Louisville) | joueur demandé en échange | aujourd'hui |")

    # décisions : une page qu'on ne demande plus ne sort pas « trop vieille »
    dh, fin = hn.dh, hn.ds.frenzy({"season_day": 4, "day1": "2026-12-27"})
    nuit, coach = dt.datetime(2026, 12, 30, 0, 11), {"name": "Nos Coach", "age": 50, "xp": 5, "rating": 60, "training_rating": 40, "ofp": 9, "dfp": 9, "bat": 9, "pp": 9, "pk": 9}
    staff = [{**coach, "team_level": eq, "head_coach": h} for eq, h in (("PRO", True), ("PRO", False), ("FRM", False), ("U21", False), ("U17", False))]
    faible = {**coach, "name": "Libre Faible", "age": 40, "xp": 1, "ofp": 7, "dfp": 7, "training_rating": 20}
    e = {"roster": {"players": []}, "en_route": [], "etat": [], "offres_coachs": [], "agents": [], "coachs": [faible], "staff": staff, "negos": [],
         "releve_agents": "2026-12-29T13:17:00", "releve_coachs": "2026-12-27T13:21:00"}
    refus = [{"nom": n, "role": r, "quand": "2026-12-29T18:00:00"} for n, r in (("Simo Kangassalo", "Head coach"), ("Edward Rask", "Assistant"), ("Dennis Black", "Joueur"))]
    semaine, offert = nuit + dt.timedelta(days=8), {"offres_coachs": [{"nom": "Rask", "poste": "p"}]}
    interim = {"etat": [{"eq": "PRO", "nom": "Coach", "interim": True, "poste": "p"}]}
    yield "coachs : une offre sans réponse ne demande rien, la réponse sera dans les News", all(dh.coachs_a_revoir({**e, **x}, nuit) is None for x in ({}, offert, interim))
    yield "coachs : un refus depuis le relevé = de nouveaux coachs à choisir, et la raison le dit", dh.coachs_a_revoir(e, nuit, refus) == "2 refus : coachs libres à revoir"
    yield "coachs : refus d'avant le relevé de la page, déjà pris en compte", dh.coachs_a_revoir({**e, "releve_coachs": "2026-12-29T19:00:00"}, nuit, refus) is None
    yield "coachs : page jamais relevée cette saison, demandée une fois", dh.coachs_a_revoir({**e, "releve_coachs": None}, nuit) == "coachs libres à choisir" \
        == dh.coachs_a_revoir(e, nuit, (), dt.date(2026, 12, 28))
    yield "coachs : intérimaire en poste, une fois par semaine, jamais pendant qu'une offre attend", "plus d'une semaine" in dh.coachs_a_revoir({**e, **interim}, semaine) \
        and dh.coachs_a_revoir({**e, **interim, **offert}, semaine) is None and dh.coachs_a_revoir(e, semaine) is None
    kang = {**coach, "name": "Simo Kangassalo", "ofp": 15, "dfp": 15, "rating": 75}
    propose = lambda **x: "\n".join(dh.lignes({**e, "coachs": [kang], "releve_coachs": "2026-12-29T13:21:00", **x}, 1, nuit, 4, fin=fin))  # noqa: E731
    yield "coachs : celui qui a refusé n'est ni reproposé ni « offre faite »", "Kangassalo" in propose() and "Kangassalo" not in propose(refuses=["Simo Kangassalo"])
    t = "\n".join(dh.lignes(e, 1, nuit, 4, fin=fin))
    yield "coachs réglés : « aucun meilleur », jamais « relevé trop vieux »", "Coachs, aucun meilleur" in t and "Coachs : non regardé" not in t
    yield "agents libres relevés avant la fin de la Frenzy : aucun nom proposé", "Agents libres : non regardé, relevé du 29/12 13:17 d'avant la fin de la Frenzy" in t
    t = "\n".join(dh.lignes({**e, "releve_agents": "2026-12-30T09:30:00"}, 1, dt.datetime(2027, 1, 4, 0, 11), 9, fin=fin))
    yield "agents libres relevés une fois par semaine : le relevé vaut la semaine", "Agents libres : aucun renfort" in t


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    echecs = total = 0
    for groupe in (h1, h2, h3, h4, h5, h6, h7, depuis_passage, porte_fraicheur, xg_absent, news, ua_cup, numeros_frm, source_unique,
                   heure_de_paris, que_faire, matchs_programme, blocs_jamais_vides, numeros_par_competition, cible_suivante,
                   regles_26_12, forme_basketvibe, nouvelle_saison, scouting_nouvelle_saison, fiche_de_saison, decisions_28_12, negociations_28_12, rendu_28_12, exports_30_12):
        for nom, ok in groupe():
            total += 1
            echecs += not ok
            print(("OK " if ok else "ECHEC "), nom)
    print(f"{total - echecs}/{total}")
    sys.exit(1 if echecs else 0)

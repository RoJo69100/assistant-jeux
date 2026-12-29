"""Test de pipelines/fiche_tactique_hockeynation.py sur un roster d'essai (sans connexion à la base).

Lancer : python -I pipelines/test_fiche_tactique_hockeynation.py   (code 1 si un cas se trompe)
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_html_hockeynation as fh  # noqa: E402
import fiche_tactique_hockeynation as ft  # noqa: E402


def joueur(i, postes, note, end=6, **comp):
    base = {"END": end, "SKA": 5, "PWR": 5, "SHO": 5, "PAS": 5, "DEF": 5, "CHK": 5, "DSC": 5, "FOF": 5}
    base.update(comp)
    return {"id": f"p{i}", "firstname": "J", "lastname": str(i), "positions": postes, "rating": note,
            "skills": [{"id": k, "lvl": v} for k, v in base.items()], "specialSkills": []}


def roster():
    pl, i = [], 0
    for poste, n in (("C", 4), ("LW", 4), ("RW", 4), ("LD", 3), ("RD", 3)):
        for k in range(n):
            pl.append(joueur(i, [poste], 70 - 3 * k, end=8 - k))
            i += 1
    pl[0]["skills"] = [{"id": "END", "lvl": 6}, {"id": "DEF", "lvl": 10}, {"id": "CHK", "lvl": 10}, {"id": "SKA", "lvl": 10}, {"id": "PWR", "lvl": 10}]
    pl[1]["skills"] = [{"id": "END", "lvl": 2}, {"id": "DEF", "lvl": 10}, {"id": "CHK", "lvl": 10}, {"id": "SKA", "lvl": 10}, {"id": "PWR", "lvl": 10}]
    pl.append({**joueur(98, ["G"], 75, end=8), "goalie": True})
    pl.append({**joueur(99, ["G"], 65, end=8), "goalie": True})
    pl.append({**joueur(97, ["C"], 30), "amateur": True})
    return {"players": pl}


def cas():
    js = ft.joueurs_de(roster())
    ideal = ft.composer(js)
    noms = {k: v["nom"] for k, v in ideal.items()}
    yield "gardien titulaire = meilleure note", noms[("G", "SG")] == "J 98"
    yield "chaque joueur de ligne est à un poste listé", all(p in v["postes"] for (l, p), v in ideal.items() if l in ("L1", "L2", "L3", "L4"))
    yield "aucun joueur deux fois dans les lignes", len({v["id"] for (l, _), v in ideal.items() if l in ("L1", "L2", "L3", "L4")}) == \
        len([1 for (l, _) in ideal if l in ("L1", "L2", "L3", "L4")])
    yield "l'amateur ne joue pas quand un joueur noté existe", "J 97" not in {v["nom"] for (l, _), v in ideal.items() if l.startswith("L")}
    for type_, unites in (("PP", ("PP1", "PP2")), ("PK4", ("PK4-1", "PK4-2")), ("PK3", ("PK3-1", "PK3-2")), ("4V4", ("4V4-1", "4V4-2"))):
        ids = [v["id"] for (u, _), v in ideal.items() if u in unites]
        yield f"{type_} : un joueur une seule fois par type", len(ids) == len(set(ids))
    yield "infériorité : le meilleur DEF+CHK+SKA+PWR des avants en PK4-1", noms[("PK4-1", "FW1")] == "J 0"
    yield "endurance : un joueur à END 2 tient au plus une unité spéciale", sum(1 for (u, _), v in ideal.items() if u[:2] in ("PP", "PK", "4V") and v["nom"] == "J 1") <= 1
    # à valeur égale, le joueur en place garde la case
    js2 = [j for j in js]
    en_place = {("PK4-1", "RD"): "J 16"}
    i2 = ft.composer(js2, en_place)
    yield "égalité : le joueur déjà en place reste", i2[("PK4-1", "RD")]["nom"] in ("J 16", "J 15") and \
        (ft.valeur(i2[("PK4-1", "RD")], "PK") > ft.valeur(next(j for j in js2 if j["nom"] == "J 16"), "PK") or i2[("PK4-1", "RD")]["nom"] == "J 16")
    # 30/11 : une case gardée (fige) compte comme prise ; Burns gardé en 4V4-1 LD revenait en 4V4-2 LD
    fige = {("4V4-1", "LD"): "J 12"}
    i3 = ft.composer(js, {("4V4-1", "LD"): "J 12"}, fige)
    for type_, unites in (("PP", ("PP1", "PP2")), ("PK4", ("PK4-1", "PK4-2")), ("PK3", ("PK3-1", "PK3-2")), ("4V4", ("4V4-1", "4V4-2"))):
        ids = [v["id"] for (u, _), v in i3.items() if u in unites]
        yield f"case gardée : {type_}, un joueur une seule fois par type", len(ids) == len(set(ids))
    # 30/11 : deux avants à valeur égale déjà dans l'unité ne s'échangent pas FW1 / FW2 (Flink et de Bruin en PK4-2)
    a, b = ideal[("PK4-2", "FW1")]["nom"], ideal[("PK4-2", "FW2")]["nom"]
    js4 = [dict(j) for j in js]
    ref = dict(next(x for x in js4 if x["nom"] == a)["comp"])
    for j in js4:
        if j["nom"] in (a, b):
            j["comp"] = dict(ref)
    i4 = ft.composer(js4, {("PK4-2", "FW1"): b, ("PK4-2", "FW2"): a})
    yield "égalité FW1 / FW2 : chaque joueur garde sa case", i4[("PK4-2", "FW1")]["nom"] == b and i4[("PK4-2", "FW2")]["nom"] == a
    corps = {"teams":[{"id": "a", "city": "A", "nickname": "x"}, {"id": "b", "city": "B", "nickname": "y"}],
             "groups": [{"title": "East", "standing": {"entries": [
                 {"id": f"t{k}", "pos": k + 1, "pts": 40 - 2 * k, "gp": 21, "won": 1, "lost": 1, "ot": 0} for k in range(4)] + [
                 {"id": "moi", "pos": 5, "pts": 33, "gp": 21, "won": 9, "lost": 7, "ot": 5}]}}]}
    t = ft.en_tete_classement(corps, "2026-11-25T12:00:00+00:00", "moi")
    yield "classement : rang, points, matchs restants", "5e de la conférence East, 33 points" in t and "9 restants" in t
    yield "classement : écart à la 4e place", "1 point(s) derrière la 4e place" in t
    cal = [[{"status": "upcoming", "scheduledAt": "2026-11-25T22:30:00.000000Z", "type": "League",
             "teams": {"home": {"id": "x", "city": "Forest Hills", "nickname": "Rangers"}, "away": {"id": ft.ID["PRO"]}}}]]
    nx = ft.prochain(cal, ft.ID["PRO"], dt.datetime(2026, 11, 25, 12, tzinfo=dt.timezone.utc))
    yield "prochain match lu, adversaire nommé", nx and nx[1] == "Forest Hills Rangers"
    txt, _, _ = ft.fiche("HUA", roster(), None, None, [], dt.datetime(2026, 11, 25, 12, tzinfo=dt.timezone.utc), "2026-11-25")
    yield "sans Lineups : dit en tête et nomme la page à exporter", "Lineups absent ou vide" in txt and "Exporte l'onglet Lineups" in txt
    yield "fiche : colonnes demandées", "| poste | dans le jeu aujourd'hui | à saisir | raison en une phrase | confiance |" in txt
    etude = {"jour": "2026-11-30", "verdicts": {"pullGoalie2": {"valeur": 0, "confiance": "moyenne", "raison": "retirer ne rapporte rien : X"},
                                                "pullGoalie1": {"valeur": None, "confiance": "faible", "raison": "indéterminé : Y"}}}
    t3, _, _ = ft.fiche("HUA", roster(), None, None, [], dt.datetime(2026, 11, 25, 12, tzinfo=dt.timezone.utc), "2026-11-25", etude=etude)
    yield "étude : verdict repris dans les réglages d'équipe", "| retrait du gardien à 2 buts | inconnu | jamais | étude des événements du 2026-11-30 : retirer ne rapporte rien : X | moyenne |" in t3
    yield "étude : sans verdict, la raison de l'étude est citée", "étude des événements du 2026-11-30 : indéterminé : Y" in t3
    yield "fiche : plus de « rendu figé » ni de lien", "figé" not in txt and "http" not in txt
    yield "fiche : toutes les sections", all(s in txt for s in ("Gardiens", "Ligne 1", "Ligne 4", "Jeu de puissance 2", "Infériorité 2",
                                                               "Infériorité à 3", "4 contre 4", "Gardien retiré", "Rôles", "Réglages d'équipe"))
    # 03/12 : expérience. À note égale, le joueur en place garde la case, puis le plus expérimenté la prend ; capitaine automatique.
    yield "xp : roster sans xp, XP inconnue dans la raison", "XP inconnue" in txt
    yield "xp : plus de ligne capitaine (choix automatique du jeu)", "capitaine" not in txt.lower()
    r = roster()
    r["players"] = [p for p in r["players"] if p["positions"] != ["C"] or p.get("amateur")]
    r["players"] += [{**joueur(200, ["C"], 70, end=8), "xp": 2}, {**joueur(201, ["C"], 70, end=8), "xp": 8}]
    js = ft.joueurs_de(r)
    yield "xp : à note égale le plus expérimenté prend la case", ft.composer(js)[("L1", "C")]["nom"] == "J 201"
    yield "xp : le joueur en place garde la case avant l'XP", ft.composer(js, {("L1", "C"): "J 200"})[("L1", "C")]["nom"] == "J 200"
    t4, _, _ = ft.fiche("HUA", r, None, None, [], dt.datetime(2026, 11, 25, 12, tzinfo=dt.timezone.utc), "2026-11-25")
    yield "xp : la raison cite l'XP", "XP 8" in t4



MAINTENANT = dt.datetime(2026, 12, 28, 9, tzinfo=dt.timezone.utc)


def export(r, change=None):
    """Export Lineups : la composition calculée sur le roster r, avec les cases de change {(ligne, poste): id}."""
    ideal = ft.composer(ft.joueurs_de(r), ensemble=True)
    lignes = {}
    for (li, p), j in ideal.items():
        lignes.setdefault(li, {})[p] = j["id"]
    for (li, p), i in (change or {}).items():
        lignes[li][p] = i
    return [{"id": "A", "lines": lignes, "gameplan": {}}]


def fiche_pro(r, lu, ref):
    return ft.fiche("PRO", r, lu, "2026-12-23T10:57:00+00:00", [], MAINTENANT, "2026-12-28", ref=ref)[0]


def recalcul_pro():
    """28/12 (utilisateur) : recalcul au début de saison et à chaque changement d'effectif, sinon la saisie du jeu est gardée."""
    r = roster()
    ids = [p["id"] for p in r["players"]]
    # saisie du jeu : L1 C et L4 C échangés, donc pas la meilleure lineup
    faux = export(r, {("L1", "C"): "p3", ("L4", "C"): "p0"})
    garde = fiche_pro(r, faux, {"matchs_joues": 5, "ids_dernier_match": ids})
    yield "point 1 : effectif inchangé en cours de saison = saisie du jeu gardée", ft.cases_changees(garde) == []
    yield "point 2 : rien ne change = la raison est dite", "Rien ne change : effectif inchangé depuis le dernier match de ligue" in ft.bilan(garde)
    debut = fiche_pro(r, faux, {"matchs_joues": 0, "ids_dernier_match": None})
    yield "point 1 : début de saison = lignes recalculées", {"L1 C", "L4 C"} <= {x[0] for x in ft.cases_changees(debut)}
    yield "point 1 : le motif du recalcul est dit", "début de saison" in ft.bilan(debut)
    arrive = fiche_pro(r, faux, {"matchs_joues": 5, "ids_dernier_match": ids[:-1]})
    yield "point 1 : un joueur arrivé depuis le dernier match = recalcul", ft.cases_changees(arrive) and "changement d'effectif" in ft.bilan(arrive)
    juste = fiche_pro(r, export(r), {"matchs_joues": 0, "ids_dernier_match": None})
    yield "point 2 : recalcul qui redonne la saisie = « le calcul redonne la lineup du jeu »", \
        ft.cases_changees(juste) == [] and "le calcul redonne la lineup du jeu" in ft.bilan(juste)

    # un joueur parti : le trou est comblé par le script, sans case « hors roster »
    sans = {"players": [p for p in r["players"] if p["id"] != "p12"] + [joueur(50, ["LD"], 40)]}
    parti = fiche_pro(sans, export(r), {"matchs_joues": 5, "ids_dernier_match": ids, "anciens": {"p12": "Jean Parti"}})
    yield "point 1 : le trou d'un joueur parti est comblé", "hors roster" not in parti.split("## ")[0] and \
        all("vide" not in v for v in ft.cases_fiche(parti).values()) and not any("parti" in v for v in ft.cases_fiche(parti).values())
    x = next(x for x in parti.splitlines() if x.startswith("| 🔁 L1 LD"))
    yield "point 2 : la case dit qui sort, qui entre et le gain", "case comblée, note 67 — sort Jean Parti (parti), entre J 13" in x
    x = next(x for x in debut.splitlines() if x.startswith("| 🔁 L1 C"))
    yield "point 2 : gain chiffré et case d'arrivée du sortant", "note +9, END +1 — sort J 3 (note 61, END 5, passe en L4 C), entre J 0 (note 70, END 6, vient de L4 C)" in x
    yield "point 2 : toute case changée porte un gain", all(g for *_, g in ft.cases_changees(debut) + ft.cases_changees(parti))

    # double poste : prendre le meilleur case par case vidait le 4e centre
    js = [joueur(1, ["C"], 60), joueur(2, ["C"], 59), joueur(3, ["C"], 58), joueur(4, ["RW", "C"], 90)] + \
        [joueur(10 + k, ["RW"], 50 - k) for k in range(4)] + [joueur(20 + k, ["LW"], 50) for k in range(4)]
    pl = ft.placer(ft.joueurs_de({"players": js}), {})
    yield "point 1 : un double poste comble le trou évitable", all((li, p) in pl for li in ("L1", "L2", "L3", "L4") for p in ("LW", "C", "RW"))
    js = [joueur(1, ["LW"], 73, end=4), joueur(2, ["LW"], 69, end=9), joueur(3, ["LW"], 50, end=9), joueur(4, ["LW"], 49, end=9)]
    pl = ft.placer(ft.joueurs_de({"players": js}), {})
    yield "point 1 : l'endurance compte (73 à END 4 laisse la ligne 1 à 69 à END 9)", pl[("L1", "LW")]["nom"] == "J 2"
    route = fiche_pro(r, export(r), {"matchs_joues": 0, "ids_dernier_match": None, "en_route": ["p0"]})
    yield "point 1 : un joueur renvoyé en U21 ne joue pas", "J 0" not in {v for v in ft.cases_fiche(route).values()}

    # point 3 : page publiée
    cal = [[{"status": "upcoming", "scheduledAt": "2027-01-03T16:15:00.000000Z", "type": "League",
             "teams": {"home": {"id": "x", "city": "Forest Hills", "nickname": "Rangers"}, "away": {"id": ft.ID["PRO"]}}}]]
    txt = ft.fiche("PRO", r, faux, "2026-12-23T10:57:00+00:00", cal, MAINTENANT, "2026-12-28", ref={"matchs_joues": 0})[0]
    html, n = fh.page(txt)
    yield "point 3 : page titrée par le match visé", "<title>Lineup PRO 03/01</title>" in html
    yield "point 3 : une ligne rouge par case à changer", n == html.count('<tr class="chg">') == len(ft.cases_changees(txt)) > 0
    yield "point 3 : l'empreinte change avec une case", ft.empreinte(txt) != ft.empreinte(garde) and ft.empreinte(txt) == ft.empreinte(txt + "\n## Annexe\nx")


def decision_utilisateur():
    ideal = ft.composer(ft.joueurs_de(roster()))
    swap = {f"{a} {p}": ideal[(b, p)]["id"] for a, b in (("L3", "L4"), ("L4", "L3")) for p in ("LW", "C", "RW")}
    v = ft.decidees({"cases": swap}, ideal)
    yield "décision : les attaquants L3 et L4 s échangent", all(v[("L3", p)] is ideal[("L4", p)] and v[("L4", p)] is ideal[("L3", p)] for p in ("LW", "C", "RW"))
    apres = {**ideal, **v}
    yield "décision : toujours la même après saisie, aucun doublon", ft.decidees({"cases": swap}, apres) == v and \
        len({j["id"] for (l, _), j in apres.items() if l.startswith("L")}) == sum(l.startswith("L") for l, _ in apres)
    yield "décision : un joueur décidé parti, elle ne s applique plus", ft.decidees({"cases": {**swap, "L3 C": "parti"}}, ideal) == {}
    yield "décision : aucune, rien ne change", ft.decidees(None, ideal) == {}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    jeux = list(cas()) + list(recalcul_pro()) + list(decision_utilisateur())
    echecs = 0
    for n, ok in jeux:
        echecs += not ok
        print("OK " if ok else "ECHEC ", n)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)

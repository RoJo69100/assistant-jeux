#!/usr/bin/env python
"""Étude du moteur Hardwood (29/12, « lance l'étude ») : ce que nos feuilles de match permettent de mesurer.

Usage : python -I pipelines/etude_me_hardwood.py [--sortie docs/etudes/AAAA-MM-JJ-hardwood-match-engine.md]

Lit la base, écrit un rapport. Ne décide rien : chaque chiffre porte son n. La partie « En clair » (30/12) est reprise telle quelle par le
que-faire : une ou deux phrases, sans numéro de réglage ni mot du code, et aucune consigne (c'est la fiche qui les donne).
"""
import argparse
import datetime as dt
import statistics
import sys
from collections import Counter
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import plan_commun  # noqa: E402
import tactique_hardwood as tactique  # noqa: E402

RACINE = ICI.parent
NOUS = "Eureka"
ZONES = (("rim", "cercle", 2), ("inside", "intérieur", 2), ("mid", "mi-distance", 2), ("three", "3 points", 3))
MINUTES = ((0, 20), (21, 28), (29, 32), (33, 60))
TIRS_MIN = 40   # choisi par Claude : sous ce volume l'adresse d'un joueur ne dit rien

_sql = plan_commun.sql_json
REQUETES = {
    "games": _sql("select game_id, game_type, game_date, opponent, is_home, my_result, my_margin, my_second_half, "
                  "my_pace, my_emphasis, my_zone_pct, my_pressure_pct, my_extend from silver.hw_games where my_result is not null order by game_id"),
    "scores": _sql("select url_id as game_id, tables->0->'rows' as lignes from silver.hw_pages where page_type = 'game_id'"),
    "teams": _sql("select * from silver.hw_game_teams order by game_id"),
    "ajustements": _sql(tactique.SQL_AJUSTEMENTS),
    "box": _sql("select game_id, team_full, player, min, fga, fta, oreb, tov, pts, fatigue from silver.hw_game_box"),
}


def propre(x) -> str:
    return str(x or "").replace("\xa0", " ").strip()


def nous(nom) -> bool:
    return propre(nom).startswith(NOUS)


def saison(date: str) -> int:
    """« November 27th, 2055 » -> 2055 : la saison commence en octobre."""
    annee = int(date.rsplit(" ", 1)[-1])
    return annee if date.split(" ")[0] in ("September", "October", "November", "December") else annee - 1


def mi_temps(lignes):
    """(nos points, leurs points) par mi-temps : ((n1, e1), (n2, e2)), ou None (prolongation comprise dans la 2e)."""
    equipes = [l for l in (lignes or []) if len(l) >= 4 and propre(l[0])]
    if len(equipes) != 2:
        return None
    a, b = (equipes if nous(equipes[0][0]) else equipes[::-1])
    valeurs = [[int(x) for x in l[1:] if propre(x).isdigit()] for l in (a, b)]
    if not nous(a[0]) or any(len(v) < 3 for v in valeurs):
        return None
    (na, ea) = valeurs
    return (na[0], ea[0]), (na[-1] - na[0], ea[-1] - ea[0])


def points_par_tir(lignes) -> dict:
    """{zone: (points par tir, tirs)} sur des lignes de silver.hw_game_teams."""
    res = {}
    for cle, _, valeur in ZONES:
        reussis = sum(t.get(f"{cle}_m") or 0 for t in lignes)
        tentes = sum(t.get(f"{cle}_a") or 0 for t in lignes)
        res[cle] = (valeur * reussis / tentes if tentes else None, tentes)
    return res


def facteurs(box) -> dict:
    """Possessions estimées (tirs + 0,44 lancers - rebonds offensifs + pertes) et ce qu'on en fait."""
    s = {k: sum(b.get(k) or 0 for b in box) for k in ("fga", "fta", "oreb", "tov", "pts")}
    poss = s["fga"] + 0.44 * s["fta"] - s["oreb"] + s["tov"]
    return {"points pour 100 possessions": 100 * s["pts"] / poss, "pertes pour 100": 100 * s["tov"] / poss,
            "rebonds offensifs pour 100 tirs": 100 * s["oreb"] / s["fga"], "lancers pour 100 tirs": 100 * s["fta"] / s["fga"]}


def fatigue_par_minutes(box) -> list:
    """[(bas, haut, matchs-joueurs, part Mod ou Hvy, part sans fatigue)] sur nos joueurs."""
    res = []
    for bas, haut in MINUTES:
        g = [b for b in box if nous(b["team_full"]) and bas <= (b.get("min") or 0) <= haut]
        if g:
            res.append((bas, haut, len(g), sum(b.get("fatigue") in ("Mod", "Hvy") for b in g) / len(g),
                        sum(not b.get("fatigue") for b in g) / len(g)))
    return res


def tireurs(box, mini=TIRS_MIN) -> list:
    """[(joueur, tirs, points par tir tenté (lancers comptés), tirs par minute)] de nos joueurs, du meilleur au moins bon."""
    cumul = {}
    for b in box:
        if nous(b["team_full"]):
            c = cumul.setdefault(propre(b["player"]), {"fga": 0, "fta": 0, "pts": 0, "min": 0})
            for k in c:
                c[k] += b.get(k) or 0
    res = [(n, c["fga"], c["pts"] / (c["fga"] + 0.44 * c["fta"]), c["fga"] / c["min"]) for n, c in cumul.items()
           if c["fga"] >= mini and c["min"]]
    return sorted(res, key=lambda x: -x[2])


def ecart(scores, g):
    """Notre avance à la mi-temps, ou None sans la feuille."""
    mt = scores.get(g["game_id"])
    return mt and mt[0][0] - mt[0][1]


def remplit(ajustement, avance) -> bool:
    bas, haut = tactique.bornes(ajustement)
    return bas <= avance <= haut


def verifier_mi_temps(jeux, scores, ajustements) -> tuple:
    """(matchs conformes, matchs lus) : la 2e mi-temps change de réglages si, et seulement si, un ajustement a sa condition remplie.
    (0, 0) quand un ajustement regarde autre chose que l'écart au score : les feuilles ne permettent pas de vérifier."""
    actifs = [a for a in ajustements if tactique.actif(a)]
    if not actifs or any(a["trigger"].lower() != "point differential" for a in actifs):
        return 0, 0
    lus = [g for g in jeux if ecart(scores, g) is not None]
    conformes = sum((propre(g.get("my_second_half")) != "No Change") == any(remplit(a, ecart(scores, g)) for a in actifs) for g in lus)
    return conformes, len(lus)


def en_clair(jeux, officiels, scores, ajustements) -> list:
    """Une ou deux phrases pour quelqu'un qui ne connaît pas le code (30/12)."""
    res, (conformes, lus) = [], verifier_mi_temps(jeux, scores, ajustements)
    morts = tactique.ajustements_morts(ajustements)
    if lus and conformes < lus:
        res.append(f"À la mi-temps, le jeu n'a pas suivi nos ajustements comme prévu dans {lus - conformes} match{'s' if lus - conformes > 1 else ''} sur {lus} : à regarder de près.")
    elif lus:
        phrase = f"À la mi-temps, le jeu prend le premier ajustement dont la condition est vraie et ignore les suivants : vérifié sur {lus} match{'s' if lus > 1 else ''}."
        if morts:
            n = sum(remplit(morts[0][0], ecart(scores, g)) for g in jeux if ecart(scores, g) is not None)
            phrase += (f" Celui prévu quand {tactique.quand(morts[0][0])}, placé trop loin, n'a donc jamais servi ; "
                       + (f"il aurait dû servir {n} fois cette saison." if n else "l'occasion ne s'est pas encore présentée."))
        res.append(phrase)
    joues = Counter()
    for g in officiels:
        r = tuple(g.get(k) for k in ("my_pace", "my_emphasis", "my_zone_pct", "my_pressure_pct", "my_extend"))
        if None not in r:
            joues[r, g["my_result"]] += 1
    reglages = list(dict.fromkeys(r for r, _ in joues))
    if len(reglages) == 1:
        res.append("Tous les matchs de la saison ont commencé avec le même réglage : on ne peut pas encore dire s'il en existe un meilleur.")
    elif reglages:
        res.append("Réglages de début de match déjà joués : " + " ; ".join(
            f"rythme {p}, tirs {tactique.EMPHASIS.get(e, e)}, zone {z} %, pressing {pr} %, défense étendue {x} : {joues[r, 'W']} V, {joues[r, 'L']} D"
            for r in reglages for p, e, z, pr, x in [r]) + ".")
    return res


def fr(x, n=2) -> str:
    return "?" if x is None else f"{x:.{n}f}".replace(".", ",")


def rapport(d, maintenant: dt.date) -> str:
    courante = max(saison(g["game_date"]) for g in d["games"])
    jeux = [g for g in d["games"] if saison(g["game_date"]) == courante]
    ids = {g["game_id"] for g in jeux}
    officiels = [g for g in jeux if g["game_type"] != "Exhibition"]
    teams = [t for t in d["teams"] if t["game_id"] in ids]
    box = [b for b in d["box"] if b["game_id"] in ids]
    off = {g["game_id"] for g in officiels}
    v = {g["game_id"] for g in officiels if g["my_result"] == "W"}
    scores = {s["game_id"]: mi_temps(s["lignes"]) for s in d["scores"]}
    t = [f"# Hardwood — étude du moteur, {maintenant:%d/%m/%Y}",
         "", f"Saison {courante} : {len(jeux)} feuilles de match, dont {len(officiels)} officielles ({len(v)} V, "
         f"{len(officiels) - len(v)} D). Échantillon petit : aucune mesure de résultat ci-dessous n'est une preuve.",
         "", "## En clair", "", *[f"- {p}" for p in en_clair(jeux, officiels, scores, d.get("ajustements") or [])],
         "", "Pas mesuré ici : Green Light et les minutes de chacun, et les matchs entre deux autres équipes.",
         "", "## 1. Ajustement de mi-temps réellement appliqué", "",
         "| Match | Écart à la mi-temps | 2e mi-temps demandée | Écart de la 2e | Points encaissés en 2e |", "|---|---|---|---|---|"]
    for g in jeux:
        mt = scores.get(g["game_id"])
        second = propre(g.get("my_second_half"))
        t.append(f"| {g['opponent']} | {f'{mt[0][0] - mt[0][1]:+d}' if mt else '?'} | "
                 f"{'aucun changement' if second == 'No Change' else second.replace('Offense  ', '')} | "
                 f"{f'{mt[1][0] - mt[1][1]:+d}' if mt else '?'} | {mt[1][1] if mt else '?'} |")
    t += ["", "## 2. Points par tir et par zone (officiels)", "",
          "| Zone | Nous en victoire | Nous en défaite | Eux en victoire | Eux en défaite |", "|---|---|---|---|---|"]
    groupes = [points_par_tir([x for x in teams if x["game_id"] in ids_ and nous(x["team"]) == a])
               for a in (True, False) for ids_ in (v, off - v)]
    for cle, nom, _ in ZONES:
        t.append(f"| {nom} | " + " | ".join(f"{fr(g[cle][0])} ({g[cle][1]} tirs)" for g in groupes) + " |")
    t += ["", "## 3. Possessions (officiels, estimées depuis le box score)", "",
          "| Mesure | Nous en victoire | Nous en défaite | Eux en victoire | Eux en défaite |", "|---|---|---|---|---|"]
    f = [facteurs([b for b in box if b["game_id"] in ids_ and nous(b["team_full"]) == a])
         for a in (True, False) for ids_ in (v, off - v)]
    for k in f[0]:
        t.append(f"| {k} | " + " | ".join(fr(x[k], 1) for x in f) + " |")
    ecarts = []
    for g in officiels:
        si = {nous(x["team"]): x["weighted_si"] for x in teams if x["game_id"] == g["game_id"]}
        if len(si) == 2 and None not in si.values():
            ecarts.append((float(si[True]) - float(si[False]), g["my_margin"]))
    if len(ecarts) > 2:
        t += ["", "## 4. Niveau des effectifs", "",
              f"Corrélation entre l'écart de SI pondéré (nous - eux) et l'écart au score : "
              f"{fr(statistics.correlation(*zip(*ecarts)))} sur {len(ecarts)} matchs officiels."]
    t += ["", "## 5. Fatigue selon les minutes jouées (nos joueurs, toutes les feuilles)", "",
          "| Minutes | Matchs-joueurs | Fatigue modérée ou forte | Aucune fatigue |", "|---|---|---|---|"]
    for bas, haut, n, lourde, sans in fatigue_par_minutes(box):
        t.append(f"| {bas} à {min(haut, 40)} | {n} | {fr(100 * lourde, 0)} % | {fr(100 * sans, 0)} % |")
    t += ["", f"## 6. Rendement de nos tireurs ({TIRS_MIN} tirs au moins)", "",
          "| Joueur | Tirs | Points par tir (lancers comptés) | Tirs par minute |", "|---|---|---|---|"]
    for nom, fga, pps, volume in tireurs(box):
        t.append(f"| {nom} | {fga} | {fr(pps)} | {fr(volume)} |")
    return "\n".join(t) + "\n"


def main(argv=None, executer=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    jour = dt.date.today()
    p.add_argument("--sortie", default=str(RACINE / f"docs/etudes/{jour.isoformat()}-hardwood-match-engine.md"))
    a = p.parse_args(argv)
    if executer is None:
        import sql as sqlmod
        executer = sqlmod.executer
    d, erreurs = plan_commun.lire(executer, REQUETES)
    if erreurs:
        print("Étude non écrite, lecture en échec :", erreurs)
        return 1
    texte = rapport(d, jour)
    Path(a.sortie).write_text(texte, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(texte)
    return 0


if __name__ == "__main__":
    sys.exit(main())

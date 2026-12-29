#!/usr/bin/env python
"""Étude du moteur Hardwood (29/12, « lance l'étude ») : ce que nos feuilles de match permettent de mesurer.

Usage : python -I pipelines/etude_me_hardwood.py [--sortie docs/etudes/AAAA-MM-JJ-hardwood-match-engine.md]

Lit la base, écrit un rapport. Ne décide rien : chaque chiffre porte son n.
"""
import argparse
import datetime as dt
import statistics
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import plan_commun  # noqa: E402

RACINE = ICI.parent
NOUS = "Eureka"
ZONES = (("rim", "cercle", 2), ("inside", "intérieur", 2), ("mid", "mi-distance", 2), ("three", "3 points", 3))
MINUTES = ((0, 20), (21, 28), (29, 32), (33, 60))
TIRS_MIN = 40   # choisi par Claude : sous ce volume l'adresse d'un joueur ne dit rien

_sql = plan_commun.sql_json
REQUETES = {
    "games": _sql("select game_id, game_type, game_date, opponent, is_home, my_result, my_margin, my_second_half "
                  "from silver.hw_games where my_result is not null order by game_id"),
    "scores": _sql("select url_id as game_id, tables->0->'rows' as lignes from silver.hw_pages where page_type = 'game_id'"),
    "teams": _sql("select * from silver.hw_game_teams order by game_id"),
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


def verifier_mi_temps(jeux, scores, seuil) -> tuple:
    """(matchs conformes, matchs lus) : ajustement demandé si l'écart à la mi-temps >= seuil, sinon « No Change »."""
    lus = [g for g in jeux if scores.get(g["game_id"])]
    conformes = sum((propre(g.get("my_second_half")) != "No Change")
                    == (scores[g["game_id"]][0][0] - scores[g["game_id"]][0][1] >= seuil) for g in lus)
    return conformes, len(lus)


def avance_de(jeux, scores, points) -> int:
    return sum(1 for g in jeux if scores.get(g["game_id"])
               and scores[g["game_id"]][0][0] - scores[g["game_id"]][0][1] >= points)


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
         "", "## Ce que ça change", "",
         "- Ajustement n° 1 (écart ≥ -10) appliqué comme la règle le dit sur {} matchs sur {} : « seul le premier rempli "
         "s'applique », donc le n° 2 (≥ 20) ne part jamais. Il aurait eu à partir {} fois cette saison. Inverser les "
         "deux.".format(*verifier_mi_temps(jeux, scores, -10), avance_de(jeux, scores, 20)),
         "- Le « 9 V, 3 D » du plan ne décrit que la 1re mi-temps : la 2e se joue le plus souvent en Zone 55, Pressure "
         "30, Extend -2.",
         "- Non mesurable : l'effet de nos réglages (un seul plan joué), de Green Light et des minutes (jamais variés).",
         "- Signal à tester, un réglage à la fois : Green Light selon le rendement de la section 6.",
         "- Données à ajouter : des feuilles de matchs d'autres équipes (elles entrent dans silver.hw_game_teams d'après "
         "le SQL ; jamais essayé).",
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

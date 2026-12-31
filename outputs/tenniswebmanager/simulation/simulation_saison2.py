"""Tennis Web Manager : simulation de la saison 2, tableaux de programme.md.

Usage : python -I simulation_saison2.py            les deux tableaux (forme, mental max, énergie au départ de chaque semaine)
        python -I simulation_saison2.py --chances  ajoute la chance de titre à chaque objectif

Aucun export nécessaire. Suppositions, à corriger quand on les connaît :
- les écarts de niveau face aux adversaires (ECARTS) ;
- les compétences de départ (DEPART : formule des règles sur la fin de saison 1 prévue, saison2_moulinette.py) ;
- l'énergie de départ (ENERGIE_DEPART : 90 et 87, rien misé entre le 29/12 et la S48).
"""
import datetime
import random
import sys

# écart de niveau supposé, tour par tour, par catégorie (positif : mon joueur est plus fort)
ECARTS = {"250": (150, 110, 80, 50, 30), "500": (130, 90, 60, 30, 10), "1000": (150, 110, 80, 50, 20, 0),
          "1000x2": (170, 130, 100, 70, 40, 10, -10), "GC": (170, 130, 100, 70, 40, 10, -10), "F": (10, 0, -10, -10, -20)}
# mental courant perdu par tour (barème des règles)
PERTE_MENTAL = {"250": (.5,) * 5, "500": (.5, .5, 1, 1.5, 2), "1000": (1, 1, 1, 1.5, 2, 3), "1000x2": (1, 1, 1, 1, 1.5, 2, 3),
                "GC": (1.5, 1.5, 1.5, 1.5, 2.5, 4, 6), "F": (1, 1, 1, 2, 3)}
# style : bonus de niveau moyen, forme perdue par jeu, mental max par point important, automatismes par match
STYLES = {"sprinter": (15, .10, .10, 3), "acier": (-6, .10, .15, 3), "avant": (20, .12, .10, 3), "prudence": (-20, .08, .10, 3)}
NOMS = {"sprinter": "Sprinter", "acier": "Mental d'acier", "prudence": "Prudence", "avant": "En avant"}
MALUS_ETAT = {0: 0, 1: -50, 2: -100}
POINTS_IMPORTANTS_PAR_JEU = 0.76
BONUS_INDOOR = {"Rami": 36, "Ragnheidur": 0}  # disposition Indoor 8 pour Rami
# service, retour, coup droit/revers, effet, volée, déplacement, puissance, résistance
NOMS_COMPETENCES = "serv ret cd eff vol dep pui res".split()
POIDS = {"terre": (1, 1, 2, 2, 1, 2, 1, 2), "herbe": (2, 2, 1, 2, 2, 1, 1, 1), "dur": (2, 2, 2, 1, 1, 1, 2, 1)}
DEPART = {"Rami": (24, 24, 24, 24, 24, 0, 24, 0), "Ragnheidur": (24, 24, 24, 24, 24, 15, 0, 0)}
ENERGIE_DEPART = {"Rami": 90, "Ragnheidur": 87}
ENTRAINEMENT, REPOS = "T", "R"


def tournoi(nom, categorie, surface, objectif=False, mise=0, indoor=False):
    """Décrit un tournoi du calendrier."""
    return {"nom": nom, "cat": categorie, "surf": surface, "objectif": objectif, "mise": mise, "indoor": indoor}


E, R = ENTRAINEMENT, REPOS
CALENDRIERS = {
    "Rami": {
        1: E, 2: E, 3: E, 4: E, 5: E,
        6: tournoi("Rotterdam 500", "500", "dur", True, 5, True),
        7: tournoi("Marseille 250", "250", "dur", True, 5, True), 8: E, 9: E,
        10: tournoi("Indian Wells", "1000x2", "dur"), 12: tournoi("Miami", "1000x2", "dur"), 14: R,
        15: tournoi("Grand Prix Hassan II (Casablanca) 250", "250", "terre", True, 5), 16: E,
        17: tournoi("Madrid", "1000x2", "terre"), 19: tournoi("Rome", "1000x2", "terre"), 21: R,
        22: tournoi("Roland-Garros", "GC", "terre"), 24: E, 25: E, 26: E, 27: tournoi("Wimbledon", "GC", "herbe"),
        29: R, 30: E, 31: tournoi("Canada", "1000x2", "dur"), 33: tournoi("Cincinnati", "1000x2", "dur"), 35: R,
        36: tournoi("US Open", "GC", "dur", True, 10), 38: E, 39: E, 40: tournoi("Pékin 500", "500", "dur"), 41: E, 42: R,
        43: tournoi("Bruxelles 250", "250", "dur", True, 5, True), 44: R,
        45: tournoi("Paris Masters", "1000", "dur", True, 10, True),
        46: tournoi("Stockholm 250", "250", "dur", True, 5, True), 47: R,
        48: tournoi("ATP Finals (si qualifié)", "F", "dur", True, 10, True),
    },
    "Ragnheidur": {
        1: E, 2: E, 3: E, 4: E, 5: E, 6: E, 7: tournoi("Doha 1000", "1000", "dur"), 8: E, 9: E,
        10: tournoi("Indian Wells", "1000x2", "dur"), 12: tournoi("Miami", "1000x2", "dur"), 14: R,
        15: tournoi("Charleston 500", "500", "terre"), 16: E, 17: tournoi("Madrid", "1000x2", "terre"),
        19: tournoi("Rome", "1000x2", "terre"), 21: R, 22: tournoi("Roland-Garros", "GC", "terre", True, 10),
        24: tournoi("Queen's 500", "500", "herbe"), 25: tournoi("Berlin 500", "500", "herbe"), 26: R,
        27: tournoi("Wimbledon", "GC", "herbe", True, 10), 29: E, 30: E, 31: tournoi("Canada", "1000x2", "dur"),
        33: tournoi("Cincinnati", "1000x2", "dur"), 35: R, 36: tournoi("US Open", "GC", "dur", True, 10), 38: E, 39: E,
        40: tournoi("Pékin", "1000x2", "dur"), 42: tournoi("Wuhan 1000", "1000", "dur"), 43: R,
        44: tournoi("Tokyo 500", "500", "dur"), 45: E, 46: E,
        47: tournoi("WTA Finals (si qualifiée)", "F", "dur", True, 10, True),
    },
}


def ordre_xp(premieres):
    """Ordre de remplissage des compétences : les nommées d'abord, puis les autres."""
    tete = [NOMS_COMPETENCES.index(x) for x in premieres.split()]
    return tete + [i for i in range(8) if i not in tete]


def ordre_de(joueur, semaine):
    """Compétences qui reçoivent l'XP cette semaine-là, dans l'ordre."""
    if joueur == "Rami":
        return ordre_xp("pui serv ret cd res eff vol dep")
    return ordre_xp("eff dep serv res") if semaine < 22 else ordre_xp("serv ret vol eff")


def styles_du_calendrier(calendrier):
    """Deux styles (premiers tours, tours difficiles) par tournoi, jamais ceux du tournoi précédent."""
    sortie, avant = {}, set()
    for s in sorted(calendrier):
        t = calendrier[s]
        if isinstance(t, str):
            continue
        choisir = lambda envies: next(x for x in envies if x not in avant)
        if t["objectif"]:
            debut, fin = choisir(["prudence", "acier"]), choisir(["avant", "sprinter"])
            avant = {debut, fin}
            sortie[s] = (debut, fin)
        else:
            un = choisir(["acier", "prudence"])
            avant = {un}
            sortie[s] = (un, un)
    return sortie


def chance_match(ecart):
    """Chance de gagner un match selon l'écart de niveau (approximation calée sur Wimbledon)."""
    return 1 / (1 + 10 ** (-ecart / 80))


def niveau(v, surface):
    return sum(p * x for p, x in zip(POIDS[surface], v))


def simuler(joueur, essais=6000, graine=3, reference=None):
    """Joue la saison `essais` fois ; renvoie les moyennes par semaine et les styles.

    reference : compétences de départ pour lesquelles les ECARTS sont supposés ; l'écart de niveau avec elles s'ajoute à chaque
    match (adversaires inchangés). Sans reference, les adversaires sont supposés rabotés comme le joueur."""
    calendrier = CALENDRIERS[joueur]
    homme = joueur == "Rami"
    styles = styles_du_calendrier(calendrier)
    hasard = random.Random(graine)
    bilan = {}
    for _ in range(essais):
        v = list(DEPART[joueur])
        w = list(reference or v)
        forme, usure, mental_max, mental, energie, etat = 100.0, 0, 100.0, 100.0, ENERGIE_DEPART[joueur], 0
        auto = {"terre": 0, "herbe": 0, "dur": 0}
        s = 1
        while s <= max(calendrier):
            t = calendrier.get(s, E)
            semaines, surface_jouee, xp = 1, None, 0
            if not isinstance(t, str) and etat >= 2 and (etat >= 3 or not t["objectif"]):
                t = R  # repos forcé par l'état physique
            e = bilan.setdefault(s if s in calendrier else -s,
                                 {"n": 0, "forme": 0, "mental": 0, "energie": 0, "mise": 0, "joue": 0, "titre": 0})
            e["n"] += 1
            e["forme"] += forme
            e["mental"] += mental_max
            e["energie"] += energie
            if t == R:
                forme = min(100.0, 103 - usure / 10)
                etat = 0
                mental = mental_max
            elif t == E:
                xp = 8
            else:
                cat, surf = t["cat"], t["surf"]
                debut, fin = styles[s]
                mise = max(0, min(t["mise"], int(energie) - 1))
                e["joue"] += 1
                e["mise"] += mise
                jeux = 34 if (homme and cat == "GC") else 21
                gagne, tours, poule = True, 0, 0
                for r, ecart in enumerate(ECARTS[cat]):
                    bonus, cout, gain, autos = STYLES[debut if (t["objectif"] and ecart >= 90) else fin]
                    for _jeu in range(jeux):
                        forme -= cout
                        risque = max(0.0, 80 - forme) / 1000 + (0.01 if energie == 0 else 0)
                        if risque and hasard.random() < risque:
                            etat = 3 if forme < 60 else etat + 1
                            if etat >= 3:
                                break
                    mental_max += gain * POINTS_IMPORTANTS_PAR_JEU * jeux
                    mental -= PERTE_MENTAL[cat][r]
                    usure += 1
                    tours += 1
                    auto[surf] = min(30, auto[surf] + autos)
                    if etat >= 3:
                        gagne = False
                        break
                    d = ecart + bonus + MALUS_ETAT[min(etat, 2)] + (BONUS_INDOOR[joueur] if t["indoor"] else 0)
                    d += niveau(v, surf) - niveau(w, surf)
                    victoire = hasard.random() <= chance_match(d)
                    if cat == "F" and r < 3:  # poules : deux victoires sur trois pour passer
                        poule += victoire
                        if r == 2 and poule < 2:
                            gagne = False
                            break
                    elif not victoire:
                        gagne = False
                        break
                e["titre"] += gagne
                energie = max(0, energie - 1 - mise)
                surface_jouee = surf
                deux_semaines = cat in ("GC", "1000x2") and tours > 3
                xp = 10 + (7 if deux_semaines else 0)
                if deux_semaines:
                    semaines = 2
            for k in range(semaines):
                for u in (v, w):
                    reste = xp / semaines
                    for palier in (24, 49, 74):
                        for i in ordre_de(joueur, s + k):
                            ajout = min(reste, max(0, palier - u[i]))
                            u[i] += ajout
                            reste -= ajout
                    u[:] = [x - int(x // 25) for x in u]  # érosion hebdomadaire
                for surface in auto:
                    if surface != surface_jouee:
                        auto[surface] = max(0, auto[surface] - 5)
                if (s + k) % 4 == 0 and s + k < 48:
                    energie = min(100, energie + 5)
                if s + k in (13, 28, 37):  # rabot du mental : après Miami, Wimbledon, US Open
                    mental_max = 100 + max(0, mental_max - 100) / 3
                    mental = min(mental, mental_max)
            s += semaines
    return bilan, styles


def date_de(semaine):
    """Date supposée d'une semaine de la saison 2 (S1 au 08/03/2027, deux semaines de jeu par semaine réelle)."""
    jour = datetime.date(2027, 3, 8) + datetime.timedelta(weeks=(semaine - 1) // 2, days=0 if semaine % 2 else 3)
    return jour.strftime("%d/%m")


def tableau(joueur, bilan, styles):
    """Tableau Markdown de la saison."""
    lignes = ["| S | Date | Inscription / action | Style | Mise | Forme | Mental max | Énergie |",
              "|---|---|---|---|---|---|---|---|"]
    for s, t in sorted(CALENDRIERS[joueur].items()):
        e = bilan[s]
        n = e["n"]
        style, mise, colonne = "", "", str(s)
        if t == E:
            nom = "entraînement"
        elif t == R:
            nom = "**repos**"
        else:
            nom = f"**{t['nom']}** ★" if t["objectif"] else t["nom"]
            debut, fin = styles[s]
            style = f"{NOMS[debut]} puis {NOMS[fin]}" if t["objectif"] else NOMS[fin]
            mise = str(round(e["mise"] / max(1, e["joue"])))
            if t["cat"] in ("GC", "1000x2"):
                colonne = f"{s}-{s + 1}"
        forme, mental, energie = e["forme"] / n, e["mental"] / n, e["energie"] / n
        lignes.append(f"| {colonne} | {date_de(s)} | {nom} | {style} | {mise} | {forme:.0f} | {mental:.0f} | {energie:.0f} |")
    return "\n".join(lignes)


def main():
    """Affiche les tableaux des deux joueurs."""
    sys.stdout.reconfigure(encoding="utf-8")
    for joueur, calendrier in CALENDRIERS.items():
        bilan, styles = simuler(joueur)
        evenements = [t for t in calendrier.values() if not isinstance(t, str)]
        repos = sum(t == R for t in calendrier.values())
        travail = sum(t == E for t in calendrier.values())
        sys.stdout.write(f"\n## Saison 2 : {joueur}\n{repos} repos, {travail} entraînements, {len(evenements)} tournois.\n\n")
        sys.stdout.write(tableau(joueur, bilan, styles) + "\n")
        if "--chances" in sys.argv:
            for s, t in sorted(calendrier.items()):
                if not isinstance(t, str) and t["objectif"]:
                    chance = bilan[s]["titre"] / max(1, bilan[s]["joue"])
                    sys.stdout.write(f"- S{s} {t['nom']} : titre {chance:.0%}\n")


if __name__ == "__main__":
    main()

#!/usr/bin/env python
"""Hardwood, la fiche à recopier : ses sections en Markdown, dans l'ordre des écrans du jeu (30/12 : « la fiche est mauvaise, il faut la
retravailler pour qu'elle fasse comme sixzero et apres des cases rouges quand on change »).

aujourdhui_hardwood.py décide, ce fichier affiche. 🔁 dans une case = à changer dans le jeu (rouge sur la page), ⬜ = pas encore connu (blanc).
Game Tactics : tactique_hardwood.py ; recrutement : recrutement_hardwood.py ; entraînement : entrainement_hardwood.py.
"""
import forme_commune

POSTES = ("PG", "SG", "SF", "PF", "C")
GREEN_LIGHT = {0: "x (ne tire jamais)", 1: "--", 2: "-", 3: "neutre", 4: "+", 5: "++"}
POSITION = {1: "I", 2: "i", 3: "neutre", 4: "o", 5: "O"}
RED_SHIRT = {"oui": "cochée", "non": "non cochée", "impossible": "grisée"}


def cel(t) -> str:
    return str(t).replace("|", "/").replace("\n", " ").strip()


def tableau(titre, colonnes, lignes, *apres) -> str:
    """Une section : titre, tableau, phrases dessous. Sans ligne ni phrase : vide."""
    if not lignes and not any(apres):
        return ""
    corps = [f"| {' | '.join(colonnes)} |", "|" + "---|" * len(colonnes), *[f"| {' | '.join(cel(c) for c in l)} |" for l in lignes]] if lignes else []
    return "\n".join([f"## {titre}", "", *corps, *[x for a in apres if a for x in ("", a)]])


def a_faire(lignes) -> str:
    """Les mêmes lignes que le que-faire, dans le même ordre."""
    lignes = [(prio, forme_commune.NOMS.get(cat, cat), action) for prio, cat, action in lignes if cat != "Analyse"]
    return tableau("À faire", ("Priorité", "Sujet", "Action"), lignes, "" if lignes else "Rien à changer dans le jeu aujourd'hui.")


def prochains_matchs(matchs, bilan="") -> str:
    """[(quand, adversaire, lieu, compétition, leur bilan, pronostic)] ; `bilan` : mes pronostics passés comparés aux résultats."""
    return tableau("Prochains matchs", ("Quand", "Adversaire", "Lieu", "Match", "Leur saison", "Pronostic"), matchs,
                   "" if any("exhibition" in m for m in matchs) else "Même composition et mêmes réglages pour tous.",
                   "« pts par match » : leurs points marqués moins leurs points encaissés. Pronostic : cet écart, le nôtre et le terrain "
                   "(3 points à domicile) ; « serré » sous 5 points." if matchs else "", bilan)


def depth_chart(depth, notes, rouge=True) -> str:
    """Depth Chart de l'écran : la note du joueur entre parenthèses ; `rouge` : faux si la saisie est déjà faite aujourd'hui."""
    cases = {(r["pos"], int(r["depth"])): r for r in depth}

    def case(p, k):
        r = cases.get((p, k)) or {}
        nom, actuel = r.get("propose"), r.get("actuel")
        if not nom:                                     # rien à proposer : le joueur déjà saisi reste, sauf s'il est déjà plus haut
            ailleurs = [str((cases.get((p, x)) or {}).get("propose") or "").split(" ", 1)[-1] for x in range(1, k)]
            return actuel if actuel and actuel.split(" ", 1)[-1] not in ailleurs else "—"
        a_ce_poste = r.get("note") if r.get("note") is not None and r.get("propose") else notes.get(nom)  # la note qui a servi à choisir
        note = f"{float(a_ce_poste):.1f}".replace(".0", "").replace(".", ",") if a_ce_poste is not None else ""
        double = f" · double, titulaire en {r['double']}" if r.get("double") else ""
        return nom + (f" ({note})" if note else "") + double + (" 🔁" if rouge and str(r.get("controle")).startswith("🟧") else "")

    return tableau("Depth Chart", ("Poste", "Titulaire", "2e", "3e"), [(p, *(case(p, k) for k in (1, 2, 3))) for p in POSTES],
                   "Entre parenthèses : sa note sur 5 à ce poste. Les cinq titulaires sont les mieux notés possibles. « double » : aucun autre boursier "
                   "ne joue ce poste, le jeu permet à un titulaire d'ailleurs d'y être remplaçant.")


def game_management(gestion, effectif, changements, rouge=True) -> str:
    """Un joueur par ligne, réglages dans l'ordre de l'écran. `changements` : {nom: minutes voulues}."""
    par_nom, lignes = {g["name"]: g for g in gestion}, []
    joueurs = sorted((r for r in effectif if r.get("scholarship")), key=lambda r: (POSTES.index(r["pos"]) if r["pos"] in POSTES else 9, -(r.get("si") or 0)))
    lu = lambda table, v: "⬜" if v is None else table.get(v, str(v))  # noqa: E731
    for r in joueurs:
        g = par_nom.get(r["name"])
        if not g:
            continue
        minutes, voulu = g.get("max_minutes"), changements.get(r["name"])
        temps = f"{voulu} au lieu de {minutes} 🔁" if voulu is not None and rouge else "⬜" if minutes is None else minutes if voulu is None else voulu
        lignes.append((r["name"], lu(GREEN_LIGHT, g.get("green_light")), lu(POSITION, g.get("off_positioning")), temps, g.get("foul_hook") or "⬜",
                       lu(RED_SHIRT, g.get("red_shirt"))))
    if not lignes:
        return ""
    return tableau("Game Management", ("Joueur", "Green Light", "Offensive Positioning", "Playing Time", "Foul Trouble Hook", "Red Shirt"), lignes,
                   "Playing Time : minutes au plus ; 32 = normal, 0 pour un redshirt.")


def coachs(nous, decisions) -> str:
    """Le staff et ce qu'on fait de chacun. `decisions` : {nom: décision} ; un remplacement porte 🔁."""
    lignes = [("Entraîneur principal" if "head" in str(c.get("role")).lower() else "Adjoint", c["coach"], c.get("age") or "⬜", c.get("total") if c.get("total") is not None
               else "⬜", c.get("rec") if c.get("rec") is not None else "⬜", decisions.get(c["coach"], "garde")) for c in nous]
    return tableau("Coachs", ("Rôle", "Coach", "Âge", "Total des six notes", "Dont recrutement", "Décision"), lignes)


def calendrier(lignes) -> str:
    """« quand est ce que tu decides ? » (u 30/12) : [(décision, prochaine fois, ce que je regarde, ce que tu exportes)]"""
    return tableau("Calendrier des contrôles : quand je décide quoi", ("Décision", "Prochaine fois", "Ce que je regarde", "Ce que tu exportes pour ça"), lignes)

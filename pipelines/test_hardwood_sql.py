"""Vrai SQL de « que faire hardwood » sur un PostgreSQL jetable : les vues du dépôt lisent des pages inventées
(jeu_essai/hardwood.py) et la commande en tire le plan. Aucune base du projet n'est touchée.

  python -I pipelines/test_hardwood_sql.py   (code 1 si un cas se trompe ; « NON JOUÉ » sans PostgreSQL)
"""
import datetime as dt
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ICI / "jeu_essai"))
import aujourdhui_hardwood as hw  # noqa: E402
import forme  # noqa: E402
import hardwood as essai  # noqa: E402
import pg_jetable  # noqa: E402

# Fichiers du dépôt qui définissent ce que la commande lit. 045 redéfinit gold.hw_depth_suggest avec d'autres colonnes :
# la vue de 043 est retirée juste avant.
SQL = ["sql/silver/038_hw_base.sql", "sql/silver/039_hw_base_fixes.sql", "sql/silver/040_hw_games.sql",
       "sql/silver/041_hw_profiles_refs.sql", "sql/silver/042_hw_player_ids_fix.sql", "sql/silver/044_hw_coach_market_fix.sql",
       "sql/silver/050_hw_pages_cloudflare.sql", "sql/gold/043_hw_gold.sql", "drop view gold.hw_depth_suggest cascade",
       "sql/gold/045_hw_notes.sql", "sql/gold/046_hw_recrue_fiches.sql", "sql/gold/071_hw_alerts_perf.sql",
       "sql/silver/059_hw_games_noms_entiers.sql", "sql/gold/100_hw_depth_titulaires.sql", "sql/silver/060_hw_prospects_recherches.sql"]


def charger(connexion, lignes):
    pg_jetable.inserer(connexion, "hardwood", "dom", lignes)


def tout(p, maintenant):
    return "\n".join([hw.rendre(p, maintenant, "lien"), p["fiche"] or ""])


def cas(connexion, executer):
    paris = ZoneInfo("Europe/Paris")
    maintenant = dt.datetime.now(paris).replace(hour=12, minute=0, second=0, microsecond=0)

    # 1. base vide : les vues répondent, le plan est la liste des exports
    charger(connexion, [])
    donnees, erreurs = hw.lire(executer)
    yield "base vide : aucune requête en échec", erreurs == {}, erreurs
    p = hw.construire(donnees, maintenant)
    texte = tout(p, maintenant)
    yield "base vide : Team, Schedule et Roster demandés", all(x in texte for x in ("| **Team (", "| **Schedule** |",
                                                                                  "| **Roster** |")), texte

    # 2. pages d'il y a une heure
    charger(connexion, essai.captures(maintenant))
    donnees, erreurs = hw.lire(executer)
    yield "pages reçues : aucune requête en échec", erreurs == {}, erreurs
    vides = [n for n in hw.REQUETES if not donnees[n]]
    yield "chaque lecture rend des lignes", not vides, vides
    attendu = essai.vues(maintenant)
    ecarts = {n: sorted(set(attendu[n][0]) - set(donnees[n][0]))
              for n in hw.REQUETES if attendu.get(n) and donnees.get(n) and set(attendu[n][0]) - set(donnees[n][0])}
    yield "les données d'essai des tests de règles ont les colonnes du vrai SQL", not ecarts, ecarts

    yield "notre club lu sur la page Team", donnees["own"][0]["team_name"] == essai.CLUB, donnees["own"]
    boursiers = [r for r in donnees["roster"] if r["scholarship"]]
    yield "13 boursiers et 2 walk-ons lus", (len(boursiers), len(donnees["roster"])) == (13, 15), donnees["roster"]
    yield "Adkins blessé 7 jours", [(r["name"], r["injury_days"]) for r in donnees["roster"] if r["injured"]] \
        == [("Jay Adkins", 7)], donnees["roster"]
    yield "calendrier : 8 matchs dont 2 à jouer", (len(donnees["calendrier"]),
                                                  sum(g["not_played"] for g in donnees["calendrier"])) == (8, 2), \
        donnees["calendrier"]
    yield "six feuilles de match lues avec notre tactique", len(donnees["saison"]) == 6 and \
        all(hw.reglage_joue(s) == hw.REFERENCE for s in donnees["saison"]), donnees["saison"]
    yield "tactique enregistrée lue (Extend -2, Staggered C)", \
        (donnees["tactique"][0]["extend"], donnees["tactique"][0]["sub_mode"]) == ("-2", "Staggered C"), donnees["tactique"]
    yield "points, bourses et numéro de la mise à jour lus sur la page Recruiting", donnees["recrutement"][0] == attendu["recrutement"][0], donnees["recrutement"]
    yield "points déjà mis sur chaque recrue suivie", {b["prospect"]: b["contacts"] for b in donnees["board"]} == {b["prospect"]: b["contacts"] for b in attendu["board"]}, \
        donnees["board"]
    yield "cinq ajustements de mi-temps lus avec tous leurs réglages", donnees["ajustements"] == attendu["ajustements"], donnees["ajustements"]
    yield "Game Management : Green Light, position et fautes lus", {k: donnees["gestion"][0][k] for k in ("green_light", "off_positioning", "foul_hook")} == \
        {"green_light": 3, "off_positioning": 3, "foul_hook": "average"}, donnees["gestion"][0]
    yield "compétences et minutes lues : même entraînement conseillé que sur les données d'essai", \
        [x[:2] for x in hw.entrainement.besoins(donnees["roster"], hw.entrainement.minutes(donnees["roster"], donnees["stats"], []))] == \
        [x[:2] for x in hw.entrainement.besoins(attendu["roster"], hw.entrainement.minutes(attendu["roster"], attendu["stats"], []))], donnees["stats"]

    p = hw.construire(donnees, maintenant)
    texte = tout(p, maintenant)
    actions = [a for _, _, a in p["lignes"]]
    compo = " ".join(a for a in actions if a.startswith("Depth Chart"))
    yield "depth chart : McDowell prend la place d'Adkins blessé", "SG titulaire : Max McDowell (au lieu de J. Adkins" in compo, \
        compo or donnees["depth"]
    yield "depth chart : aucun walk-on", not any(n in texte for n in ("Wallace", "Doe")), texte
    yield "depth chart : pas de faux changement sur les postes déjà bons", \
        not any(f"{poste} titulaire" in compo for poste in ("PG", "SF", "PF", "C ")), compo
    yield "tactique : revenir à Extend 0", any("Extend 0 (actuel -2)" in a for a in actions), actions
    yield "recrues : Tolliver cible PG ; Woodling (note de sa page) cible Grand, Binder remplaçant", \
        any("Lyle Tolliver" in a and "Don Woodling" in a for a in actions) and "Luke Binder (HS SR" in p["fiche"], actions
    yield "recrues : un grand de moins de 2,02 m n'est jamais proposé", "Lee Little" not in texte, texte
    yield "recrues : une recrue qui n'est plus dans la liste est retirée", "Gone Guy" not in texte, texte
    yield "recrues : la note de la page joueur remonte dans la fiche", "Lyle Tolliver (HS SR, Ohio, 1,9 m, note 2,5 → 4,5" \
        in (p["fiche"] or ""), p["fiche"]
    yield "jamais « High » hors du tableau demandé le 30/12", \
        "high" not in re.sub(r"(?ms)^## Recrutement : combien de High.*?(?=^## |\Z)", "", texte).lower(), texte
    yield "défaite d'hier analysée avec les chiffres", any(a.startswith("Défaite chez Western de 12 points") for a in actions), \
        actions
    yield "fatigue : les deux noms entiers", any("Abe Rush, Gus Howell" in a for a in actions), actions
    yield "prochain match : Wartburg et son bilan", any("contre Wartburg" in n and "4-1 en conférence" in n for n in p["notes"]), \
        p["notes"]
    fautes = forme.fautes_tableaux(hw.rendre(p, maintenant, "lien"), "hardwood") \
        + forme.fautes_tableaux(p["fiche"], "hardwood")
    yield "le plan et la fiche passent le contrôle de forme", not fautes, fautes

    _, lus = executer("select is_home, my_result, my_injuries, my_overworked from silver.hw_games")
    yield "vue des matchs : surmenés et blessés en entier, à domicile comme à l'extérieur", \
        len(lus) == 6 and {r[0] for r in lus} == {True, False} and all(
            r[2] == "Jay Adkins (7 days)" and r[3] == ("none" if r[1] == "W" else "Abe Rush, Gus Howell") for r in lus), lus

    # 3. une page de vérification Cloudflare après le Roster ne l'efface pas
    lignes = essai.captures(maintenant)
    lignes.append(("roster_id", essai.BASE_URL + f"/roster/{essai.TEAM_ID}", None,
                   {"title": "Un instant…", "text": "Vérification", "tables": []},
                   essai.utc(maintenant - dt.timedelta(minutes=5))))
    charger(connexion, lignes)
    donnees, erreurs = hw.lire(executer)
    yield "page Cloudflare ignorée : l'effectif reste lu", erreurs == {} and len(donnees["roster"]) == 15, \
        (erreurs, len(donnees["roster"] or []))

    # 3 bis. 28/12 : le titulaire de la saison (GS) reste, même moins bien noté que son remplaçant (et s'il a été déplacé)
    def cinq(habituels, enregistre):
        charger(connexion, essai.captures(maintenant, habituels, enregistre))
        _, lus = executer("select depth, pos, propose from gold.hw_depth_suggest")
        return {(r[1], r[0]): r[2] for r in lus}

    deplace = dict(essai.ENREGISTRE, PF=(109, 110, None))           # Barbieri (note 3) saisi à la place de Simmons (note 2)
    c = cinq((101, 104, 107, 110, 111), deplace)
    yield "titulaire de la saison gardé devant un mieux noté déjà saisi", c[("PF", 1)] == "Roy Simmons", c
    c = cinq((), dict(essai.ENREGISTRE, PF=(110, 109, None)))       # début de saison : personne n'a encore été titulaire
    yield "sans titulaire de la saison, la composition saisie est gardée", c[("PF", 1)] == "Roy Simmons" \
        and c[("PF", 2)] == "Ugo Barbieri", c

    # 3 ter. 28/12 : une recherche par classe (Sr, puis Jr) a la même adresse ; la seconde n'efface pas la première
    recherche = [c for c in essai.captures(maintenant) if c[0] == "prospect_results"][0]
    ligne = [1, "HS JR", "", "Jo Junior", 1.9, "PG", "Town, Ohio", 90, 13, 2, "Passing", "12 ppg", ""]
    seconde = dict(recherche[3], tables=[essai._table([ligne])])
    charger(connexion, essai.captures(maintenant) + [recherche[:3] + (seconde, essai.utc(maintenant))])
    _, lus = executer("select class, count(*) from gold.hw_recruit_board group by 1")
    classes = dict(lus)
    yield "deux recherches de prospects le même jour sont gardées toutes les deux", classes.get("HS JR", 0) >= 1 \
        and classes.get("HS SR", 0) >= 5, classes

    # 3 quater. 30/12 : Player Development, une copie par mise à jour du coaching, réglages lus ; Alerts lue dans bronze
    charger(connexion, essai.captures(maintenant))
    donnees, erreurs = hw.lire(executer)
    yield "Player Development : trois exports gardés, 15 joueurs, réglage de l'équipe lu", len(donnees["developpement"]) == 3 and \
        len(hw.entrainement.joueurs(donnees["developpement"][0]["rangs"])) == 15 and hw.entrainement.reglage_lu(donnees["reglages"][0]) == "Shooting", \
        (len(donnees["developpement"]), donnees["reglages"])
    p = hw.construire(donnees, maintenant)
    yield "Player Development : un réglage pour l'équipe et la progression, dans la fiche", \
        "| Additional Training | Post Moves 🔁 |" in p["fiche"] and "| Cal Young | 90 | +2 | +5 |" in p["fiche"], p["fiche"]
    a = hw.blessures(donnees, maintenant)
    yield "Alerts : lue, Adkins blessé", a["vu"] is not None and a["blesses"] == {"Jay Adkins": "7 jours"}, a

    # 3 quinquies. 30/12 : l'ordre des ajustements à échanger ; un bloc vide sur la page ne fait pas échouer la lecture
    lignes = [c for c in essai.captures(maintenant) if c[0] != "game_tactics_id"]
    haut = dict(essai.AJUSTEMENT, lower_threshold=">=  20", zone_pct="")
    modele = next(c for c in essai.captures(maintenant) if c[0] == "game_tactics_id")
    charger(connexion, lignes + [modele[:3] + (dict(essai.page_tactique(mi_temps=essai.ajustements(essai.AJUSTEMENT, haut)), title="OCB"), modele[4])])
    donnees, erreurs = hw.lire(executer)
    p = hw.construire(donnees, maintenant)
    yield "mi-temps : l'échange est demandé et les cases sont dans la fiche", erreurs == {} and any("mets « ≥ 20 » en n° 1" in a for _, _, a in p["lignes"]) \
        and "| Lower Threshold | ≥ 20 au lieu de ≥ -10 🔁 | ≥ -10 au lieu de ≥ 20 🔁 |" in p["fiche"] and "| Zone % | ⬜ | 55 % 🔁 |" in p["fiche"], (erreurs, p["fiche"])

    # 4. pages de trois jours : un match a été joué depuis, on le dit et on ne touche pas au depth chart
    charger(connexion, essai.captures(maintenant - dt.timedelta(days=3)))
    donnees, erreurs = hw.lire(executer)
    p = hw.construire(donnees, maintenant)
    actions = [a for _, _, a in p["lignes"]]
    yield "pages anciennes : Alerts et chaque match demandés, depth chart en attente", \
        erreurs == {} and any(a.startswith("Exporte Alerts") for a in actions) \
        and any(a.startswith("Exporte la page du match contre Wartburg") for a in actions) and not any(a.startswith("Depth Chart") for a in actions), \
        actions


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(pg_jetable.jouer(SQL, cas))

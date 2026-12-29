"""Que faire Team Soccer sur le vrai SQL : les vues du dépôt, chargées dans un PostgreSQL jetable, lues par la commande.

  python -I pipelines/test_teamsoccer_sql.py   (code 1 si un cas se trompe)

Aucune base du projet n'est touchée. PostgreSQL : le paquet `pgserver` s'il est installé, sinon les binaires du système
(présents sur la machine de GitHub Actions). Sans serveur utilisable : « NON JOUÉ » et la raison, code 0.
Ce test attrape ce que les données d'essai ne voient pas : une colonne renommée, une vue cassée, une réponse du site mal lue.
"""
import datetime as dt
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ICI / "jeu_essai"))
import aujourdhui_teamsoccer as ts  # noqa: E402
import forme  # noqa: E402
import pg_jetable  # noqa: E402
import teamsoccer as essai  # noqa: E402

# Fichiers du dépôt qui définissent ce que la commande lit (les migrations suivantes d'une vue viennent après).
SQL = ["sql/silver/012_ts_base.sql", "sql/silver/013_ts_match_detail.sql", "sql/silver/014_ts_listings_market.sql",
       "sql/silver/051_ts_matches_admin_fantomes.sql", "sql/gold/016_ts_gold.sql", "sql/gold/017_ts_match_report.sql",
       "sql/gold/019_ts_decision_views.sql", "sql/gold/101_ts_vues_rapides.sql"]


def charger(connexion, lignes):
    connexion.execute("truncate silver.ts_depenses_decidees")
    pg_jetable.inserer(connexion, "teamsoccer", "api", [
        (page, "https://teamsoccer.org/" + page.replace("_", "/"), url, {"status": 200, "body": corps}, quand)
        for page, url, corps, quand in lignes])


def cas(connexion, executer):
    maintenant = dt.datetime.now(ZoneInfo("Europe/Paris"))

    # 1. base vide (après une purge) : les vues répondent, le plan est la liste des exports
    charger(connexion, [])
    donnees, erreurs = ts.lire(executer)
    yield "base vide : aucune requête en échec", erreurs == {}, erreurs
    p = ts.construire(donnees, maintenant)
    actions = " | ".join(a for _, _, a in p["lignes"])
    yield "base vide : exports des deux clubs", "Exporte Effectif — Chomelix Cows et Ben Ahmed Donkey" in actions, actions

    # 2. exports d'il y a une heure
    charger(connexion, essai.captures(maintenant))
    donnees, erreurs = ts.lire(executer)
    yield "exports reçus : aucune requête en échec", erreurs == {}, erreurs
    manquants = [n for n in ("clubs", "captures", "joueurs", "bilan", "matchs", "adversaires", "compos", "finances", "controle",
                             "stade", "cibles", "academie", "gymnase") if not donnees[n]]
    yield "chaque lecture rend des lignes", not manquants, manquants
    attendu = essai.vues(maintenant)
    ecarts = {n: sorted(set(attendu[n][0]) - set(donnees[n][0]))
              for n in ts.REQUETES if attendu.get(n) and donnees.get(n) and set(attendu[n][0]) - set(donnees[n][0])
              - {"first_name", "last_name", "position", "ovr", "value", "wage", "injury_days", "suspended", "yellow_cards",
                 "on_sale", *essai.COMPETENCES}}
    yield "les données d'essai des tests de règles ont les colonnes du vrai SQL", not ecarts, ecarts
    p = ts.construire(donnees, maintenant)
    rendu = ts.rendre(p, maintenant, "lien")
    tout = " | ".join(a for _, _, a in p["lignes"])
    yield "deux clubs lus", {c["team_id"] for c in donnees["clubs"]} == {18, 15858}, donnees["clubs"]
    yield "20 joueurs par club", all(len(ts.joueurs_de(donnees, t)) == 20 for t in (18, 15858)), len(donnees["joueurs"] or [])
    demandes = [a for _, c, a in p["lignes"] if c == "Export"]
    yield "aucun export demandé à tort (aucune défaite : pas même de page de match)", demandes == [], demandes
    yield "composition des deux clubs", p["fiche"] and "## Cows – " in p["fiche"] and "## Donkey – " in p["fiche"], tout
    yield "bot reconnu", "Donkey – BOT (ligue, domicile, bot)" in p["fiche"], p["fiche"][:600]
    yield "compo précédente relue (places gardées)", "entrent :" not in tout or "sortent :" in tout, tout
    yield "cible du marché masculin chez les Cows seulement", \
        "Cows : enchéris sur Cible 1" in tout and "Ciblette" not in " | ".join(a for _, _, a in p["lignes"] if a.startswith("Cows")), tout
    yield "gymnase : réglages à changer lus", "Cows : change" in tout and "Vitesse 100 %" in p["fiche"], tout
    yield "académie : une révélation", "Cows : révèle" in tout, tout
    yield "finances lues", "solde 1 000 000 $" in tout and "solde 100 000 $" in tout, tout
    yield "trop-payé d'entretien vu chez le seul club concerné", \
        "Donkey : entretien du stade facturé 41 000 $ de trop" in tout and "Cows : entretien" not in tout, tout

    yield "Haute Performance lue (20 TSC versés, 100 au compte)", "Cows : Centre de Haute Performance, il manque 30 TSC" in tout \
        and "Donkey : Centre de Haute Performance" not in tout, tout

    # 3. une défaite sans feuille de match : elle est demandée, elle seule
    perdu = [(page, url, [dict(m, home_score=3, away_score=0) if m.get("match_id_int") == 8002 else m for m in corps]
              if url.split("/")[-1].startswith("matches?") else corps, quand) for page, url, corps, quand in essai.captures(maintenant)]
    charger(connexion, perdu)
    donnees, erreurs = ts.lire(executer)
    demandes = [a for _, c, a in ts.construire(donnees, maintenant)["lignes"] if c == "Export"]
    yield "une défaite : sa page de match est demandée", erreurs == {} and len(demandes) == 1 \
        and demandes[0].startswith("Exporte Page du match — Chomelix Cows : Rival FC"), demandes
    yield "format commun", forme.fautes_de(rendu, "teamsoccer") == [] and forme.fautes_de(p["fiche"], "teamsoccer") == [], \
        forme.fautes_de(rendu, "teamsoccer") + forme.fautes_de(p["fiche"], "teamsoccer")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(pg_jetable.jouer(SQL, cas))

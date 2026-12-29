"""Vrai SQL de « que faire sixzeroleague » sur un PostgreSQL jetable : les vues du dépôt lisent des appels d'API inventés
(jeu_essai/sixzeroleague.py) et la commande en tire le plan. Aucune base du projet n'est touchée.

  python -I pipelines/test_sixzeroleague_sql.py   (code 1 si un cas se trompe ; « NON JOUÉ » sans PostgreSQL)
"""
import datetime as dt
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ICI / "jeu_essai"))
import aujourdhui_sixzeroleague as sz  # noqa: E402
import forme  # noqa: E402
import pg_jetable  # noqa: E402
import sixzeroleague as essai  # noqa: E402

# Fichiers du dépôt qui définissent ce que la commande lit, dans l'ordre des migrations.
SQL = ["sql/silver/010_sz_base.sql", "sql/silver/011_sz_matches.sql", "sql/silver/020_sz_matches_cup_and_day.sql",
       "sql/silver/049_sz_fixtures_historiques.sql", "sql/gold/013_sz_gold.sql", "sql/gold/014_sz_cycles.sql",
       "sql/gold/015_sz_agenda.sql", "sql/gold/055_sz_saisie_reglages.sql",
       "sql/gold/099_sz_lineup_sans_partis.sql",
       "sql/silver/061_sz_court_overalls.sql", "sql/silver/062_sz_injured_until.sql",
       "sql/silver/063_sz_u18_next_pick.sql"]


def charger(connexion, lignes):
    pg_jetable.inserer(connexion, "sixzeroleague", "api", lignes)


def tout(p, maintenant):
    return "\n".join([sz.rendre(p, maintenant, "lien"), p["fiche"] or ""])


def cas(connexion, executer):
    paris = ZoneInfo("Europe/Paris")
    maintenant = dt.datetime.now(paris).replace(hour=12, minute=0, second=0, microsecond=0)

    # 1. base vide : les vues répondent, le plan est la liste des exports
    charger(connexion, [])
    donnees, erreurs = sz.lire(executer)
    yield "base vide : aucune requête en échec", erreurs == {}, erreurs
    p = sz.construire(donnees, maintenant)
    texte = tout(p, maintenant)
    yield "base vide : League, Players et Tactique demandés", all(
        x in texte for x in ("Exporte League", "Exporte Équipe → Players", "Exporte Équipe → Tactique")), texte

    # 2. appels d'il y a une heure
    charger(connexion, essai.captures(maintenant))
    donnees, erreurs = sz.lire(executer)
    yield "pages reçues : aucune requête en échec", erreurs == {}, erreurs
    vides = [n for n in sz.REQUETES if not donnees[n]]
    yield "chaque lecture rend des lignes", not vides, vides
    attendu = essai.vues(maintenant)
    ecarts = {n: sorted(set(attendu[n][0]) - set(donnees[n][0]))
              for n in sz.REQUETES if attendu.get(n) and donnees.get(n) and set(attendu[n][0]) - set(donnees[n][0])}
    yield "les données d'essai des tests de règles ont les colonnes du vrai SQL", not ecarts, ecarts

    noms = {j["name"] for j in donnees["joueurs"]}
    yield "un joueur parti n'est plus lu", "Old Parti" not in noms and len(noms) == 15, sorted(noms)
    surs = {r[0] for r in executer("select name from gold.sz_lineup_natural")[1]}
    yield "composition sûre : aucun joueur parti, tous les autres gardés", surs == noms, sorted(surs ^ noms)
    sans = [j["name"] for j in donnees["joueurs"] if not sz.note(j, j["role"])]
    yield "note au rôle lue dans courtOveralls (forme réelle de l'API)", not sans, sans
    suivant = sz.prochain(donnees, maintenant)
    yield "prochain match lu dans le calendrier", suivant and (suivant["round"], suivant["opponent"], suivant["venue"]) == (
        7, "Bravo HC", "domicile"), suivant
    yield "réglages de l'écran lus dans l'ordre", [r["valeur"] for r in donnees["reglages"]] == [
        v for _, _, v in essai.REGLAGES], donnees["reglages"]

    p = sz.construire(donnees, maintenant)
    texte = tout(p, maintenant)
    demandes = [a for _, c, a in p["lignes"] if c == "Export"]  # u 29/12 : J6 lue en base, J1 à J5 demandées
    yield "tout est frais : seules les feuilles de match manquantes", demandes == [
        "Exporte la page du match : feuilles de J1, J2, J3, J4, J5 pour étudier la tactique"], demandes
    premiere = p["lignes"][0][2]
    yield "première ligne : la composition de J7", premiere.startswith("J7 contre Bravo HC") and premiere.endswith(
        "Leo Releve en LB (Art Canon blessé) ; remplaçant LB : aucun"), premiere
    yield "focus à changer : le second gardien", "Noa Relais → Réflexes" in texte, texte
    yield "achat proposé avec son prix", "enchérir sur Max Recrue" in texte and "3 000 €" in texte, texte
    yield "vente du troisième ailier droit", "vendre Lem Trois" in texte, texte
    yield "défaite de J6 chiffrée depuis la feuille", "Défaite 24-31 contre Alpha HB" in texte and "pertes de balle 18" in texte, texte
    yield "agrandissement non rentable tu", "agrandir" not in texte, texte
    yield "dernière capture dite", "Dernière capture il y a 1 h." in texte, texte
    fautes = forme.fautes_tableaux(sz.rendre(p, maintenant, "lien"), "sixzeroleague") + forme.fautes_tableaux(p["fiche"], "sixzeroleague")
    yield "forme des tableaux", not fautes, fautes

    # 3. après un achat, la page Finances déjà chargée garde l'ancien solde : la réponse la plus récente fait foi (u 29/12)
    charger(connexion, essai.captures(maintenant) + [("app_overview", "https://sixzeroleague.com/app", "https://sixzeroleague.com/api/notifications/mine",
                         {"status": 200, "method": "GET", "body": {"balance": 4321}}, essai.utc(maintenant))])
    donnees, erreurs = sz.lire(executer)
    soldes = [f["balance"] for f in donnees["finances"]]
    yield "solde lu sur la réponse la plus récente, pas sur la page Finances", soldes == [4321], (soldes, erreurs)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(pg_jetable.jouer(SQL, cas))

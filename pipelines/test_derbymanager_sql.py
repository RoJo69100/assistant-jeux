"""Derby Manager sur le vrai SQL : les vues du dépôt, chargées dans un PostgreSQL jetable, sur une page d'équipe à la forme du 31/12.

  python -I pipelines/test_derbymanager_sql.py   (code 1 si un cas se trompe)

Aucune base du projet n'est touchée. Sans serveur PostgreSQL utilisable (root, binaires absents) : « NON JOUÉ », code 0.
"""
import datetime as dt
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ICI / "jeu_essai"))
import aujourdhui_derbymanager as dm  # noqa: E402
import derbymanager_pages as essai  # noqa: E402
import pg_jetable  # noqa: E402

PRELUDE = ["create schema if not exists adapt; create schema if not exists core; create table core.game_params "
           "(game text, key text, value jsonb, source text, verified_on date, unique (game, key))"]
SQL = [*PRELUDE, "sql/silver/047_dm_base.sql", "sql/silver/048_dm_base_fixes.sql", "sql/silver/052_dm_fixtures_premiere_ligne.sql",
       "sql/silver/053_dm_scout_youth.sql", "sql/adapters/derbymanager.sql", "sql/gold/049_dm_gold.sql", "sql/gold/050_dm_poste_scores.sql",
       "sql/gold/051_dm_verdict_entrainement.sql", "sql/gold/052_dm_setpieces.sql", "sql/gold/062_dm_saisie_contrats_ecole.sql",
       "sql/silver/064_dm_format_decembre.sql", "sql/silver/065_dm_queen_seul.sql",
       "sql/silver/066_dm_selection_lue.sql"]
CAPTURE = "2026-12-31T16:29:00+01:00"


def lignes(executer, requete):
    colonnes, res = executer(requete)
    return [dict(zip(colonnes, l)) for l in res]


def cas(connexion, executer):
    pg_jetable.inserer(connexion, "derbymanager", "dom", [
        ("teams_id_overview-tab", f"https://derbymanager.com/teams/{t}?view=overview-tab", None, essai.page(), CAPTURE) for t in (547, 307)])
    clubs = {n: sorted({x["team_id"] for x in lignes(executer, f"select team_id from {n}") if x["team_id"] is not None})
             for n in ("silver.dm_clubs", "gold.dm_effectif", "gold.dm_exports_etat", "gold.dm_saisie_squad")}
    yield "Marmandes retiré des vues (31/12)", all(v == [547] for v in clubs.values()), clubs
    bronze = lignes(executer, "select count(*) as n from bronze.raw_pages where page_url ~ '/teams/307'")[0]["n"]
    yield "les pages de Marmandes restent en base", bronze == 1, bronze
    connexion.execute("delete from bronze.raw_pages where page_url ~ '/teams/307'")
    effectif = {x["name"]: x for x in lignes(executer, "select name, slot, pos from silver.dm_squad")}
    yield "emplacement « 99DL-FB » lu « DL (FB) », « 05S1 » lu « S1 »", \
        (effectif["C. Gauche"]["slot"], effectif["B. Doublure"]["slot"], effectif["F. Libre"]["slot"]) == ("DL (FB)", "S1", None), effectif
    yield "poste sans sa clé de tri", (effectif["C. Gauche"]["pos"], effectif["D. Milieu"]["pos"]) == ("DL", "DMC"), effectif
    ligne = {x["name"]: x["ligne"] for x in lignes(executer, "select name, ligne from gold.dm_effectif")}
    yield "un DMC est un milieu, pas un défenseur", ligne == {"A. Gardien": 1, "B. Doublure": 1, "C. Gauche": 2, "D. Milieu": 3,
                                                              "E. Avant": 4, "F. Libre": 2}, ligne
    ordre = [(x["poste"], x["ordre"] is not None) for x in lignes(executer, "select poste, ordre from gold.dm_saisie_squad where name = 'D. Milieu'")]
    yield "le milieu défensif a sa place dans l'ordre de l'écran", ordre == [("DMRC", True)], ordre
    sans = essai.page([("", nom, pos, age) for _, nom, pos, age in essai.JOUEURS])   # 31/12 23:45 : onglet pas encore rendu
    pg_jetable.inserer(connexion, "derbymanager", "dom", [
        ("teams_id_overview-tab", "https://derbymanager.com/teams/547?view=overview-tab", None, essai.page(), CAPTURE),
        ("teams_id_news-tab", "https://derbymanager.com/teams/547?view=news-tab", None, sans, "2026-12-31T23:45:00+01:00")])
    slots = {x["name"]: x["slot"] for x in lignes(executer, "select name, slot from silver.dm_squad")}
    yield "une page sans la colonne de sélection n'efface pas la composition enregistrée", slots.get("C. Gauche") == "DL (FB)", slots
    entr = lignes(executer, "select name, pos from silver.dm_training")
    yield "entraînement : poste sans sa clé de tri", entr == [{"name": "C. Gauche", "pos": "DL (FB)"}], entr
    fx = lignes(executer, "select day::text as jour, played, my_score, opp_score, my_result, opponent, home, competition_kind, "
                          "to_char(scheduled_at at time zone 'Europe/Paris', 'HH24:MI') as heure from adapt.derbymanager_fixture_src order by day")
    yield "bug du 31/12 : le calendrier sort de l'adaptateur sans rapport de match", [x["jour"] for x in fx] == [
        "2026-12-07", "2026-12-30", "2026-12-31", "2027-01-01"], fx
    yield "heure lue et année du 1er janvier", (fx[-1]["heure"], fx[-1]["opponent"], fx[-1]["played"], fx[-1]["home"]) == (
        "12:00", "Aberdeen", False, True), fx
    yield "victoire à l'extérieur : mon score d'abord", (fx[1]["my_score"], fx[1]["opp_score"], fx[1]["my_result"]) == (2, 1, "W"), fx
    yield "amical et ligue distingués", [x["competition_kind"] for x in fx] == ["amical", "ligue", "ligue", "ligue"], fx

    donnees, erreurs = dm.lire(executer)
    yield "la commande du jour lit le vrai SQL sans erreur", erreurs == {}, erreurs
    p = dm.construire(donnees, dt.datetime(2026, 12, 31, 17, 0, tzinfo=dm.PARIS))
    rendu = " | ".join(a for _, _, a in p["lignes"])
    yield "prochain match et effectif lus", "Aberdeen" in rendu or "11 joueurs" in rendu, rendu


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(pg_jetable.jouer(SQL, cas))

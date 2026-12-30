"""Que faire Team Soccer sur le vrai SQL : les vues du dépôt, chargées dans un PostgreSQL jetable, lues par la commande.

  python -I pipelines/test_teamsoccer_sql.py   (code 1 si un cas se trompe)

Aucune base du projet n'est touchée. PostgreSQL : le paquet `pgserver` s'il est installé, sinon les binaires du système
(présents sur la machine de GitHub Actions). Sans serveur utilisable : « NON JOUÉ » et la raison, code 0.
Ce test attrape ce que les données d'essai ne voient pas : une colonne renommée, une vue cassée, une réponse du site mal lue.
"""
import datetime as dt
import json
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ICI / "jeu_essai"))
import aujourdhui_teamsoccer as ts  # noqa: E402
import etude_me_teamsoccer as etude  # noqa: E402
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
    yield "base vide : exports des deux clubs", "Exporte Effectif, Chomelix Cows et Ben Ahmed Donkey" in actions, actions

    # 2. exports d'il y a une heure
    charger(connexion, essai.captures(maintenant))
    donnees, erreurs = ts.lire(executer)
    yield "exports reçus : aucune requête en échec", erreurs == {}, erreurs
    manquants = [n for n in ("revelees", "captures", "joueurs", "bilan", "matchs", "adversaires", "compos", "finances", "controle",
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
    jeune = next(x for x in donnees["revelees"] if x["youth_id"] == 180)
    yield "jeune : compétences révélées lues, l'endurance cachée ne sort pas de la base", \
        ts.liste_json(jeune["competences"]) == ["defense", "ball_control"] and jeune["stamina"] is None, jeune
    yield "20 joueurs par club", all(len(ts.joueurs_de(donnees, t)) == 20 for t in (18, 15858)), len(donnees["joueurs"] or [])
    demandes = [a for _, c, a in p["lignes"] if c == "Export"]
    yield "aucun export demandé à tort (la page de chaque match joué est en base)", demandes == [], demandes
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

    yield "Haute Performance lue (20 TSC versés, 100 au compte)", "Cows : Centre de Haute Performance, verse 50 TSC" in tout \
        and "Donkey : Centre de Haute Performance" not in tout, tout

    # étude du moteur : ses quatre lectures passent sur le vrai SQL
    lu = donnees["etude"]
    yield "étude : toutes les lectures répondent", set(lu) == set(etude.REQUETES), sorted(lu)
    yield "étude : quatre matchs lus, règle fixe gardée", p["etude"][0].startswith("Étude du moteur : 4 matchs lus sur 4 joués, aucune mesure sûre"), \
        p["etude"]
    r = {x["match_id"]: x for x in etude.mesurer(lu, ts.compos_lues(donnees), donnees["joueurs"])["rapports"]}
    yield "étude : une attaque adverse interceptée par nous reste à eux", \
        (r[8002]["my_attacks"], r[8002]["opp_attacks"], r[8002]["my_shots"], r[8002]["opp_shots"], r[8002]["my_lost"]) == (4, 2, 3, 1, 1), r[8002]
    vue = {x["match_id"]: x for x in donnees["rapports"]}
    yield "même match dans gold.ts_match_report : mêmes tirs, mais l'attaque interceptée nous est comptée", \
        (vue[8002]["my_shots"], vue[8002]["opp_shots"], vue[8002]["my_attacks"], vue[8002]["my_lost"]) == (3, 1, 5, 2), vue[8002]
    yield "étude : le rapport se lit en entier", "lecture impossible" not in p["rapport_etude"].lower().split("## formations d'en face")[0] \
        and "None" not in p["rapport_etude"], p["rapport_etude"]

    # une réponse en objet, puis une page rouverte sans déroulé : la vue silver perd les deux matchs, l'étude les lit
    abimees = [(page, url, corps[0] if url.endswith("replays?select=*&match_id=eq.8002") else corps, quand) for page, url, corps, quand in essai.captures(maintenant)]
    abimees.append(("dashboard_match-viewer_9002", "https://x.supabase.co/rest/v1/match_replays?select=*&match_id=eq.9002",
                    [{"engine_version": "v3", "events": []}], maintenant))
    charger(connexion, abimees)
    donnees, erreurs = ts.lire(executer)
    yield "vue silver : matchs perdus (réponse en objet, page rouverte vide)", \
        {x[0] for x in executer("select distinct match_id from silver.ts_match_events")[1]} == {8001, 9001}, ""
    yield "étude : les mêmes matchs sont lus, aucune page redemandée", {x["match_id"] for x in donnees["detailles"]} == {8001, 8002, 9001, 9002} \
        and not [a for _, c, a in ts.construire(donnees, maintenant)["lignes"] if c == "Export"], ts.construire(donnees, maintenant)["lignes"][:4]

    # l'étude dépasse le délai de la base : le plan sort en entier
    attendu = ts.construire(dict(donnees, etude=None), maintenant)["lignes"]

    def lent(sql):
        if any(q in sql for q in etude.REQUETES.values()):
            connexion.execute("set statement_timeout = '1ms'")
            try:
                return executer(sql + " cross join lateral (select pg_sleep(1)) dodo")
            finally:
                connexion.execute("set statement_timeout = 0")
        return executer(sql)
    donnees, erreurs = ts.lire(lent)
    p = ts.construire(donnees, maintenant)
    yield "étude hors délai : plan entier et sa phrase", erreurs == {} and donnees["etude"] == {} and p["fiche"] \
        and p["etude"] == ["étude : lecture impossible aujourd'hui (la base n'a pas répondu)"] \
        and [x for x in p["lignes"] if x[1] != "Export"] == [x for x in attendu if x[1] != "Export"], (erreurs, p["etude"])

    # la page du match : la formation d'en face, et une page exportée deux jours sans déroulé n'est plus demandée
    sans = [x for x in essai.captures(maintenant) if not x[1].endswith("replays?select=*&match_id=eq.8002")]
    charger(connexion, sans)
    postes = ["POR", "LAT", "LAT", "DFC", "DFC", "EXT", "EXT", "MC", "MC", "DEL", "DEL"]
    html = "".join('<p class="text-xs font-bold uppercase tracking-wider mb-2">' + nom + "</p><table class='tabular-nums'>" + "".join(
        f"<tr><td>{x}</td><td>Joueur {i}</td><td>1-90</td><td>6.0</td><td>6.0</td><td>6.0</td></tr>" for i, x in enumerate(postes)) + "</table>"
        for nom in ("Rival FC", "Chomelix Cows"))
    for jours in (0, 1):
        connexion.execute("insert into bronze.raw_pages (game, page_type, page_url, source, captured_at, payload) values "
                          "('teamsoccer', 'dashboard_match-viewer_id', 'https://teamsoccer.org/dashboard/match-viewer/8002', 'dom', %s, %s)",
                          (maintenant - dt.timedelta(days=jours), json.dumps({"html": html})))
        donnees, erreurs = ts.lire(executer)
        demandes = [a for _, c, a in ts.construire(donnees, maintenant)["lignes"] if c == "Export"]
        yield f"page exportée {jours + 1} jour(s) sans déroulé", erreurs == {} and len(demandes) == 1 - jours, demandes
    import manuel_hpc_teamsoccer as manuel
    yield "Manual HPC pas exporté : seulement la réponse du site sur nos versements", [x[1] for x in executer(manuel.REQUETE)[1]] == ["api"], ""
    connexion.execute("insert into bronze.raw_pages (game, page_type, page_url, source, captured_at, payload) values "
                      "('teamsoccer', 'dashboard_x', 'https://teamsoccer.org/dashboard/x', 'dom', %s, %s)",
                      (maintenant - dt.timedelta(days=1), json.dumps({"title": "Manual HPC", "text": "150 TSC : 90"})))
    trouvees = executer(manuel.REQUETE)[1]
    yield "Manual HPC exporté : son texte d'abord", [x[1] for x in trouvees] == ["dom", "api"] and trouvees[0][4] == "150 TSC : 90", trouvees
    et = etude.mesurer(donnees["etude"], ts.compos_lues(donnees), donnees["joueurs"])
    yield "formation d'en face lue sur la page", [f["eux"] for f in et["fiches"] if f["match"] == 8002] == ["1-4-4-2"], et["fiches"]

    # 3. une défaite sans feuille de match : elle est demandée, elle seule
    perdu = [(page, url, [dict(m, home_score=3, away_score=0) if m.get("match_id_int") == 8002 else m for m in corps]
              if url.split("/")[-1].startswith("matches?") else corps, quand) for page, url, corps, quand in sans]
    charger(connexion, perdu)
    donnees, erreurs = ts.lire(executer)
    demandes = [a for _, c, a in ts.construire(donnees, maintenant)["lignes"] if c == "Export"]
    yield "une défaite : sa page de match est demandée", erreurs == {} and len(demandes) == 1 \
        and demandes[0].startswith("Exporte Page du match, Chomelix Cows : Rival FC"), demandes
    yield "format commun", forme.fautes_de(rendu, "teamsoccer") == [] and forme.fautes_de(p["fiche"], "teamsoccer") == [], \
        forme.fautes_de(rendu, "teamsoccer") + forme.fautes_de(p["fiche"], "teamsoccer")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(pg_jetable.jouer(SQL, cas))

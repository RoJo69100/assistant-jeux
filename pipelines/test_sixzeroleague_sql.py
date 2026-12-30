"""Vrai SQL de « que faire sixzeroleague » sur un PostgreSQL jetable : les vues du dépôt lisent des appels d'API inventés
(jeu_essai/sixzeroleague.py) et la commande en tire le plan. Aucune base du projet n'est touchée.

  python -I pipelines/test_sixzeroleague_sql.py   (code 1 si un cas se trompe ; « NON JOUÉ » sans PostgreSQL)
"""
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ICI / "jeu_essai"))
import aujourdhui_sixzeroleague as sz  # noqa: E402
import etude_me_sixzeroleague as etude  # noqa: E402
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


def trier(lignes):
    return sorted(json.dumps(l, sort_keys=True) for l in lignes)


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
        x in texte for x in ("| **League", "| **Équipe → Players", "| **Équipe → Tactique")), texte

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
    yield "tout est frais : seules les pages de match manquantes", len(demandes) == 1 and demandes[0].startswith(
        "Exporte les pages de match : J1 à J5, il en manque 5 sur 6."), demandes
    premiere = p["lignes"][0][2]
    yield "première ligne : la composition de J7", premiere.startswith("J7 contre Bravo HC") and premiere.endswith(
        "Leo Releve en LB (Art Canon blessé) ; remplaçant LB : aucun"), premiere
    yield "focus à changer : le second gardien", "Noa Relais → Réflexes" in texte, texte
    yield "achat proposé avec son prix", "enchérir sur Max Recrue" in texte and "3 000 €" in texte, texte
    yield "vente du troisième ailier droit", "vendre Lem Trois" in texte, texte
    yield "défaite de J6 chiffrée depuis la feuille", "Défaite 24-31 contre Alpha HB" in texte and "pertes de balle 18" in texte, texte
    yield "agrandissement non rentable tu", "agrandir" not in texte, texte
    yield "dernière capture dite, sous le trait du fichier", "Dernière capture il y a 1 h." in " ".join(p["notes"]), p["notes"]
    fautes = forme.fautes_tableaux(sz.rendre(p, maintenant, "lien"), "sixzeroleague") + forme.fautes_tableaux(p["fiche"], "sixzeroleague")
    yield "forme des tableaux", not fautes, fautes

    # 3. après un achat, la page Finances déjà chargée garde l'ancien solde : la réponse la plus récente fait foi (u 29/12)
    charger(connexion, essai.captures(maintenant) + [("app_overview", "https://sixzeroleague.com/app", "https://sixzeroleague.com/api/notifications/mine",
                         {"status": 200, "method": "GET", "body": {"balance": 4321}}, essai.utc(maintenant))])
    donnees, erreurs = sz.lire(executer)
    soldes = [f["balance"] for f in donnees["finances"]]
    yield "solde lu sur la réponse la plus récente, pas sur la page Finances", soldes == [4321], (soldes, erreurs)

    # 4. étude du moteur : sans page de match, puis une saison (victoires, défaites, deux défenses, une feuille sans réglages)
    for quand, joues, feuilles in ((dt.datetime(2026, 12, 30, 0, 31, tzinfo=paris), 12, ()),
                                   (dt.datetime(2026, 12, 30, 0, 31, tzinfo=paris), 12, range(5, 13)),
                                   (dt.datetime(2027, 1, 17, 12, tzinfo=paris), 18, range(1, 19))):
        titre = f"étude, {len(feuilles)} feuilles sur {joues}"
        charger(connexion, essai.saison_captures(quand, joues, feuilles))
        lus, erreurs = etude.lire(executer)
        yield f"{titre} : aucune requête en échec", erreurs == {}, erreurs
        attendu = essai.saison_etude(quand, joues, feuilles)
        lus["notes"] = [n for n in lus["notes"] if n["player_id"] != essai.uid(99)]     # le joueur parti
        for l in (*lus["enregistres"], *lus["feuilles"], *lus["horaires"]):
            l.update({k: essai.utc(sz.instant(l[k])) for k in ("captured_at", "scheduled_at") if k in l})
        ecarts = {n: (trier(lus[n])[:1], trier(attendu[n])[:1]) for n in etude.REQUETES if trier(lus[n]) != trier(attendu[n])}
        yield f"{titre} : les vues rendent les données d'essai des tests de l'étude", not ecarts, ecarts
        donnees, _ = sz.lire(executer)
        with tempfile.TemporaryDirectory() as tmp:
            dites = sz.etude_du_jour(executer, donnees, quand, tmp)
            rapport = (Path(tmp) / "etude-me.md").read_text(encoding="utf-8")
        contexte = sz.contexte_etude(essai.saison_vues(quand, joues, feuilles), quand)
        yield f"{titre} : mêmes phrases que sans base", dites == etude.etudier(attendu, contexte, quand)[0], dites
        yield f"{titre} : rapport écrit", all(f"- {x}." in rapport for x in dites), rapport
        manque = [a for _, c, a in sz.construire(donnees, quand, etude=dites)["lignes"] if "pages de match" in a]
        yield f"{titre} : la demande de pages se vide match par match", (
            f"il en manque {joues - len(feuilles)} sur {joues}" in manque[0] if len(feuilles) < joues else manque == []), manque


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(pg_jetable.jouer(SQL, cas))

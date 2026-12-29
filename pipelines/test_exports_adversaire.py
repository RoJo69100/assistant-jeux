"""29/12 (utilisateur : « oui corrige, et tu devrais pas demander l'historique des matchs de Wrzos pour que tu me fasses une superbe fiche
tactique ? ») : les derniers matchs de l'adversaire absents de la base sont demandés avec leurs liens ; un aperçu n'est demandé qu'une fois.

  python -I pipelines/test_exports_adversaire.py   (données figées, sans base)
"""
import datetime as dt
import sys
import tempfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import etat_jour as ej  # noqa: E402
import plan_court as pc  # noqa: E402

MAINT = dt.datetime(2026, 12, 29, 8, 45)
CFG = {"matchs_adversaire": {"jours_avant": 3, "derniers": 10}, "matchs_ligue": {"plafond_jour": 5, "dossier": "exports-a-faire", "objectif_etude": 150}}
COLS_N = ["opponent", "day", "n"]
COLS_M = ["opponent", "day", "fixture_id", "match_day", "home_team", "away_team"]
MANQUANTS = [["Wrzos Zmigrod", "2026-12-30", "f28", "2026-12-28", "Tusinjani", "Wrzos Zmigrod"],
             ["Wrzos Zmigrod", "2026-12-30", "f16", "2026-12-16", "C.B.Granada", "Wrzos Zmigrod"]]
COLS_L = ["fixture_id", "match_day", "is_mine", "en_base", "home_team", "away_team", "kickoff"]
DONNEES = {"matchs_adversaire": (COLS_N, [["Wrzos Zmigrod", "2026-12-30", 16]]), "matchs_adversaire_manquants": (COLS_M, MANQUANTS),
           "matchs_ligue": (COLS_L, [["f28", "2026-12-28", False, False, "Tusinjani", "Wrzos Zmigrod", "18:00"],
                                     ["g28", "2026-12-28", False, False, "Garden City", "Naked Spartans", "18:00"]])}


def cas():
    with tempfile.TemporaryDirectory() as tmp:
        a = ej.matchs_adversaire(DONNEES, CFG, MAINT, base=tmp)
        t = a[0]["consigne"] if a else ""
        yield "adversaire bien fourni mais matchs récents absents : une ligne", len(a) == 1 and t.startswith(
            "exporte les 2 derniers matchs de ligue de Wrzos Zmigrod pas encore en base, notre adversaire du 30/12")
        rel = "outputs/basketvibe/exports-a-faire/adversaire-2026-12-29.md"
        yield "la ligne renvoie à la liste des liens", f"liste : {rel}" in t
        f = Path(tmp) / "exports-a-faire" / "adversaire-2026-12-29.md"
        texte = f.read_text(encoding="utf-8") if f.is_file() else ""
        yield "un lien par match manquant, date et équipes", "https://www.basketvibe.com/match/f28" in texte \
            and "https://www.basketvibe.com/match/f16" in texte and "16/12 C.B.Granada – Wrzos Zmigrod" in texte
        lig = ej.matchs_ligue(DONNEES, CFG, MAINT, base=tmp)
        yield "un match déjà demandé pour l'adversaire n'est pas redemandé pour l'étude", bool(lig) and "exporte les 1 matchs" in lig[0]["consigne"]
    yield "requête lue avec le plan", "silver.bv_fixtures" in ej.REQUETES.get("matchs_adversaire_manquants", "")

    porte = ["exporte l'aperçu du match contre Wrzos Zmigrod (30/12) : jamais exporté, seuil 24 h", "le Marché (toutes les pages)"]
    autres = ["Effectif de Wrzos Zmigrod (42.5 j)", "aperçu du match de ligue du 30/12 (aucune ligne adverse en base)",
              "fais le preset de l'adversaire (pour voir ses joueurs) puis exporte l'aperçu du match de ligue contre Wrzos Zmigrod (30/12) — échéance 30/12 19:45"]
    p, au = pc.fusionner_apercus(porte, autres)
    yield "un seul aperçu demandé par match", sum("aperçu" in x for x in p + au) == 1 and au == ["Effectif de Wrzos Zmigrod (42.5 j)"]
    yield "la ligne gardée dit de faire le preset d'abord, avec l'échéance", p[0].startswith("exporte l'aperçu du match contre Wrzos Zmigrod (30/12)") \
        and "preset de l'adversaire" in p[0] and "échéance 30/12 19:45" in p[0] and p[1] == porte[1]
    p, au = pc.fusionner_apercus([], autres[1:])
    yield "sans porte fermée : une seule ligne aussi", p == [] and len(au) == 1


def cas_match_joue():
    """29/12 (utilisateur : « pk tu m'as pas demander le match de barcelona ??? »)."""
    cols = ["competition_kind", "opponent", "coup_envoi_paris", "page_paris", "played"]
    d = {"etat_match": (cols, [["amical", "Barcelona Jaguars", "2026-12-29T08:00:00", None, False],
                               ["amical", "Vu", "2026-12-28T08:00:00", "2026-12-28T09:00:00", True],
                               ["amical", "Demain", "2026-12-30T08:00:00", None, False],
                               ["ligue", "Vieux", "2026-12-20T20:00:00", None, True]])}
    fini = dt.datetime(2026, 12, 29, 10, 30)
    r = pc.exports_matchs_joues(d, fini)
    yield "amical fini sans page : demandé, même si la base ne le sait pas joué", len(r) == 1 and "l'amical contre Barcelona Jaguars (29/12 08:00)" in r[0]
    yield "avant la fin du match : rien", pc.exports_matchs_joues(d, dt.datetime(2026, 12, 29, 8, 30)) == []
    yield "déjà demandé par une porte : pas deux fois", pc.exports_matchs_joues(d, fini, ["exporte la page du match de ligue contre Barcelona Jaguars"]) == []
    portes, autres = pc.liste_exports({}, None, MAINT.date(), MAINT)
    yield "sans données : aucune ligne inventée", not any("Barcelona" in x for x in portes + autres)


def cas_adversaires_amical():
    """29/12 (utilisateur : « l'amical tu fais plus les tests de la défense ?? »)."""
    cols = ["fixture_id", "competition_kind", "opponent", "day", "coup_envoi_paris", "played"]
    d = {"etat_match": (cols, [["a", "amical", "Bologna", "2026-12-30", "2026-12-30T08:00:00", False],
                               ["b", "amical", "Connus", "2026-12-30", "2026-12-30T09:00:00", False],
                               ["c", "amical", "Loin", "2027-01-01", "2027-01-01T08:00:00", False],
                               ["d", "ligue", "Wrzos", "2026-12-30", "2026-12-30T20:00:00", False]]),
         "adversaires_connus": (["fixture_id", "n"], [["b", 12]])}
    m = dt.datetime(2026, 12, 29, 11, 30)
    r = pc.exports_adversaires_amicaux(d, m)
    yield "amical de demain sans liste adverse : sa page est demandée, avant de saisir", len(r) == 1 \
        and "l'amical contre Bologna (30/12 08:00)" in r[0] and "défense" in r[0] and "avant de saisir" in r[0]
    yield "la ligne entre dans la liste des exports", any("Bologna" in x for x in pc.liste_exports({}, d, m.date(), m)[0])
    yield "liste adverse non lue : rien d'inventé", pc.exports_adversaires_amicaux({"etat_match": d["etat_match"]}, m) == []


def main() -> int:
    res = list(cas()) + list(cas_match_joue()) + list(cas_adversaires_amical())
    for nom, ok in res:
        print(("OK  " if ok else "KO  ") + nom)
    ko = sum(not ok for _, ok in res)
    print(f"{len(res) - ko}/{len(res)}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.exit(main())

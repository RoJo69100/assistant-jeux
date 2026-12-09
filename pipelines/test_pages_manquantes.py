"""Section « Pages de match manquantes » et « Matchs des 24 h » du plan court (09/12/2026).
Cas figés (sans base) puis cas réel (lecture seule) : tout match joué des 14 derniers jours sans page d'après-match en base
(aucun period-box dans silver.bv_fixture_api) apparaît dans la section.
Lancer : python -I pipelines/test_pages_manquantes.py [--sans-base]   (code 1 si un cas se trompe, 2 si la base est injoignable)
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan_court as pc  # noqa: E402

MAINT = dt.datetime(2026, 12, 9, 10, 30)
COLS = ["fixture_id", "competition_kind", "day", "opponent", "played", "coup_envoi_paris", "apercu_paris", "page_paris"]
ETAT = [["a", "amical", "2026-12-05", "Wrzos Zmigrod", True, "2026-12-05T08:00:00", None, None],
        ["b", "ligue", "2026-12-05", "Naked Spartans", True, "2026-12-05T20:00:00", "2026-12-04T14:53:00", None],
        ["c", "ligue", "2026-12-07", "BC KIT", True, "2026-12-07T20:00:00", None, "2026-12-09T10:22:00"],
        ["d", "amical", "2026-12-09", "Olala Parker", True, "2026-12-09T08:00:00", None, "2026-12-09T10:22:00"],
        ["e", "ligue", "2026-12-09", "BC Gelrode", False, "2026-12-09T20:00:00", "2026-12-09T10:21:00", None],
        ["f", "amical", "2026-12-10", "ZDANES BC", False, "2026-12-10T08:00:00", None, None],
        ["g", "amical", "2026-11-20", "Vieux", True, "2026-11-20T08:00:00", None, None]]


def donnees(vue="ok"):
    d = {"etat_match": (COLS, ETAT)}
    if vue == "ok":
        d["gold.bv_captures_manquantes"] = (["kind", "ref", "libelle", "day", "competition_kind", "manque", "age_j"],
                                            [["match", "a", "Wrzos Zmigrod", "2026-12-05", "amical", "quarts, play-by-play", None]])
    elif vue == "illisible":
        d["gold.bv_captures_manquantes"] = None
    return d


def test_ligue_d_abord_et_filet_etat_match():
    pm = pc.pages_manquantes(donnees(), MAINT)
    assert [(g, a) for g, _, a, _ in pm] == [("ligue", "Naked Spartans"), ("amical", "Wrzos Zmigrod")], pm
    assert pm[1][3] == "quarts, play-by-play"  # la vue donne le détail quand elle a la ligne


def test_vue_illisible_dite_et_liste_quand_meme():
    L = pc.lignes_pages_manquantes(donnees("illisible"), MAINT)
    assert any("illisible" in l for l in L) and any("Naked Spartans" in l for l in L) and any("Wrzos Zmigrod" in l for l in L), L


def test_rien_ne_manque():
    d = {"etat_match": (COLS, [ETAT[2], ETAT[3]])}
    assert pc.lignes_pages_manquantes(d, MAINT) == ["Pages de match manquantes (n'empêchent aucune fiche) :", "- aucune"]


def test_matchs_24h_une_ligne_chacun():
    L = pc.matchs_24h(donnees(), MAINT.date(), MAINT)
    assert L[0] == "Matchs des 24 h :" and len(L) == 3, L  # BC Gelrode 09/12 20:00 et ZDANES BC 10/12 08:00
    assert "BC Gelrode" in L[1] and "ZDANES BC" in L[2]
    assert all(("fiche" in l) or ("bloquée" in l) for l in L[1:]), L


def test_reel():
    """Base réelle, lecture seule : les matchs joués sans period-box en base sont tous dans la section."""
    import aujourdhui as au
    import heure_paris
    import sql as sqlmod
    maintenant = heure_paris.paris().replace(tzinfo=None)
    res = au.lire_tout(sqlmod.executer, requetes={k: au.REQUETES[k] for k in ("etat_match", "gold.bv_captures_manquantes")})
    d, err = res[0], res[1]
    if d.get("etat_match") is None:
        raise ConnectionError(f"base injoignable : {err.get('etat_match')}")
    cols, rows = sqlmod.executer(
        "select f.opponent, f.day, f.scheduled_at at time zone 'Europe/Paris' as ce from core.fixture f where f.game = 'basketvibe' "
        "and f.played and f.day >= (now() at time zone 'Europe/Paris')::date - 14 and not exists (select 1 from silver.bv_fixture_api a "
        "where a.fixture_id::text = f.fixture_id and a.part = 'period-box')")
    sans_page = [dict(zip(cols, r)) for r in rows]
    texte = "\n".join(pc.lignes_pages_manquantes(d, maintenant))
    manque = [f"{r['opponent']} ({r['day']})" for r in sans_page
              if f"{dt.date.fromisoformat(str(r['day'])[:10]):%d/%m} {r['opponent']}" not in texte
              and not (r["ce"] and pc.__import__("fraicheur").DUREE_MATCH + dt.datetime.fromisoformat(str(r["ce"])[:19]) > maintenant)]
    assert not manque, f"absents de la section : {manque}\n{texte}"
    print("   section réelle :", texte.replace("\n", " | "))


if __name__ == "__main__":
    echecs = 0
    for nom, f in sorted(globals().items()):
        if not nom.startswith("test_") or (nom == "test_reel" and "--sans-base" in sys.argv):
            continue
        try:
            f()
            print("OK ", nom)
        except AssertionError as e:
            echecs += 1
            print("ECHEC", nom, e)
        except ConnectionError as e:
            print("BASE", nom, e)
            sys.exit(2)
    sys.exit(1 if echecs else 0)

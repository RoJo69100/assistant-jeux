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


TECHNIQUE = ("gold.", "vue ", "illisible", "délai", "bv_", "period-box", "sql")


def test_vue_illisible_dite_en_clair_et_liste_quand_meme():
    """15/12 (utilisateur) : plus aucun texte d'erreur technique dans le plan ; la liste reste donnée (filet gold.bv_etat_match)."""
    L = pc.lignes_pages_manquantes(donnees("illisible"), MAINT, conseils=[])
    assert not [l for l in L if any(t in l.lower() for t in TECHNIQUE)], L
    assert "peut-être incomplète" in L[0] and any("Naked Spartans" in l for l in L) and any("Wrzos Zmigrod" in l for l in L), L


def test_une_phrase_par_page_15_12():
    """15/12 (utilisateur, section jugée inutile) : une phrase par page — laquelle, pourquoi elle manque, à quoi elle sert,
    obligatoire ou non. Amical du 12/12 jamais exporté, pas le dernier amical joué, aucun conseil ouvert : facultative."""
    etat = ETAT + [["h", "amical", "2026-12-07", "GAMIADES", True, "2026-12-07T08:00:00", None, None]]
    d = {"etat_match": (COLS, etat), "gold.bv_captures_manquantes": None}
    L = pc.lignes_pages_manquantes(d, MAINT, conseils=[])
    gam = next(l for l in L if "GAMIADES" in l)
    assert gam.startswith("- amical 07/12 GAMIADES : ") and "jamais exportée" in gam and "facultative" in gam \
        and "rien ne la lit aujourd'hui" in gam, gam
    lig = next(l for l in L if "Naked Spartans" in l)
    assert "jamais exportée" in lig and "obligatoire" in lig and "rapport de match" in lig, lig
    der = next(l for l in L if "Wrzos Zmigrod" in l)  # dernier amical joué avant le 09/12 ? non : Olala Parker (09/12) est plus récent
    assert "facultative" in der, der
    conseil = [{"id": "C-9", "statut": "ouvert", "match": {"competition": "amical", "jour": "2026-12-07", "adversaire": "GAMIADES"}}]
    gam = next(l for l in pc.lignes_pages_manquantes(d, MAINT, conseils=conseil) if "GAMIADES" in l)
    assert "conseil C-9" in gam and "facultative" in gam and "gold." not in gam, gam
    d2 = {"etat_match": (COLS, [r for r in etat if r[0] in ("a", "c")])}  # Wrzos Zmigrod seul amical joué : dernier amical
    der = next(l for l in pc.lignes_pages_manquantes(d2, MAINT, conseils=[]) if "Wrzos Zmigrod" in l)
    assert "obligatoire" in der and "fiche du prochain amical" in der and "fiche_amical" not in der, der


def test_rien_ne_manque():
    d = {"etat_match": (COLS, [ETAT[2], ETAT[3]])}
    assert pc.lignes_pages_manquantes(d, MAINT) == ["Pages de match manquantes (n'empêchent aucune fiche) :", "- aucune"]


def test_matchs_de_demain_soir_dans_le_plan():
    """29/12 (utilisateur : « tu m'as pas donné l'amical de demain ») : à 11:30, le match de demain 20:00 est listé avec sa fiche."""
    cols = ["fixture_id", "competition_kind", "opponent", "day", "coup_envoi_paris", "played"]
    d = {"etat_match": (cols, [["w", "ligue", "Wrzos Zmigrod", "2026-12-30", "2026-12-30T20:00:00", False],
                               ["x", "amical", "Apres", "2026-12-31", "2026-12-31T08:00:00", False]])}
    t = "\n".join(pc.matchs_24h(d, dt.date(2026, 12, 29), dt.datetime(2026, 12, 29, 11, 30)))
    assert "Wrzos Zmigrod" in t and "Apres" not in t, t


def test_matchs_24h_une_ligne_chacun():
    L = pc.matchs_24h(donnees(), MAINT.date(), MAINT)
    assert L[0] == "Matchs d’aujourd’hui et de demain :" and len(L) == 3, L  # BC Gelrode 09/12 20:00 et ZDANES BC 10/12 08:00
    assert "BC Gelrode" in L[1] and "ZDANES BC" in L[2]
    assert all(("fiche" in l) or ("bloquée" in l) for l in L[1:]), L


def test_reel():
    """Base réelle, lecture seule : les matchs joués sans page en base (period-box, ou play-by-play depuis le 22/12) sont tous dans la section."""
    import aujourdhui as au
    import fraicheur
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
        "where a.fixture_id::text = f.fixture_id and a.part in ('period-box', 'play-by-play'))")
    sans_page = [dict(zip(cols, r)) for r in rows]
    texte = "\n".join(pc.lignes_pages_manquantes(d, maintenant))
    manque = [f"{r['opponent']} ({r['day']})" for r in sans_page
              if f"{dt.date.fromisoformat(str(r['day'])[:10]):%d/%m} {r['opponent']}" not in texte
              and not (r["ce"] and fraicheur.DUREE_MATCH + dt.datetime.fromisoformat(str(r["ce"])[:19]) > maintenant)]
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

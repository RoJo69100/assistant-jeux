"""Une ligne par domaine dans le plan court, même quand il n'y a rien à faire, avec la preuve de ce qui a été examiné ; jamais le
silence (15/12/2026, consigne de l'utilisateur : transferts, entraînement et finances manquaient au que-faire du 15/12).
Cas figés, puis base réelle en lecture seule (--sans-base pour s'en passer).
  python -I pipelines/test_plan_court_domaines.py [--sans-base]   (code 1 si un cas se trompe, 2 si la base est injoignable)
"""
import datetime as dt
import sys
import time
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import plan_court as pc  # noqa: E402

JOUR, MAINT = dt.date(2026, 12, 15), dt.datetime(2026, 12, 15, 15, 42)
TECHNIQUE = ("gold.", "bv_", "illisible", "annonces_actives", "délai", "sql")


def dec(nom, decision, raison, plafond=None):
    return {"nom": nom, "poste": "PG", "age": 25.0, "note": 50.0, "prix": 1000.0, "fin": None, "decision": decision,
            "plafond": plafond, "motif": None, "raison": raison, "gain_fit": None}


def cas_transferts():
    inconnu = {"inconnu": "inconnu : annonces_actives illisible, aucun plafond d'achat", "decisions": {}}
    l = pc.ligne_transferts({"achats": inconnu})
    yield "15/12 : lecture des annonces en échec → « Transferts : non évalué », en clair", \
        l.startswith("Transferts : non évalué") and not any(t in l.lower() for t in TECHNIQUE), l
    perime = {"inconnu": "inconnu : export de 30 h, à refaire (Marché périmé dès 6 h)", "decisions": {}}
    l = pc.ligne_transferts({"achats": perime})
    yield "Marché périmé → non évalué avec l'âge de l'export", l.startswith("Transferts : non évalué") and "30 h" in l, l
    d = {str(i): dec(f"J{i}", "ignorer", "gain d'ajustement < 1,0 au poste") for i in range(5)}
    d["x"] = dec("Vieux", "ignorer", "31 ans ou plus")
    l = pc.ligne_transferts({"achats": {"inconnu": None, "decisions": d}})
    yield "rien à acheter → « rien », nombre d'annonces examinées et motifs comptés", \
        l.startswith("Transferts : rien") and "6 annonces du Marché examinées" in l and "5 × gain d'ajustement" in l \
        and "1 × 31 ans ou plus" in l, l
    d["y"] = dec("Achat", "acheter", "amélioration", plafond=60000)
    l = pc.ligne_transferts({"achats": {"inconnu": None, "decisions": d}})
    yield "une décision d'achat → comptée et renvoyée aux Décisions", "1 à acheter (Décisions)" in l and "7 annonces" in l, l
    l = pc.ligne_transferts({})
    yield "décisions d'achat absentes du plan → non évalué, jamais le silence", l.startswith("Transferts : non évalué"), l
    texte = pc.construire({"actions": [], "achats": inconnu}, {}, JOUR, MAINT, police="")
    yield "le plan court porte toujours une ligne Transferts", any(x.startswith("Transferts : ") for x in texte.splitlines()), texte


FH = (["weekly_salaries", "weekly_result_est"], [(251939, 170056)])
PROJ = (["season_end", "balance_end_projected", "tickets_left", "sponsor_left", "costs_left"], [("2026-12-21", 2125522, 262000, 80000, 411939)])


def cas_finances():
    res = {"actions": [], "capacite": 1783522.0,
           "garder": ["finances : seuil non atteint (résultat hebdo estimé +170 056, la réduction de charges commence sous 0)"]}
    d = {"gold.bv_finance_health": FH, "gold.bv_finance_projection": PROJ}
    l = pc.ligne_finances(res, d)
    yield "15/12 : rien à faire → « Finances : rien » avec résultat hebdo, solde projeté et capacité restante", \
        l.startswith("Finances : rien") and "+170 056" in l and "2 125 522" in l and "21/12" in l and "1 783 522" in l, l
    act = dict(res, actions=[(None, 1, "Finances : solde projeté au 21/12 de -5 000, sous une semaine de salaires (251 939)", "",
                              "gold.bv_finance_projection, gold.bv_finance_health")])
    l = pc.ligne_finances(act, d)
    yield "une action de finances → reprise telle quelle", l == "Finances : solde projeté au 21/12 de -5 000, sous une semaine de salaires (251 939)", l
    l = pc.ligne_finances({"actions": [(None, 3, "il me manque gold.bv_finance_health (délai) — export Finances", "", "")]},
                          {"gold.bv_finance_health": None})
    yield "finances illisibles → non évalué, en clair", l.startswith("Finances : non évalué") \
        and not any(t in l.lower() for t in TECHNIQUE), l
    texte = pc.construire(dict(res, achats={"inconnu": None, "decisions": {}}), d, JOUR, MAINT, police="")
    yield "le plan court porte toujours une ligne Finances", any(x.startswith("Finances : ") for x in texte.splitlines()), texte


EXPORTS = ["ecran", "dernier_paris"]


def cas_entrainement():
    """15/12 : la page Entraînement du 15/12 10:24 n'a lancé aucun rapport — l'événement du dimanche 13/12 04:00 sortait de l'horizon
    de 48 h (60 h à 15:42, aucun jours_decision) : plus de ligne d'état, plus de générateur, rien au plan depuis le 30/11."""
    import tempfile
    import etat_jour as ej
    cfg = ej.charger_config()
    ev = {"type": "entrainement", "id": "entrainement-2026-12-13", "quand": dt.datetime(2026, 12, 13, 4, 0), "maj_at": None,
          "page_at": dt.datetime(2026, 12, 15, 10, 24), "saisi": False, "fiche": None}
    yield "15/12 15:42 : le traitement du 13/12 non saisi reste dans l'horizon (jours_decision)", ej.dans_horizon(ev, cfg, MAINT), ""
    ligne = ej.etat_evenement(ev, cfg, MAINT)
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        (base / "briefs").mkdir()
        prevus = ej.agents_a_lancer([ligne], cfg, base, JOUR)
        yield "sans rapport de la semaine : le rapport d'entraînement est lancé", \
            [(e["agent"], e["statut"]) for e in prevus] == [("rapport_entrainement", "a_lancer")], prevus
        (base / "briefs" / "2026-12-15-entrainement.md").write_text(
            "# Rapport\n\n## 1. Fiche de saisie (aujourd'hui, ordre de l'écran) : aucun changement\n\n| a |\n", encoding="utf-8")
        ev2 = dict(ev, fiche=ej.fiche_entrainement(base, dt.date(2026, 12, 16), dt.date(2026, 12, 13)))
        prevus = ej.agents_a_lancer([ej.etat_evenement(ev2, cfg, MAINT + dt.timedelta(days=1))], cfg, base, dt.date(2026, 12, 16))
        yield "rapport de la semaine présent : pas de nouveau rapport le lendemain (déjà fait)", \
            [e["statut"] for e in prevus] == ["deja_fait"], prevus
        don = {"gold.bv_exports_state": (EXPORTS, [("Entraînement", "2026-12-15T10:24:01")])}
        l = pc.ligne_entrainement(don, JOUR, MAINT, base)
        yield "rapport de la semaine → verdict et date du rapport", l.startswith("Entraînement : aucun changement") and "15/12" in l, l
        (base / "briefs" / "2026-12-15-entrainement.md").unlink()
        l = pc.ligne_entrainement(don, JOUR, MAINT, base)
        yield "page exportée après le traitement, aucun rapport → non évalué + commande du générateur", \
            l.startswith("Entraînement : non évalué") and "13/12" in l and "rapport_entrainement_basketvibe.py" in l, l
        don = {"gold.bv_exports_state": (EXPORTS, [("Entraînement", "2026-12-11T10:24:01")])}
        l = pc.ligne_entrainement(don, JOUR, MAINT, base)
        yield "page antérieure au traitement → non évalué, exporte la page Entraînement", \
            l.startswith("Entraînement : non évalué") and "exporte la page Entraînement" in l, l
        texte = pc.construire({"actions": [], "achats": {"inconnu": None, "decisions": {}}}, don, JOUR, MAINT, police="", base=base)
        yield "le plan court porte toujours une ligne Entraînement", any(x.startswith("Entraînement : ") for x in texte.splitlines()), texte


def cas_reel():
    """Base réelle : la lecture des annonces du Marché (annonces_actives) répond dans le délai et donne le joueur de chaque annonce
    comme core.market_listing (15/12 : sous-requête corrélée sur une vue, 18,8 s seule, « statement timeout » en parallèle)."""
    import aujourdhui as auj
    import sql as sqlmod
    t = time.time()
    try:
        cols, rows = sqlmod.executer(auj.REQUETES["annonces_actives"])
    except SystemExit as e:
        yield f"annonces_actives répond ({e})", False, ""
        return
    duree = time.time() - t
    yield f"annonces_actives répond en {duree:.1f} s (< 8 s)", duree < 8, ""
    _, ref = sqlmod.executer("select listing_id, player_id from core.market_listing where game = 'basketvibe'")
    joueurs = {}
    for lid, pid in ref:
        joueurs.setdefault(str(lid), set()).add(pid)
    r = [dict(zip(cols, x)) for x in rows]
    faux = [x["name"] for x in r if x["player_id"] is not None and x["player_id"] not in joueurs.get(str(x["auction_id"]), set())]
    absents = [x["name"] for x in r if x["player_id"] is None and joueurs.get(str(x["auction_id"]))]
    yield f"joueur de chaque annonce = core.market_listing ({len(r)} annonces)", not faux and not absents, f"{faux} {absents}"


CAS = [cas_transferts, cas_finances, cas_entrainement]

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cas = CAS + ([] if "--sans-base" in sys.argv else [cas_reel])
    echecs, n = 0, 0
    for c in cas:
        try:
            for nom, ok, preuve in c():
                n += 1
                echecs += not ok
                print(("OK " if ok else "ECHEC "), nom, "" if ok else f"— {preuve}")
        except ConnectionError as e:
            print("BASE", e)
            sys.exit(2)
        except Exception as x:  # noqa: BLE001 — une fonction absente est un échec
            n += 1
            echecs += 1
            print("ECHEC", c.__name__, type(x).__name__, x)
    print(f"{n - echecs}/{n}")
    sys.exit(1 if echecs else 0)

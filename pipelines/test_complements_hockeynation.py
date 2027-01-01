"""Les trois blocs du 29/12 dans le plan Hockey Nation (échange L3/L4, recruteurs, joueurs visés) : quoi qu'il arrive à leurs lectures, le plan
sort en entier, à l'heure, avec une ligne qui le dit. Sans base. python -I pipelines/test_complements_hockeynation.py"""
import contextlib
import datetime as dt
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forme_commune  # noqa: E402
import aujourdhui_hockeynation as hn  # noqa: E402
import test_aujourdhui_hockeynation as th  # noqa: E402
import test_echange_hockeynation as te  # noqa: E402
import test_essai_lignes_hockeynation as tl  # noqa: E402
import test_recruteurs_hockeynation as tr  # noqa: E402

SOIR = dt.datetime(2026, 11, 6, 18, 0)  # jour du relevé figé
TITRES = (("Huaraz Lamas : ", "Échange L3/L4"), ("Recruteurs",), ("Échanges demandés", "Þórsson : "))  # 30/12 : une ligne par joueur visé, sans titre
AUTRES = ("News : ", "Finances", "À exporter pour demain : ", "[Détail](")  # dans la forme commune à tous les jeux (forme_hockeynation)


@contextlib.contextmanager
def fichiers_du_29_12():
    """La décision et le joueur visé du 29/12, au lieu de ceux du dépôt, qui changeront."""
    garde, hn.ec.lire_cibles = hn.ec.lire_cibles, lambda: [te.CIBLE]
    pause, hn.transferts_en_pause = hn.transferts_en_pause, lambda: False  # 01/01 : ces tests portent sur les blocs, pas sur la pause
    try:
        with tl.decision_du_29_12():
            yield
    finally:
        hn.ec.lire_cibles, hn.transferts_en_pause = garde, pause


def plan_de_nuit(executer, temps="1"):
    """main() entier, avec cette base ; (que-faire écrit, secondes)."""
    garde, a_cote = hn.sqlmod.executer, hn.ds.a_cote
    hn.sqlmod.executer = executer
    hn.ds.a_cote = lambda ex, q: a_cote(ex, q, delai=1)
    debut = time.monotonic()
    try:
        with tempfile.TemporaryDirectory() as t, fichiers_du_29_12():
            th.executer_main(Path(t), ["--temps", temps], SOIR)
            return (Path(t) / f"que-faire-{SOIR.date()}.md").read_text(encoding="utf-8"), time.monotonic() - debut
    finally:
        hn.sqlmod.executer, hn.ds.a_cote = garde, a_cote


def muette(sql, params=None, relances=True):
    raise SystemExit("erreur SQL (https 500) : canceling statement due to statement timeout")


def pendue(sql, params=None, relances=True):
    if not relances:  # les lectures nouvelles seulement
        time.sleep(30)
    raise TimeoutError("The read operation timed out")


def bizarre(sql, params=None, relances=True):
    if not relances:
        return ["autre"], [(1,)]  # colonnes inattendues : le code du bloc casse
    raise SystemExit("base muette")


def lectures_en_echec():
    for nom, base in (("en erreur", muette), ("pendue", pendue), ("aux colonnes inattendues", bizarre)):
        for temps in ("1", "2"):
            q, s = plan_de_nuit(base, temps)
            yield f"base {nom}, temps {temps} : les autres blocs du plan sont tous là", all(x in q for x in AUTRES) and forme_commune.fautes(q) == []
            yield f"base {nom}, temps {temps} : chaque bloc nouveau est là et dit ce qui manque", all(any("à ce passage" in l and any(x in l for x in t) for l in q.splitlines()) for t in TITRES)
            yield f"base {nom}, temps {temps} : l'échange L3/L4 reste rappelé (ou son échec dit)", "À saisir dès maintenant" in q or base is bizarre
            yield f"base {nom}, temps {temps} : pas d'attente ({s:.1f} s)", s < 10
    essais = []

    def compte(sql, params=None, relances=True):
        essais.append(relances)
        raise SystemExit("muette")
    plan_de_nuit(compte)
    yield "lectures nouvelles : un seul essai chacune, les relances restent au plan", essais.count(False) == 4 and True in essais


def tout_va_bien():
    d = th.modifier(th.charger_frais(), "jeux", lambda l: l.append(tl.SUIVANT))
    d["maintenant"] = tl.MATIN
    d = th.modifier(d, "divers", lambda l: [x.update(v=json.dumps({**json.loads(x["v"]), "season_day": 4})) for x in l if x["k"] == "today"])
    v = [("scout", s) for s in tr.SIX] + [("budget", {"budget_left": 595000, "max_scouts": 8})] + [("choix", c) for c in tr.CHOIX]
    classe = [{**{k: None for k in te.classe()[0]}, **x, "pays": x.get("pays")} for x in tr.classe() + te.classe()]
    lus = {"saisies": (["captured_at", "lignes"], []), "recruteurs": (["k", "v"], [(k, json.dumps(x)) for k, x in v]),
           "classe": (list(classe[0]), [tuple(x.get(k) for k in classe[0]) for x in classe]), "cibles": (["nom"], [])}
    with fichiers_du_29_12():
        hn.complements(d, dt.date(2026, 12, 30), lus, {"R": te.R, "joueurs": te.JOUEURS, "annees": te.ANNEES})
    p = hn.plan_du_jour(d, dt.date(2026, 12, 30), [], "", dt.date(2026, 12, 28))
    q = p["que_faire"]
    yield "les trois blocs sont dans le plan", all(any(x in q for x in t) for t in TITRES) and "pas calculé" not in q
    yield "recruteurs : décidé", "On garde les 6 recruteurs" in q
    yield "joueur visé : une ligne, au rang où nous finirons sans doute (n° 5 au mieux, 30/12)", "- Þórsson, ils demandent ton 1er tour (n° 5) : refuse, propose ton 3e tour, au plus ton 2e." in q and sum(x.startswith("| Þórsson") for x in q.splitlines()) == 1
    yield "« Rien à saisir » ne contredit pas l'échange à saisir", "Rien à saisir." not in q
    yield "la comparaison complète est dans le détail, les exports restent la dernière ligne", "| n° 25 (tour 2) |" in p["temps2"] and \
        p["temps2"].splitlines()[-1].startswith("Exports à faire aujourd'hui : ")
    yield "format commun", th.forme.fautes_de(q, "hockeynation") == [] and th.forme.fautes_de(p["temps2"], "hockeynation") == []
    yield "aucun nom de table ni de vue dans le plan", not any(x in q for x in ("silver.", "gold.", "hn_"))


def exports_affiches(q):
    """Écrans du tableau « Exports à faire » tel qu'il s'affiche (forme commune du 30/12 : « | **Page** | Pourquoi | »)."""
    bloc = q.split("### Exports à faire", 1)[1].split("\n### ")[0] if "### Exports à faire" in q else ""
    return [l.split(" | ")[0][2:].replace("**", "") for l in bloc.splitlines() if l.startswith("| **")]


def nuit_du_30_12():
    """30/12 : main() entier, début de saison lu, sur les relevés de la nuit : ce qui est encore ouvert décide des exports."""
    import test_debut_saison_hockeynation as tds
    nuit, garde = dt.datetime(2026, 12, 30, 0, 11), (hn.sqlmod.executer, hn.ds.lire, hn.ds.lire_refus, hn.lire_decisions, th.charger_frais)

    def une_nuit(saison, coachs, releves):
        d, _ = th.saison_28(4, releves, jeux=[th.match_a_venir("HUA", "2026-12-30T17:00:00", "Eclipse")])
        th.charger_frais = lambda: {k: v for k, v in d.items() if k not in ("ouverts", "maintenant")}
        hn.sqlmod.executer, hn.ds.lire, hn.ds.lire_refus = muette, lambda: saison, lambda: []
        hn.lire_decisions = lambda donnees, jour, fait: donnees.setdefault("ouverts", {}).update(coachs=coachs) or ["Coachs, aucun meilleur : tous"]
        with tempfile.TemporaryDirectory() as t, fichiers_du_29_12(), th.nations(False):
            dit = th.executer_main(Path(t), ["--temps", "1"], nuit)
            return dit, (Path(t) / "que-faire-2026-12-30.md").read_text(encoding="utf-8")
    try:
        ouverte = tds.donnees(offres=tds.OFFRES, negos=[tds.CONTE], nouvelles=[tds.dit("Antonio Conte", "2026-12-29T18:00:00")], potentiel=tds.P)
        dit, q = une_nuit(ouverte, "4 refus : coachs libres à revoir", th.RELEVES_30_12)
        rangs = exports_affiches(q)
        yield "nuit du 30/12, plan entier : les cinq exports", rangs == ["News du club", "Coach Center", "Contract talks, puis Salary cap", "Roster", "Free Agent Center"]
        yield "nuit du 30/12 : début de saison calculé, Frenzy dite finie", "début de saison (" not in dit and "Frenzy finie" in q and "réponses dans les News" in q
        yield "nuit du 30/12 : l'entraînement attend le Roster d'après la Frenzy", "on attend que les joueurs qui changent d'équipe aient bougé" in q
        reglee = tds.donnees(offres=[], negos=[tds.CONTE], potentiel=tds.P)  # négociation ouverte, aucune News : rien à demander
        dit, q = une_nuit(reglee, None, {**th.RELEVES_30_12, hn.ds.RECHERCHE: "2026-12-29T23:30:00"})
        rangs = exports_affiches(q)
        yield "tout est tranché, plan entier : News du club seulement", rangs == ["News du club"] and "début de saison (" not in dit
    finally:
        hn.sqlmod.executer, hn.ds.lire, hn.ds.lire_refus, hn.lire_decisions, th.charger_frais = garde


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cas = [x for g in (lectures_en_echec, tout_va_bien, nuit_du_30_12) for x in g()]
    for nom, ok in cas:
        print(("OK  " if ok else "ECHEC ") + nom)
    print(f"{sum(ok for _, ok in cas)}/{len(cas)}")
    sys.exit(0 if all(ok for _, ok in cas) else 1)

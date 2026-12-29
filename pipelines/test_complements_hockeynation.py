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
TITRES = ("### Huaraz Lamas : échange L3/L4", "### Recruteurs", "### Échanges demandés")
AUTRES = ("News : ", "Finances", "**exports de demain**", "Détail : ")  # dans la forme commune à tous les jeux (forme_hockeynation)


@contextlib.contextmanager
def fichiers_du_29_12():
    """La décision et le joueur visé du 29/12, au lieu de ceux du dépôt, qui changeront."""
    garde, hn.ec.lire_cibles = hn.ec.lire_cibles, lambda: [te.CIBLE]
    try:
        with tl.decision_du_29_12():
            yield
    finally:
        hn.ec.lire_cibles = garde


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
            yield f"base {nom}, temps {temps} : chaque bloc nouveau est là et dit ce qui manque", all(x in q for x in TITRES) and \
                sum(q.count(x) for x in ("non lu à ce passage", "non lue à ce passage", "pas calculé à ce passage")) == 3
            yield f"base {nom}, temps {temps} : l'échange L3/L4 reste rappelé (ou son échec dit)", "pas encore saisi" in q or base is bizarre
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
    yield "les trois blocs sont dans le plan", all(x in q for x in TITRES) and "pas calculé" not in q
    yield "recruteurs : décidé", "On garde les 6 recruteurs" in q
    yield "joueur visé : une ligne", sum(x.startswith("| Þórsson") for x in q.splitlines()) == 1
    yield "« Rien à saisir » ne contredit pas l'échange à saisir", "Rien à saisir." not in q
    yield "la comparaison complète est dans le détail, les exports restent la dernière ligne", "| n° 22 (tour 2) |" in p["temps2"] and \
        p["temps2"].splitlines()[-1].startswith("Exports à faire aujourd'hui : ")
    yield "format commun", th.forme.fautes_de(q, "hockeynation") == [] and th.forme.fautes_de(p["temps2"], "hockeynation") == []
    yield "aucun nom de table ni de vue dans le plan", not any(x in q for x in ("silver.", "gold.", "hn_"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cas = [x for g in (lectures_en_echec, tout_va_bien) for x in g()]
    for nom, ok in cas:
        print(("OK  " if ok else "ECHEC ") + nom)
    print(f"{sum(ok for _, ok in cas)}/{len(cas)}")
    sys.exit(0 if all(ok for _, ok in cas) else 1)

"""30/12 : le plan du jour refait en entier sur les données du 30/12, une remarque de l'utilisateur par groupe de cas.

  python -I pipelines/test_suivi_hockeynation.py           (code 1 si un cas est faux)
  python -I pipelines/test_suivi_hockeynation.py --voir    (affiche le que-faire du 30/12)

Sans base : pipelines/jeu_essai/hockeynation/plan-2026-12-30.json (sa clé « source » dit ce qui est réel) et les deux fiches du même jour ; main() tourne pour de
vrai, sa mémoire est écrite dans un dossier jetable.
"""
import contextlib
import copy
import datetime as dt
import io
import json
import re
import sys
import tempfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import aujourdhui_hockeynation as hn  # noqa: E402
import forme  # noqa: E402
import forme_commune as fc  # noqa: E402
import suivi_hockeynation as sv  # noqa: E402
import test_aujourdhui_hockeynation as th  # noqa: E402
import test_echange_hockeynation as te  # noqa: E402
import test_recruteurs_hockeynation as tr  # noqa: E402

ESSAI = ICI / "jeu_essai" / "hockeynation"
D = json.loads((ESSAI / "plan-2026-12-30.json").read_text(encoding="utf-8"))
FICHES = {"PRO": (ESSAI / "plan-2026-12-30-pro.md").read_text(encoding="utf-8"), "HUA": (ESSAI / "plan-2026-12-30-huaraz-lamas.md").read_text(encoding="utf-8")}
MATIN, SOIR, DEMAIN = dt.datetime(2026, 12, 30, 10, 55), dt.datetime(2026, 12, 30, 18, 30), dt.datetime(2026, 12, 31, 10, 55)
MOY = {"reussite": 0.107, "sup": 0.18, "inf": 0.82, "n": 304}  # moyennes affichées le 30/12
SUIVI = {"restent": {"Stampfli": "2026-12-28", "Carpentier": "2026-12-28"}, "demandes": {}, "arrivees": [{"nom": "Jóhannesson", "depuis": "2026-12-30"}], "refus": {r["nom"]: "2026-12-29" for r in D["refus"] if r["quand"] < "2026-12-30"}}


def tableaux(x):
    """Les données du passage, au format des lectures : {nom: (colonnes, lignes)}."""
    d = th.charger_frais()
    export = [(k, json.dumps({**json.loads(v), "dernier_paris": "2026-12-30T09:07:00", "age_h": 2}, ensure_ascii=False)) for k, v in d["divers"][1] if k == "export"]
    d["divers"] = (["k", "v"], export + [(k, json.dumps(v, ensure_ascii=False)) for k, v in x["divers"]])
    d["jeux"] = (list(x["jeux"][0]), [tuple(j.values()) for j in x["jeux"]])
    d["plan"] = (["team_level", "ordre", "joueur", "competence", "coach", "marge", "age", "note"], [tuple(r) for r in x["plan"]])
    d["scouts"], d["cibles"] = (["scout", "nb_total"], [tuple(r) for r in x["scouts"]]), (["scout", "categorie", "rang", "joueur", "poste", "nation", "rapports"], [tuple(r) for r in x["cibles"]])
    d["details"], d["gardiens"] = (d["details"][0], []), (d["gardiens"][0], [])
    return d


def saison(x):
    R = te.R
    return {"R": R, "joueurs": x["joueurs"], "annees": [hn.projection.annee(x["joueurs"], n, R) for n in range(R["saisons"] + 1)], "marge": 3723000, "offres": x["offres"], "libres": [], "elc": {},
            "choix": te.CHOIX, "tournoi": x["tournoi"], "negos": x["negos"], "nouvelles": x.get("nouvelles", []), "potentiel": {j["nom"]: j["pot_max"] for j in x["joueurs"]}}


@contextlib.contextmanager
def a_la_place(*echanges):
    """[(objet, nom, valeur)] le temps d'un passage."""
    garde = [(o, n, getattr(o, n)) for o, n, _ in echanges]
    for o, n, v in echanges:
        setattr(o, n, v)
    try:
        yield
    finally:
        for o, n, v in garde:
            setattr(o, n, v)


def passage(dossier, temps, quand=MATIN, x=None, fait=""):
    """main() entier ; (affiché, fichier du jour, mémoire). dossier : le même d'un passage à l'autre."""
    x, dossier = x or D, Path(dossier)
    memoire, equipes, pages = dossier / "suivi-plan.json", dossier / "etat-equipes.json", dossier / "pages.json"
    if not memoire.exists():
        memoire.write_text(json.dumps(x.get("suivi", SUIVI), ensure_ascii=False), encoding="utf-8")
    equipes.write_text(json.dumps({"equipes": x.get("connus") or {eq: {j["nom"]: [j["nom"], j["note"], j["pot_max"]] for j in D["joueurs"] if j["equipe"] == eq} for eq in sv.CLUB}},
                                  ensure_ascii=False), encoding="utf-8")
    pages.write_text(json.dumps({eq: {"url": f"https://claude.ai/artifact/{eq}", "titre": f"Lineup {eq}", "empreinte": hn.ft.empreinte(t)} for eq, t in x.get("fiches", FICHES).items()}), encoding="utf-8")
    (dossier / f"fait-{quand.date()}.md").write_text(fait, encoding="utf-8")
    (dossier / "briefs").mkdir(exist_ok=True)
    (dossier / "briefs" / "2026-12-30-tactique-pro.md").write_text(FICHES["PRO"], encoding="utf-8")
    classe = [{"pays": None, **c} for c in te.classe(True)]
    decision = {"date": "2026-12-29", "raison": "échange L3/L4 décidé le 29/12", "cases": {"L3 LW": "a"}, "noms": {"L3": "Stepanova - Peralta - Jansone", "L4": "Tillmann - Bazarbaev - Hammer"},
                "verdict": "annuler", "juge_le": "2026-12-30", "motif": "l'écart ne tient pas sur les matchs suivants (31-19 aux tirs)"}
    par_requete = {hn.rc.Q_CLASSE.format(jour1="2026-12-27"): (list(classe[0]), [tuple(c.values()) for c in classe]),
                   hn.rc.Q_RECRUTEURS: (["k", "v"], [(k, json.dumps(v)) for k, v in [("scout", s) for s in tr.SIX] + [("budget", {"budget_left": 573000, "max_scouts": 8})] + [("choix", c) for c in te.CHOIX]])}
    sortie = io.StringIO()
    sortie.reconfigure = lambda **k: None
    d = tableaux(x)
    with a_la_place((hn, "BASE", dossier), (hn, "JOURNAL", dossier / "journal.md"), (hn, "PAGES", pages), (hn.auj, "lire_tout", lambda *a, **k: (d, {}, 1)), (hn.rmh, "ecrire", lambda *a, **k: []),
                    (hn.heure_paris, "paris", lambda utc=None: quand), (sys, "argv", ["x", "--temps", str(temps)]), (hn.sv, "FICHIER", memoire), (hn.ee, "SUIVI", equipes), (hn.ft, "BRIEFS", dossier / "briefs"),
                    (hn.sqlmod, "executer", lambda q, *a, **k: par_requete.get(q, (["k"], []))), (hn.ds, "lire", lambda: saison(x)), (hn.ds, "moyennes_match", lambda tous: MOY), (hn.ds, "lire_refus", lambda: copy.deepcopy(x["refus"])),
                    (hn.dh, "lire", lambda roster, en_route, refus: {**copy.deepcopy(x["coachs"]), "roster": {"players": []}, "en_route": [], "refuses": [r["nom"] for r in refus if r["role"] != "Joueur"]}), (hn.ec, "lire_cibles", lambda: x["cibles_echange"]),
                    (hn.ec, "garder_fiches", lambda *a, **k: None), (hn, "lire_priorite", lambda: []), (hn.ft, "lire_decision", lambda eq: decision if eq == "HUA" else None),
                    (hn, "fiches_du_jour", lambda *a: (x.get("fiches", FICHES), {})), (hn, "fiche_saison_due", lambda *a: None), contextlib_sortie(sortie)):
        with contextlib.redirect_stderr(io.StringIO()):
            hn.main()
    return sortie.getvalue(), (dossier / f"que-faire-{quand.date()}.md").read_text(encoding="utf-8"), json.loads(memoire.read_text(encoding="utf-8"))


def contextlib_sortie(sortie):
    return sys, "stdout", sortie


def seul(temps=2, quand=MATIN, x=None, fait="", suivi=None):
    """Un passage sans suite."""
    with tempfile.TemporaryDirectory() as t:
        return passage(t, temps, quand, {**(x or D), **({"suivi": suivi} if suivi else {})}, fait)


def change(**k):
    """Le 30/12, avec ces clés changées ; une fonction reçoit une copie de la valeur."""
    x = copy.deepcopy(D)
    for cle, v in k.items():
        x[cle] = v(x[cle]) if callable(v) else v
    return x


def partie(t, titre):
    """Un bloc du que-faire ; « Exports à faire » à l'étape 1 : tout ce qui s'affiche avant son détail."""
    if titre == fc.EXPORTS and "à exporter**" in t:
        return t.split("<!-- détail")[0]
    return t.split(f"### {titre}\n")[1].split("\n### ")[0] if f"### {titre}\n" in t else ""


def lignes_de(t, mot):
    return [l for l in t.splitlines() if mot in l]


def le_plan():
    """Le que-faire du 30/12 en entier : forme, longueur, aucune contradiction."""
    with tempfile.TemporaryDirectory() as t:
        vu, fichier, _ = passage(t, 2)
        grande = (Path(t) / "fiche-2026-12-30.md").read_text(encoding="utf-8")  # 30/12 : cases et ordres sont dans la grande fiche
    haut = fichier.split(fc.SEPARATION)[0]
    yield "passage sans lecture en échec", "Vues illisibles" not in vu, vu[-400:]
    yield "forme commune et fiche des quatre équipes respectées", fc.fautes(haut) == [] and forme.fautes_de(haut, "hockeynation") == [], (fc.fautes(haut), forme.fautes_de(haut, "hockeynation"))
    corps = [l for l in haut.splitlines() if l.strip()]
    yield "13. court : 50 lignes au plus, 3 tableaux (exports, à faire, à décider), aucun tableau de cases, d'entraînement, de prolongations ni de matchs", \
        len(corps) <= 50 and sum(l.startswith("|---") for l in corps) == 3 and not any(x in haut for x in ("| Case |", "| Rang |", "| Joueur | Décision |", "| Match |")), len(corps)
    ailleurs = fichier.split(fc.SEPARATION)[1] + grande
    yield "13. rien n'est perdu : cases, ordres, prolongations, scouts et 7 jours de Huaraz sont sous le trait ou dans la fiche", \
        all(x in ailleurs for x in ("Gabriel Jasiński", "Lukas Arnold", "| Rang | Joueur |", "| Antonio Conte | accepte si", "| Scout | Mission |", "| 26/12 01:45 | Coeur d'Alene Goats |")), \
        [x for x in ("Gabriel Jasiński", "Lukas Arnold", "| Rang | Joueur |", "| Antonio Conte | accepte si", "| Scout | Mission |", "| 26/12 01:45 | Coeur d'Alene Goats |") if x not in ailleurs]


def huaraz():
    """1 et 11."""
    page = "Page du match Huaraz Lamas contre Miami Lightning (30/12)"
    with tempfile.TemporaryDirectory() as t:
        un, _, memoire = passage(t, 1, MATIN)
        yield "1. match fini sans résultat : la page du match, jamais le programme", f"| **{page}** | résultat et analyse, demandé une seule fois |" in un and "rogramme de Huaraz" not in un, partie(un, fc.EXPORTS)
        yield "1. la demande est notée", "miami" in memoire["demandes"], memoire
        encore = passage(t, 1, MATIN + dt.timedelta(minutes=10))[0]
        yield "1. même étape relancée dans la demi-heure : la demande reste affichée", page in encore, partie(encore, fc.EXPORTS)
        deux, trois = passage(t, 2, MATIN + dt.timedelta(minutes=25))[0], passage(t, 1, DEMAIN)[0]
        yield "1. jamais redemandé : ni à l'étape 2, ni le lendemain", "Miami" not in partie(deux, fc.EXPORTS) and "Miami" not in partie(trois, fc.EXPORTS), partie(trois, fc.EXPORTS)
    pas_fini = seul(1, dt.datetime(2026, 12, 30, 18, 30), change(jeux=lambda js: [{**j, "passe": False, "modifiable": False} if j["game_id"] == "eclipse" else j for j in js if j["game_id"] != "miami"]))[0]
    yield "1. un match commencé il y a 1 h 30 n'est pas « sans résultat »", "Eclipse" not in partie(pas_fini, fc.EXPORTS) and "programme" not in partie(pas_fini, fc.EXPORTS).lower(), partie(pas_fini, fc.EXPORTS)
    releve = lambda dv: [[k, {**v, "dernier_paris": "2026-12-30T09:10:00"}] if k == "programme" else [k, v] for k, v in dv]  # noqa: E731
    deja = seul(1, MATIN, change(divers=releve))[0]
    yield "1. programme déjà exporté après la fin du match : plus aucune demande", "Miami" not in partie(deja, fc.EXPORTS) and "Huaraz" not in partie(deja, fc.EXPORTS), partie(deja, fc.EXPORTS)

    f = partie(seul()[0], fc.FAIRE)
    yield "11. match du jour, composition déjà bonne : sa ligne, avec le lien", "| 🟩 **Composition** | Huaraz Lamas contre Little Egypt Eclipse, aujourd'hui 17:00 : ta composition est déjà la bonne, rien à saisir ([la composition](https://claude.ai/artifact/HUA)) |" in f, f
    veille = partie(seul(2, MATIN - dt.timedelta(days=1), change(jeux=lambda js: [j for j in js if j["game_id"] != "miami"]))[0], fc.FAIRE)
    yield "11. la veille aussi", "Huaraz Lamas contre Little Egypt Eclipse, demain 17:00 : ta composition est déjà la bonne" in veille, veille
    une = FICHES["HUA"].replace("| L3 LW | Paulina Tillmann | Paulina Tillmann | note 71", "| 🔁 L3 LW | Paulina Tillmann | Nina Stepanova | note +2, END 0 — sort Paulina Tillmann, entre Nina Stepanova (note 73", 1)
    f = partie(seul(x=change(fiches={**FICHES, "HUA": une}))[0], fc.FAIRE)
    yield "11. une case à changer avant 16:00 : 🟥, le nombre et le lien", re.search(r"\| 🟥 \*\*Composition\*\* \| Huaraz Lamas contre Little Egypt Eclipse, 17:00 — avant 16:00 : 1 case à changer", f), f
    tard = seul(2, dt.datetime(2026, 12, 30, 16, 30), change(jeux=lambda js: [{**j, "modifiable": False} if j["game_id"] == "eclipse" else j for j in js]))[0]
    yield "11. trop tard pour changer : la ligne reste et le dit", "Huaraz Lamas contre Little Egypt Eclipse, aujourd'hui 17:00 : trop tard pour changer, la composition enregistrée joue" in tard, partie(tard, fc.FAIRE)
    m = partie(seul()[0], fc.MATCHS)
    yield "11. après le match : le résultat et une phrase utile", "le 28/12 contre Litija Turtles : victoire 2-0, gagnée par le gardien (tirs 21-28)" in m, m


def coachs_et_contrats():
    """2, 3 et 4."""
    un, deux = seul(1)[0], seul(2)[0]
    yield "2. quatre refus lus dans les News : Coach Center pour en choisir de nouveaux, et la raison le dit", "| **Coach Center** | 4 refus : coachs libres à revoir |" in un, partie(un, fc.EXPORTS)
    yield "2. ceux qui ont refusé ne sont ni « offre faite » ni attendus", not any(n in partie(deux, p) for n in ("Kangassalo", "Rask") for p in (fc.DECIDER, fc.DEMAIN)), partie(deux, fc.DEMAIN)
    attend = seul(x=change(refus=[]))[0]
    yield "2. offres sans réponse : Coach Center n'est pas demandé, les réponses attendues sont dites", "Coach Center" not in partie(attend, fc.EXPORTS) and "Simo Kangassalo" in partie(attend, fc.DEMAIN), partie(attend, fc.EXPORTS)
    with tempfile.TemporaryDirectory() as t:
        passage(t, 2, MATIN)
        lendemain = passage(t, 2, DEMAIN)[0]
        yield "2. les mêmes refus ne sont pas redits le lendemain", "- Refus reçus : coachs Boatwright, Kangassalo, Rask, Hasler ; agents libres" in deux and "Refus reçus" not in lendemain, partie(lendemain, fc.MATCHS)
    yield "3. négociations ouvertes, aucune News d'un joueur : Contract talks n'est pas demandé", "Contract talks" not in un, partie(un, fc.EXPORTS)
    repond = seul(1, x=change(nouvelles=[{"joueur": "Antonio Conte", "quand": "2026-12-30T09:00:00"}]))[0]
    yield "3. une News dit que Conte a répondu : demandé, avec son nom", "| **Contract talks**, puis Salary cap | Conte : réponse à ton offre |" in repond, partie(repond, fc.EXPORTS)
    vu, fichier, _ = seul()
    yield "4. sans contre-offre : ni ligne ni montant, le tableau reste au détail", "rolongation" not in vu and "4 420 000" not in vu and "| Antonio Conte | accepte si 4 420 000 $" in fichier, partie(vu, fc.DECIDER)
    offres = lambda ns: [{**n, "releve": "2026-12-30T09:10:00", **({"tours": 2, "demande": d, "ans": 5} if (d := {"Antonio Conte": 4300000, "Gerard Burns": 2500000, "Aaron Carpentier": 700000}.get(n["nom"])) else {}),  # noqa: E731
                                 **({"statut": "waiting_for_gm", "humeur": "happy"} if n["nom"] == "Aaron Carpentier" else {})} for n in ns]
    d = lignes_de(seul(x=change(negos=offres))[0], "**Prolongations**")
    yield "4. contre-offres reçues : une ligne par joueur, accepte, refuse ou relance à X", [l.split(" | ")[1].rstrip(" |") for l in d] == [
        "Contre-offre de Antonio Conte : accepte", "Contre-offre de Gerard Burns : relance à 1 940 000 $, 2 ans au plus", "Contre-offre de Aaron Carpentier : refuse"], d


def un_seul_effectif():
    """5 et 12."""
    with tempfile.TemporaryDirectory() as t:
        vu, fichier, memoire = passage(t, 2)
        grande = (Path(t) / "fiche-2026-12-30.md").read_text(encoding="utf-8")
    f, bas = partie(vu, fc.FAIRE), fichier.split(fc.SEPARATION)[1]
    yield "5. Jóhannesson arrivé en PRO : dans quelle équipe le bouger, et pourquoi", "Bouge Kristinn Jóhannesson (LW, 20 ans, 59) de PRO en U21 : il n'a pas de place dans la composition PRO |" in f, f
    libre = seul(suivi={**SUIVI, "restent": {}})[0]
    d = lignes_de(libre, "En trop en PRO")
    yield "5. « en trop » suit la composition : Arnold joue, il n'y est pas ; Jóhannesson a déjà sa ligne", len(d) == 1 and "Stampfli" in d[0] and "Carpentier" in d[0] and "Arnold" not in d[0] and "Jóhannesson" not in d[0], d
    yield "5. « on attend, ils restent en PRO » (28/12) : plus redemandé", "En trop" not in vu and "Restent en PRO sans jouer, tu as dit d'attendre : Stampfli (RW, 52), Carpentier (RD, 47)." in bas, lignes_de(fichier, "Stampfli")
    ordres = {eq: grande.split(f"## Entraînement {eq}\n")[1].split("\n## ")[0] for eq in ("PRO", "FRM", "U21")}  # 30/12 : les listes sont dans la grande fiche
    equipe = {eq: [sv.court(j["nom"]) for j in D["joueurs"] if j["equipe"] == eq and "Jóhannesson" not in j["nom"]] for eq in ordres}
    equipe["U21"].append("Jóhannesson")
    yield "5. chaque ordre d'entraînement a toute son équipe : Arnold, Jasiński, Arhosuo, van Hoorn, Krenn, et Jóhannesson en U21", \
        all(n in ordres[eq] for eq, noms in equipe.items() for n in noms) and "Jóhannesson" not in ordres["PRO"], [(eq, n) for eq, noms in equipe.items() for n in noms if n not in ordres[eq]]
    yield "5. le rang 1 est là même s'il ne change pas (Jasiński)", "| 1 | Jasiński |" in ordres["PRO"], ordres["PRO"][:300]
    yield "5. les effectifs sont d'accord : aucune alerte", "ne sont pas d'accord" not in vu, vu[:300]
    faux = seul(x=change(plan=lambda p: [r for r in p if r[2] not in ("Arhosuo", "van Hoorn")]))[0]
    yield "5. un joueur absent d'une liste : le plan le dit au lieu de l'oublier", "Les effectifs ne sont pas d'accord" in faux and "Arhosuo : dans l'effectif FRM, pas dans son entraînement" in faux and "van Hoorn : dans l'effectif U21" in faux, faux[:500]
    with tempfile.TemporaryDirectory() as t:
        passage(t, 2, MATIN)
        reste = passage(t, 2, DEMAIN)[0]
        yield "5. pas encore bougé : la ligne revient le lendemain", "Bouge Kristinn Jóhannesson" in reste, partie(reste, fc.FAIRE)
        place = lambda js: [{**j, "equipe": "U21"} if "Jóhannesson" in j["nom"] else j for j in js]  # noqa: E731
        fait_ = passage(t, 2, DEMAIN, change(joueurs=place, plan=lambda p: [["U21", 99, *r[2:]] if r[2] == "Jóhannesson" else r for r in p]))[0]
        yield "5. bougé : plus rien à en dire", "Jóhannesson" not in fait_, lignes_de(fait_, "Jóhannesson")
    neuf = {"nom": "Karl Neuf", "equipe": "FRM", "age": 25, "poste": "C", "postes": ["C"], "note": 53, "pot_max": 60, "elc": False, "fin_de_contrat": False}
    avec = change(joueurs=lambda js: js + [neuf], plan=lambda p: p + [["FRM", 12, "Neuf", "END", "Skaug", 5, 25, 53]])
    with tempfile.TemporaryDirectory() as t:
        jour1, jour2 = passage(t, 2, MATIN, avec)[0], passage(t, 2, DEMAIN, avec)[0]
        yield "5. arrivé dans la bonne équipe : dit une fois, jamais deux", "Karl Neuf (C, 25 ans, 53) reste en FRM" in jour1 and "Karl Neuf" not in jour2, lignes_de(jour2, "Neuf")
    fort = seul(x={**avec, "joueurs": [{**j, "note": 60} if j["nom"] == "Karl Neuf" else j for j in avec["joueurs"]]})[0]
    yield "5. arrivé en FRM mais nettement meilleur qu'un joueur aligné en PRO : monte-le", "Bouge Karl Neuf (C, 25 ans, 60) de FRM en PRO : il vaut 60, Jasiński qui joue vaut 54" in fort, lignes_de(fort, "Neuf")
    dite = seul(quand=SOIR, fait="- 14:00 — lineup PRO saisie, 24 cases (déclaré par l'utilisateur).\n")[0]
    yield "composition PRO déclarée saisie : plus demandée", "24 cases" not in dite and "En trop" not in dite, partie(dite, fc.FAIRE)
    yield "12. les quatre équipes ont leur ligne : U17 inchangé, avec la date", "| 🟩 **Entraînement** | U17 : ordre inchangé, déjà saisi le 28/12 |" in f and re.search(r"Cases à changer : \d+ en PRO, \d+ en FRM, \d+ en U21", f), f


def scouts_et_calendrier():
    """6 et 7."""
    vu, fichier, _ = seul()
    bas = fichier.split(fc.SEPARATION)[1]
    yield "6. un scout libre : sa cible, une ligne", "| 🟧 **Jeunes** | Place Darren McDonald sur n° 6 Dennis Grewal (RD) |" in vu and vu.count("McDonald") == 1, lignes_de(vu, "McDonald")
    t = bas.split("### Scouts\n")[1].split("\n### ")[0]
    yield "6. une seule liste : les six scouts, leur mission et leur prochaine cible", bas.count("Darren McDonald") == 1 and len([l for l in t.splitlines() if l.startswith("| ")]) == 7 \
        and "| Darren McDonald | libre | n° 6 Dennis Grewal | RD | n° 10 Keith Heathcote, n° 98 Ed Parrott |" in t and "| Frank Löffler | encore 6 jours | — |  | n° 56 Jona Straub |" in t, t
    yield "6. une seule raison pour l'ordre", t.count("Ordre : ") == 1 and "joueurs à voir" not in fichier, t
    tous = seul(x=change(divers=lambda dv: [v for v in dv if not (v[0] == "news" and v[1]["type"] == "scoute")] + [
        ["mission", {"scout": "Darren McDonald", "day": "2026-12-30", "reste": 6}]]))[0]
    yield "6. tous en mission : aucune ligne à faire", "Place " not in tous and "McDonald" not in tous, lignes_de(tous, "McDonald")
    yield "7. « Début des missions de scouting » sans action : pas d'alerte", "🟥 Aujourd'hui" not in vu and "Début des missions de scouting" not in vu and "Début des missions de scouting" in bas, vu[:300]
    frenzy = seul(x=change(divers=lambda dv: [[k, {**v, "today_events": "J3 (30/12) : Premières réponses des coachs ; Free Agent Frenzy (offres jusqu'à 1 h avant)", "next_event": "frenzy", "next_event_paris": "2026-12-30T21:00:00"}] if k == "today" else [k, v]
                                              for k, v in dv]))[0]
    yield "7. un événement où il y a quelque chose à faire : l'alerte dit quoi et avant quand", "🟥 Aujourd'hui : fais tes dernières offres aux agents libres avant 20:00" in frenzy, frenzy[:400]


def echanges():
    """8, 9 et 10."""
    vu, fichier, _ = seul()
    d = partie(vu, fc.DECIDER)
    t = [l for l in d.splitlines() if "Þórsson" in l]
    yield "8. Þórsson : une ligne, on attend, à partir de quel rang, l'hypothèse dite", len(t) == 1 and "Þórsson : on attend, il t'intéresse. Je donnerais ton 1er tour s'il tombe au n° " in t[0] \
        and "Tu es n° 2 aujourd'hui, la saison n'a pas commencé : je compte entre n° 5 et n° 15." in t[0], t
    s = [l for l in d.splitlines() if "Sveinbjörnsson" in l]
    yield "9. Sveinbjörnsson : réponse attendue, une ligne, aucun tableau", len(s) == 1 and "tu as demandé quel joueur ils veulent. Écris-moi le nom, je te réponds oui ou non." in s[0] and "Propose d'abord" not in fichier, s
    voulu = lambda nom: next(l for l in seul(x=change(cibles_echange=lambda cs: [{**c, "joueur_voulu": nom} if c["nom"] == "Sveinbjörnsson" else c for c in cs]))[0].splitlines() if "Sveinbjörnsson contre" in l)  # noqa: E731
    non, oui = voulu("Hrdlička"), voulu("Bashirian")
    yield "9. le nom donné : non, pourquoi, et la contre-proposition", "Sveinbjörnsson contre Petr Hrdlička : non, " in non and "Contre-propose " in non, non
    yield "9. le nom donné : oui", "Sveinbjörnsson contre Tejay Bashirian : oui, accepte" in oui, oui
    yield "10. l'échange L3/L4 annulé n'est plus dans le que-faire", "L3/L4" not in vu and "annulé le 30/12" in fichier and "Ce que j'apprends" not in vu, partie(vu, fc.ETUDE)
    yield "10. aucun code dans ce qui s'affiche", not re.search(r"\b(?:L-0|C-0|gold\.|silver\.|hn_|END −|waiting_for)", vu), vu


def main() -> int:
    ko = n = 0
    for f in GROUPES:
        for nom, ok, detail in f():
            n, ko = n + 1, ko + (not ok)
            print("OK   " if ok else "ECHEC", nom, "" if ok else f": {str(detail)[:900]}")
    print(f"{n - ko}/{n}")
    return 1 if ko else 0


GROUPES = (le_plan, huaraz, coachs_et_contrats, un_seul_effectif, scouts_et_calendrier, echanges)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--voir" in sys.argv:
        print(seul()[1])
        sys.exit(0)
    sys.exit(main())

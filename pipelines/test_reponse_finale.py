"""Test de pipelines/reponse_finale.py (28/12/2026) : la réponse finale du passage = UN tableau d'actions et les liens des fiches, jamais
les compositions ni les consignes. Sans base.
  python -I pipelines/test_reponse_finale.py   (code 1 si un cas se trompe)"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forme  # noqa: E402
import forme_commune  # noqa: E402
import horizon_saisie  # noqa: E402
import reponse_finale as rf  # noqa: E402
import table_transferts as tt  # noqa: E402

MAINT = dt.datetime(2026, 12, 28, 11, 20)
JOUR = MAINT.date()
FICHES = Path(__file__).resolve().parent.parent / "outputs" / "basketvibe" / "briefs"
LIGUE = "briefs/2026-12-27-tactique-sierra-nevada-28-12.md"
AMICAL = "briefs/2026-12-28-tactique-amical-bologna-ravens-30-12.md"
ETATS = [
    {"type": "match", "genre": "ligue", "evenement": "ligue contre Sierra Nevada, 28/12", "fiche": LIGUE, "echeance": dt.datetime(2026, 12, 28, 19, 45)},
    {"type": "match", "genre": "amical", "evenement": "amical contre Barcelona Jaguars (29/12)", "fiche": "briefs/2026-12-27-tactique-amical-barcelona-jaguars-29-12.md",
     "echeance": dt.datetime(2026, 12, 29, 7, 45)},
    {"type": "match", "genre": "amical", "evenement": "amical lointain", "fiche": "briefs/x.md", "echeance": dt.datetime(2026, 12, 31, 7, 45)},
    {"type": "enchere", "evenement": "enchère", "fiche": None, "echeance": None},
]
COURT = ("# BasketVibe — 28/12 11:20\n\nExports à faire : aucun\n\nDécisions :\n- voir le tableau Transferts ci-dessous\n\n"
         "Entraînement : aucun changement : vérifie l'écran (rapport du 27/12)\nFinances : rien — résultat hebdomadaire estimé +159 285\n")
RANGS = [("🟧 IMPORTANT", "Jin-woo Tan", "police d'abord (dossier.py puis agent police) ; enchère seulement avec ton accord écrit"),
         ("🟧 IMPORTANT", "Stefan Đurić", "Police : ne pas acheter en l'état ; aucune enchère ; exporte sa page aujourd'hui (profil et enchère)"),
         ("🟧 IMPORTANT", "Marco Damiani", "enchère max 900 000 (fin 18:40) ; police : oui ; enchère seulement avec ton accord écrit"),
         ("🟩 SUIVI", "Écarté 1", "écarté : prix au-dessus de l'enchère max")]
AGENTS = "Agents : 3 lancés sur 5 prévus — tactique lancé → briefs/x.md"


def rendu(**k):
    args = dict(jour=JOUR, maintenant=MAINT, court=COURT, etats=ETATS, rangs_marche=RANGS, agents=AGENTS,
                non_lances=["agent police non lancé : plafond atteint"], git="poussé sur main",
                a_saisir_aujourdhui=horizon_saisie.a_saisir_aujourdhui, lien_plan="[outputs/basketvibe/que-faire-2026-12-28.md](https://x/y)",
                exports_avant=["le Marché (toutes les pages) : export de 23 h"], exports_apres=["Match de ligue : box du match contre X (21/12)"])
    args.update(k)
    return rf.construire(**args)


def cas():
    court_sg = COURT.replace("- voir le tableau Transferts ci-dessous", "- voir le tableau Transferts ci-dessous\n- Édouard Leroy (PG, 17 ans) : signer — test Solid, potentiel 6 : PS 52,2 → 61,5 à 4 saisons")
    ts = rf.construire(JOUR, MAINT, court_sg, [], [], AGENTS, [], "poussé sur main", horizon_saisie.a_saisir_aujourdhui)
    yield "académie (31/12) : « signer » un prospect testé, en rouge, dans À faire", \
        any("🟥" in l and "Leroy" in l and "signer" in l.lower() for l in ts.splitlines()), ts
    tm = rf.construire(JOUR, MAINT, COURT, [], [], AGENTS, [], "poussé sur main", horizon_saisie.a_saisir_aujourdhui,
                       exports_apres=["Les 4 matchs de la ligue d'hier (étude du moteur)"])
    tab_faire = tm.split("### À faire")[1].split("###")[0] if "### À faire" in tm else ""
    yield "export des matchs pour le moteur (31/12) : dans À faire, pas « quand tu as le temps »", \
        "4 matchs de la ligue" in tab_faire and "Quand tu as le temps" not in tm, tm
    court_ac = COURT.replace("- voir le tableau Transferts ci-dessous", "- voir le tableau Transferts ci-dessous\n- Édouard Leroy (PG, 17 ans) : tester — TSP max 496, besoin de poste 50.1")
    ta = rf.construire(JOUR, MAINT, court_ac, [], [], AGENTS, [], "poussé sur main", horizon_saisie.a_saisir_aujourdhui)
    yield "académie (31/12) : « tester » le prospect, en rouge, dans À faire", \
        any("🟥" in l and "Leroy" in l and "tester" in l.lower() for l in ta.splitlines()), ta
    t = rendu()
    tabs = forme.tableaux(t)
    yield "trois tableaux à deux colonnes : exports, actions, décisions", [x[0] for x in tabs] == [["page", "pourquoi"], ["sujet", "action"], ["sujet", "ma proposition"]], [x[0] for x in tabs]
    yield "la même forme que les autres jeux", forme_commune.fautes(t) == [], forme_commune.fautes(t)
    yield "aucune faute de forme (forme.py, un seul tableau, pas d'écran)", rf.fautes(t) == [], rf.fautes(t)
    yield "jamais les compositions ni les consignes", not any(m in t for m in ("Écran 1", "Écran 2", "Écran 3", "Off. focus", "Agress.", "| Q1 |", "Focus défensif")), t
    yield "le lien de la fiche de ligue est dans le tableau, l'échéance 19:45 aussi", \
        "https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/basketvibe/briefs/2026-12-27-tactique-sierra-nevada-28-12.md" in t and "28/12 19:45" in t, t
    yield "la fiche de l'amical du lendemain 07:45 est un lien (match de demain préparé aujourd'hui)", "29/12 07:45" in t and "barcelona-jaguars-29-12.md" in t
    yield "un amical hors de l'horizon de saisie n'y est pas", "amical lointain" not in t
    yield "ligue : 🟥 URGENT et l'export de la page du match sauvegardé", any(l.startswith("| 🟥 **Composition** |") and "exporte la page du match sauvegardé" in l
                                                                          for l in t.splitlines())
    # 30/12 (« s'ils ne sont pas achetés je m'en fous d'eux » ; « Damiani à acheter mais pas contrôlé ? ta réponse doit être définitive »)
    yield "transferts : le contrôlé est à décider ; ni refusé, ni écarté, ni pas encore contrôlé", \
        "Marco Damiani : enchère max 900 000" in t.split(forme_commune.DECIDER)[1] and not any(n in t for n in ("Jin-woo Tan", "Stefan Đurić", "Écarté 1")), t
    r = rendu(rangs_marche=RANGS + [("🟩 SUIVI", tt.RENFORTS, "Norkus C 60,3, +7,1 dans notre cinq, 2 000 000 (fin 16:20), prix trop haut")])
    yield "les renforts trop chers restent dans le fichier du jour", "Norkus" not in r and rf.fautes(r) == [], r
    yield "exports en tête, le Marché dit simplement", 0 < t.index("| **Marché**, toutes les pages |") < t.index("| Sujet | Action |"), t
    yield "entraînement et finances sans action : une seule ligne, en bas", "Rien à signaler : " in t and "entraînement" in t.split("Rien à signaler : ")[1] \
        and "finances" in t.split("Rien à signaler : ")[1] and "**Finances**" not in t, t
    lignes = [l for l in t.split("| Sujet | Action |")[1].split("\n\n")[0].splitlines()[2:]]
    yield "tri : les 🟥 d'abord", ["🟥" in l for l in lignes] == sorted(("🟥" in l for l in lignes), reverse=True), lignes
    fin = t.rstrip().splitlines()
    yield "en bas : l'agent non lancé et le lien du détail, jamais la ligne des agents ni git quand tout va bien", \
        fin[-2].startswith("🟧 Agent police non lancé") and fin[-1].startswith("[Détail](") and "Agents :" not in t and "git :" not in t, fin[-3:]
    yield "git en échec : dit", "échec" in rendu(git="échec du push"), ""
    p = rendu(etats=[dict(ETATS[0], perimee="effectif du 25/12, périmé")])
    yield "fiche pas refaite : la dernière est à saisir, avec la seule vérification utile ; jamais « périmée »", \
        "saisis la dernière" in p and "aucun joueur du cinq n'est blessé" in p and "sierra-nevada-28-12.md" in p and "périmé" not in p, p
    vide = rendu(etats=[], rangs_marche=[], court="", exports_avant=[], exports_apres=[])
    yield "rien d'ouvert : une ligne le dit, jamais un tableau vide", forme_commune.fautes(vide) == [] and "Rien à saisir aujourd'hui." in vide and not forme.tableaux(vide), vide
    # 30/12 : ce que j'apprends se lit sans connaître les statistiques
    a = lambda *x, **k: rendu(appris=list(x), **k).split("### Ce que j'apprends")[1].split("[Détail]")[0]  # noqa: E731
    b = a("conseils jugés : 2 pas suivis", "fautes/36, un cran de Off. focus : plus établi (+0,38 [−0,04 ; +0,89])", "points par tir, un cran de Tir : établi (−0,06 [−0,12 ; −0,01])",
          etude=["Focus Intense ou Lock, moteur v6 : 1 cibles sur 12, pas encore assez pour conclure."])
    b += a("défense, zone Perimeter, réussite adverse à 3 : établi (−2,7 [−5,0 ; −0,5])", "défense, focus normal, tirs / 36 : établi (+0,5 [+0,1 ; +1,0])",
           etude=["Focus Intense ou Lock, moteur v5 : 7 cibles sur 12, pas encore assez pour conclure."])
    yield "appris : en français, sans intervalle, rien quand on ne peut pas conclure", all(x in b for x in (
        "- Focus offensif, un cran de plus : +0,38 faute provoquée pour 36 min, ce n’est plus sûr", "- Tir, un cran de plus : −0,06 point par tir, c’est sûr",
        "- Défense zone Perimeter : −2,7 % de réussite adverse à 3 points, c’est sûr", "- Défense focus normal : +0,5 tir pour 36 min, c’est sûr", "- Conseils jugés : 2 pas suivis")) \
        and not any(x in b for x in ("[−", "[+", "pas encore assez", "cibles sur")), b
    # le contrôle refuse une réponse avec deux tableaux ou une composition
    deux = t + "\n\n| Joueur | Poste | Q1 |\n|---|---|---|\n| Bonnet | SG | SG |\n"
    yield "contrôle : un tableau étranger refusé", bool(rf.fautes(deux)), rf.fautes(deux)
    compo = t + "\n### Écran 1 — Composition\n"
    yield "contrôle : un écran de fiche refusé", any("composition ou consigne" in f for f in rf.fautes(compo)), rf.fautes(compo)


def main() -> int:
    ko = 0
    for nom, ok, *detail in cas():
        print(("OK   " if ok else "ECHEC"), nom, *([] if ok else detail))
        ko += not ok
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

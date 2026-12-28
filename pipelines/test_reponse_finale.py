"""Test de pipelines/reponse_finale.py (28/12/2026) : la réponse finale du passage = UN tableau d'actions et les liens des fiches, jamais
les compositions ni les consignes. Sans base.
  python -I pipelines/test_reponse_finale.py   (code 1 si un cas se trompe)"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forme  # noqa: E402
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
    t = rendu()
    tabs = forme.tableaux(t)
    yield "un seul tableau, colonnes Priorité | Catégorie | Action", len(tabs) == 1 and tabs[0][0] == ["priorite", "categorie", "action"], t
    yield "aucune faute de forme (forme.py, un seul tableau, pas d'écran)", rf.fautes(t) == [], rf.fautes(t)
    yield "jamais les compositions ni les consignes", not any(m in t for m in ("Écran 1", "Écran 2", "Écran 3", "Off. focus", "Agress.", "| Q1 |", "Focus défensif")), t
    yield "le lien de la fiche de ligue est dans le tableau, l'échéance 19:45 aussi", \
        "https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/basketvibe/briefs/2026-12-27-tactique-sierra-nevada-28-12.md" in t and "28/12 19:45" in t, t
    yield "la fiche de l'amical du lendemain 07:45 est un lien (match de demain préparé aujourd'hui)", "29/12 07:45" in t and "barcelona-jaguars-29-12.md" in t
    yield "un amical hors de l'horizon de saisie n'y est pas", "amical lointain" not in t
    yield "ligue : 🟥 URGENT et l'export de la page du match sauvegardé", any(l.startswith("| 🟥 URGENT | Composition |") and "exporte la page du match sauvegardé" in l
                                                                          for l in t.splitlines())
    yield "transferts : les retenus et le refus de la police sont des actions, pas les écartés", \
        "Jin-woo Tan : police d'abord" in t and "Stefan Đurić : Police : ne pas acheter en l'état" in t and "Écarté 1" not in t, t
    r = rendu(rangs_marche=RANGS + [("🟩 SUIVI", tt.RENFORTS, "Norkus C 60,3, +7,1 dans notre cinq, 2 000 000 (fin 16:20), prix trop haut ; " + "x" * 200)])
    yield "renforts : la ligne est dans la réponse finale, entière", "Meilleurs renforts du Marché : Norkus C 60,3, +7,1" in r and "x" * 200 in r and rf.fautes(r) == [], r
    yield "police « ne pas acheter » : aucune enchère proposée, la page à exporter", \
        "aucune enchère" in t and "exporte sa page aujourd'hui" in t and "954" not in t
    yield "exports d'abord : 🟥 pour la porte, 🟩 pour le reste", "| 🟥 URGENT | Export | le Marché" in t and "| 🟩 SUIVI | Export | Match de ligue : box du match contre X" in t
    yield "entraînement et finances : une ligne 🟩 chacune", "| 🟩 SUIVI | Entraînement |" in t and "| 🟩 SUIVI | Finances |" in t
    pastilles = [l.split("|")[1].strip()[:1] for l in t.splitlines() if l.startswith("| 🟥") or l.startswith("| 🟧") or l.startswith("| 🟩")]
    yield "tri : 🟥 puis 🟧 puis 🟩", pastilles == sorted(pastilles, key=lambda p: "🟥🟧🟩".index(p)), pastilles
    fin = t.rstrip().splitlines()
    yield "sous le tableau : Agents, agents non lancés, Détail, git — dans cet ordre", \
        [l.split(" :")[0] for l in fin[-4:]] == ["Agents", "agent police non lancé", "Détail", "git"] and fin[-1] == "git : poussé sur main", fin[-4:]
    yield "fiche périmée : jamais saisie (🟥, « ne la saisis pas »)", \
        "fiche périmée, ne la saisis pas" in rendu(etats=[dict(ETATS[0], perimee="effectif du 25/12, périmé")]), ""
    vide = rendu(etats=[], rangs_marche=[], court="", exports_avant=[], exports_apres=[])
    yield "rien d'ouvert : une ligne « Question » dans le tableau (jamais un tableau vide)", "| 🟩 SUIVI | Question |" in vide and len(forme.tableaux(vide)) == 1, vide
    # le contrôle refuse une réponse avec deux tableaux ou une composition
    deux = t + "\n| Joueur | Poste | Q1 |\n|---|---|---|\n| Bonnet | SG | SG |\n"
    yield "contrôle : deux tableaux refusés", any("tableaux au lieu d'un seul" in f for f in rf.fautes(deux)), rf.fautes(deux)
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

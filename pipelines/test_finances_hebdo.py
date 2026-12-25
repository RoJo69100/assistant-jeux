"""25/12 (utilisateur : « pk tous les jours finances ? on a jamais dit ca ») : la porte des transferts demande la page Finances une
fois par semaine (capture postérieure au dernier dimanche 04:00), plus toutes les 24 h.
  python -I pipelines/test_finances_hebdo.py   (code 1 si un cas se trompe)
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fraicheur as fr  # noqa: E402

MAINT = dt.datetime(2026, 12, 25, 22, 0)  # vendredi ; dernier dimanche 04:00 = 20/12


def finances(vu):
    d = {"gold.bv_exports_state": (["ecran", "dernier_paris"], [(fr.FINANCES, vu), (fr.MARCHE, MAINT)])}
    return [m for m in fr.verifier(d, MAINT) if m["ecran"] == fr.FINANCES]


CAS = [
    ("capture de 31 h, après dimanche : pas demandée", not finances(dt.datetime(2026, 12, 24, 14, 30))),
    ("capture du dimanche 06:00 (5 jours) : pas demandée", not finances(dt.datetime(2026, 12, 20, 6, 0))),
    ("capture du samedi 19/12, avant le traitement : demandée", len(finances(dt.datetime(2026, 12, 19, 23, 0))) == 1),
    ("jamais exportée : demandée", len(finances(None)) == 1),
    ("aucun seuil en heures affiché", fr.seuil_h("transferts", "finances") is None),
]
for nom, ok in CAS:
    print(("OK    " if ok else "ÉCHEC ") + nom)
sys.exit(0 if all(ok for _, ok in CAS) else 1)

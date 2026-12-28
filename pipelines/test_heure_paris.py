"""Test de pipelines/heure_paris.py : fuseau réel et règle de secours (sans tzdata).

Lancer : python pipelines/test_heure_paris.py   (code 1 si un cas se trompe)
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heure_paris as h  # noqa: E402

U = lambda *a: datetime(*a, tzinfo=timezone.utc)  # noqa: E731

CAS = [
    ("hiver : UTC+1 (07/11 11:20 UTC)", h.paris(U(2026, 11, 7, 11, 20)).strftime("%H:%M"), "12:20"),
    ("été : UTC+2 (15/07 10:00 UTC)", h.paris(U(2026, 7, 15, 10, 0)).strftime("%H:%M"), "12:00"),
    ("règle : passage à l'été le 29/03/2026 01:00 UTC", str(h.decalage_regle(U(2026, 3, 29, 1, 0))), "2:00:00"),
    ("règle : veille du passage", str(h.decalage_regle(U(2026, 3, 29, 0, 59))), "1:00:00"),
    ("règle : retour à l'hiver le 25/10/2026 01:00 UTC", str(h.decalage_regle(U(2026, 10, 25, 1, 0))), "1:00:00"),
    ("règle : dernier dimanche d'octobre 2026", h.dernier_dimanche(2026, 10).strftime("%d"), "25"),
    ("ligne : jour et heure", h.ligne(U(2026, 11, 7, 11, 20))[:40], "Heure de Paris : samedi 07/11/2026 12:20"),
]

def _jour_fichier_a_00h01(utc):
    """28/12 (utilisateur : « les fichiers portent la date de Paris, pas la date UTC ») : le passage de 00:01 Paris tourne la veille en UTC ;
    horloge figée à `utc`, jour du plan (aujourdhui.heure_paris_naive), nom du fichier de la liste des exports et jour par défaut du
    dossier et de la police (heure_paris.aujourdhui) doivent tous porter la date de Paris."""
    import tempfile
    import aujourdhui as auj
    import passage_quotidien as pq
    vrai = h.paris
    h.paris = lambda u=None: vrai(utc)
    try:
        maintenant = auj.heure_paris_naive()
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            pq.sortie_exports(maintenant.date(), maintenant, ["le Marché (toutes les pages)"], [], base=d)
            fichiers = sorted(p.name for p in Path(d).iterdir())
        return maintenant.strftime("%d/%m %H:%M"), fichiers, str(h.aujourdhui())
    finally:
        h.paris = vrai


MODULES_DATES = ("police.py", "dossier.py", "decision.py", "menage.py", "valider_fiche_basketvibe.py", "vente_rotation.py", "contrat_core.py",
                 "me_veille.py", "etat_jour.py", "passage_quotidien.py", "aujourdhui.py", "plan_court.py", "table_transferts.py", "reponse_finale.py")


def _horloges_du_shell():
    """Lignes de code (hors commentaires) qui lisent la date du shell (UTC en cloud) au lieu de heure_paris.py."""
    import re
    res = []
    for m in MODULES_DATES:
        for i, l in enumerate((Path(__file__).resolve().parent / m).read_text(encoding="utf-8").splitlines(), 1):
            code = l.split("#", 1)[0]
            if re.search(r"\b(?:date|dt\.date|datetime|dt\.datetime)\.(?:today|now|utcnow)\(", code) and "tz" not in code and "timezone" not in code:
                res.append(f"{m}:{i}")
    return res


CAS += [
    ("aujourdhui hiver : 00:01 Paris = 23:01 UTC la veille", str(h.aujourdhui(U(2026, 12, 27, 23, 1))), "2026-12-28"),
    ("aujourdhui été : 00:01 Paris = 22:01 UTC la veille", str(h.aujourdhui(U(2026, 7, 14, 22, 1))), "2026-07-15"),
    ("aujourdhui hiver : 23:59 Paris = 22:59 UTC, même jour", str(h.aujourdhui(U(2026, 12, 28, 22, 59))), "2026-12-28"),
    ("aujourdhui été : 23:59 Paris = 21:59 UTC, même jour", str(h.aujourdhui(U(2026, 7, 14, 21, 59))), "2026-07-14"),
    ("hiver 00:01 : jour du plan, fichier exports et jour par défaut = Paris (28/12), pas UTC (27/12)",
     _jour_fichier_a_00h01(U(2026, 12, 27, 23, 1)), ("28/12 00:01", ["exports-2026-12-28.md"], "2026-12-28")),
    ("été 00:01 : jour du plan, fichier exports et jour par défaut = Paris (15/07), pas UTC (14/07)",
     _jour_fichier_a_00h01(U(2026, 7, 14, 22, 1)), ("15/07 00:01", ["exports-2026-07-15.md"], "2026-07-15")),
    ("aucune lecture de la date du shell dans les modules du passage (heure_paris.aujourdhui)", _horloges_du_shell(), []),
]

if __name__ == "__main__":
    echecs = 0
    for nom, obtenu, attendu in CAS:
        ok = obtenu == attendu
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom, "" if ok else f"→ {obtenu!r} au lieu de {attendu!r}")
    print(f"{len(CAS) - echecs}/{len(CAS)}")
    sys.exit(1 if echecs else 0)

"""Test de pipelines/porte_tests.py : liste des rouges connus et classement.

Lancer : python pipelines/test_porte_tests.py   (code 1 si un cas se trompe)
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import porte_tests as p  # noqa: E402


def liste(texte):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "l.txt"
        f.write_text(texte, encoding="utf-8")
        try:
            return p.rouges_connus(f)
        except ValueError:
            return "ERREUR"


R = {"a": {"ok": True}, "b": {"ok": False}, "c": {"ok": False}, "d": {"ok": True}}
C = p.classer(R, {"c": "x", "d": "y", "z": "w"})
CAS = [
    ("liste : nom, .py retiré, raison", liste("# t\n\nfoo.py : raison un\nbar : deux : trois\n"), {"foo": "raison un", "bar": "deux : trois"}),
    ("liste : sans raison refusée", liste("foo\n"), "ERREUR"),
    ("liste : raison vide refusée", liste("foo :  \n"), "ERREUR"),
    ("classement : nouveau rouge", C["nouveaux"], ["b"]),
    ("classement : rouge connu", C["connus"], ["c"]),
    ("classement : rouge connu guéri", C["gueris"], ["d"]),
    ("classement : connu sans fichier", C["absents"], ["z"]),
    ("liste du dépôt lisible", isinstance(p.rouges_connus(), dict), True),
]

if __name__ == "__main__":
    echecs = 0
    for nom, obtenu, attendu in CAS:
        ok = obtenu == attendu
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom, "" if ok else f"→ {obtenu!r} au lieu de {attendu!r}")
    print(f"{len(CAS) - echecs}/{len(CAS)}")
    sys.exit(1 if echecs else 0)

"""Tests de pipelines/jugement.py (point C, 15/12/2026), sur des dossiers temporaires : python -I pipelines/test_jugement.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def cas(j, racine: Path):
    (racine / "docs" / "jugements").mkdir(parents=True)
    f = racine / "docs" / "jugements" / "basketvibe.yaml"
    yield "série : fichier absent → fermée, « aucun jour jugé »", j.serie("basketvibe", 3, racine) == \
        (False, "docs/jugements/basketvibe.yaml : aucun jour jugé")
    code, msg = j.ajouter("basketvibe", "2026-12-13", {"juste": 5, "fausse": 0, "manquante": 0, "inutile": 1}, racine)
    yield "ajout : entrée écrite (lignes = justes + fausses + inutiles)", code == 0 and j.lire("basketvibe", racine) == [
        {"jour": "2026-12-13", "lignes": 6, "justes": 5, "fausses": 0, "manquantes": 0, "inutiles": 1}]
    code, msg = j.ajouter("basketvibe", "2026-12-13", {"juste": 1, "fausse": 0, "manquante": 0, "inutile": 0}, racine)
    yield "ajout : jour déjà jugé → refus, rien d'écrasé", code == 1 and "déjà jugé" in msg and len(j.lire("basketvibe", racine)) == 1
    code, msg = j.ajouter("basketvibe", "2026-12-14", {"juste": 1, "fausse": 0}, racine)
    yield "ajout : un des quatre comptes manque → refus", code == 1 and len(j.lire("basketvibe", racine)) == 1
    code, msg = j.ajouter("basketvibe", "2099-01-01", {"juste": 1, "fausse": 0, "manquante": 0, "inutile": 0}, racine)
    yield "ajout : jour futur → refus", code == 1
    ok, preuve = j.serie("basketvibe", 3, racine)
    yield "série : 1 jour jugé sur 3 → fermée", not ok and "1 jour jugé sur 3" in preuve
    j.ajouter("basketvibe", "2026-12-14", {"juste": 6, "fausse": 0, "manquante": 0, "inutile": 0}, racine)
    j.ajouter("basketvibe", "2026-12-15", {"juste": 4, "fausse": 0, "manquante": 0, "inutile": 2}, racine)
    ok, preuve = j.serie("basketvibe", 3, racine)
    yield "série : 13, 14, 15/12 sans fausse ni manquante → ouverte", ok and "du 13/12 au 15/12" in preuve
    yield "série : le fichier reste du YAML lisible avec son en-tête", f.read_text(encoding="utf-8").startswith("#")
    g = racine / "docs" / "jugements" / "hockeynation.yaml"
    for jour, fausse in (("2026-12-12", 0), ("2026-12-14", 0), ("2026-12-15", 0)):
        j.ajouter("hockeynation", jour, {"juste": 3, "fausse": fausse, "manquante": 0, "inutile": 0}, racine)
    ok, preuve = j.serie("hockeynation", 3, racine)
    yield "série : jours non consécutifs (12, 14, 15/12) → fermée", not ok and "consécutifs" in preuve
    j.ajouter("hockeynation", "2026-12-13", {"juste": 3, "fausse": 1, "manquante": 0, "inutile": 0}, racine)
    ok, preuve = j.serie("hockeynation", 3, racine)
    yield "série : une ligne fausse le 13/12 → fermée, jour cité", not ok and "13/12" in preuve
    ok, _ = j.serie("hockeynation", 2, racine)
    yield "série de 2 : 14 et 15/12 sans faute → ouverte", ok
    yield "série : entrées gardées dans l'ordre des jours", [e["jour"] for e in j.lire("hockeynation", racine)] == \
        ["2026-12-12", "2026-12-13", "2026-12-14", "2026-12-15"] and g.is_file()


def cas_cli(j):
    yield "cli : comptes lus « juste=N fausse=N manquante=N inutile=N »", \
        j.lire_comptes(["juste=5", "fausse=1", "manquante=0", "inutile=2"]) == {"juste": 5, "fausse": 1, "manquante": 0, "inutile": 2}
    try:
        j.lire_comptes(["juste=x"])
        refuse = False
    except ValueError:
        refuse = True
    yield "cli : compte non entier → refus", refuse
    racine = Path(__file__).resolve().parent.parent
    jb = j.lire("basketvibe", racine)  # 15/12 : premier jour jugé par l'utilisateur ; aucun jour antérieur (le passé n'est pas jugé)
    yield "dépôt : docs/jugements/basketvibe.yaml présent, aucun jour jugé avant le 15/12", \
        (racine / "docs" / "jugements" / "basketvibe.yaml").is_file() and all(e["jour"] >= "2026-12-15" for e in jb)
    yield "dépôt : docs/jugements/hockeynation.yaml présent et vide", j.lire("hockeynation", racine) == [] \
        and (racine / "docs" / "jugements" / "hockeynation.yaml").is_file()


def main():
    try:
        import jugement as j
    except ImportError as e:
        print(f"ECHEC  pipelines/jugement.py importable ({e})")
        print("0/1")
        return 1
    with tempfile.TemporaryDirectory() as d:
        jeux = list(cas(j, Path(d))) + list(cas_cli(j))
    echecs = 0
    for nom, ok in jeux:
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

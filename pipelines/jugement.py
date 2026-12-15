"""Jugement quotidien d'un que-faire par l'utilisateur (point C, 15/12/2026) → docs/jugements/<jeu>.yaml.

  python -I pipelines/jugement.py <jeu> AAAA-MM-JJ juste=N fausse=N manquante=N inutile=N   ajoute le jour jugé
  python -I pipelines/jugement.py <jeu> --serie N   code 0 si les N derniers jours jugés sont consécutifs, sans ligne
                                                     fausse ni manquante

juste : ligne du plan correcte et utile ; fausse : ligne qui aurait fait une erreur ; manquante : action qu'il fallait et que le
plan n'a pas donnée ; inutile : ligne correcte mais sans intérêt. lignes = justes + fausses + inutiles.
Un jour déjà jugé n'est jamais réécrit ; un jour futur est refusé. Tests : test_jugement.py.
"""
import argparse
import datetime as dt
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

RACINE = Path(__file__).resolve().parent.parent
COMPTES = ("juste", "fausse", "manquante", "inutile")
ENTETE = ("# Jugements du que-faire {jeu} par l'utilisateur (point C, 15/12/2026), une entrée par jour jugé.\n"
          "# Écrit par python -I pipelines/jugement.py {jeu} AAAA-MM-JJ juste=N fausse=N manquante=N inutile=N ; jamais à la main.\n"
          "# Le passé n'est pas jugé : la première entrée est le premier jour saisi par l'utilisateur.\n")


def fichier(jeu: str, racine: Path = RACINE) -> Path:
    return Path(racine) / "docs" / "jugements" / f"{jeu}.yaml"


def lire(jeu: str, racine: Path = RACINE) -> list:
    import yaml
    f = fichier(jeu, racine)
    if not f.is_file():
        return []
    jours = (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("jours") or []
    return [dict(e, jour=str(e["jour"])) for e in jours]


def lire_comptes(mots: list) -> dict:
    res = {}
    for m in mots:
        cle, _, val = m.partition("=")
        if cle not in COMPTES or not val.isdigit():
            raise ValueError(f"« {m} » : attendu juste=N fausse=N manquante=N inutile=N (N entier)")
        res[cle] = int(val)
    return res


def ajouter(jeu: str, jour: str, comptes: dict, racine: Path = RACINE) -> tuple:
    """(0, message) si l'entrée est ajoutée ; (1, raison) sinon, sans rien écrire."""
    try:
        d = dt.date.fromisoformat(jour)
    except ValueError:
        return 1, f"jour « {jour} » : attendu AAAA-MM-JJ"
    if d > dt.datetime.now(ZoneInfo("Europe/Paris")).date():
        return 1, f"{jour} : jour futur, rien n'est écrit"
    if set(comptes) != set(COMPTES):
        return 1, f"comptes attendus : {', '.join(c + '=N' for c in COMPTES)} ; reçus : {', '.join(sorted(comptes)) or 'aucun'}"
    jours = lire(jeu, racine)
    if any(e["jour"] == jour for e in jours):
        return 1, f"{jour} déjà jugé dans {fichier(jeu, racine).name} : rien n'est écrasé"
    e = {"jour": jour, "lignes": comptes["juste"] + comptes["fausse"] + comptes["inutile"], "justes": comptes["juste"],
         "fausses": comptes["fausse"], "manquantes": comptes["manquante"], "inutiles": comptes["inutile"]}
    jours = sorted(jours + [e], key=lambda x: x["jour"])
    f = fichier(jeu, racine)
    f.parent.mkdir(parents=True, exist_ok=True)
    corps = "".join("  - {" + ", ".join(f"{k}: {x[k]}" for k in ("jour", "lignes", "justes", "fausses", "manquantes", "inutiles"))
                    + "}\n" for x in jours)
    f.write_text(ENTETE.format(jeu=jeu) + "jours:\n" + corps, encoding="utf-8")
    return 0, f"{jeu} {jour} jugé : {e['lignes']} lignes, {e['justes']} justes, {e['fausses']} fausses, " \
              f"{e['manquantes']} manquantes, {e['inutiles']} inutiles"


def serie(jeu: str, n: int, racine: Path = RACINE) -> tuple:
    """(ouverte, preuve) : les n derniers jours jugés sont consécutifs et n'ont aucune ligne fausse ni manquante."""
    nom = f"docs/jugements/{jeu}.yaml"
    jours = lire(jeu, racine)
    if not jours:
        return False, f"{nom} : aucun jour jugé"
    if len(jours) < n:
        return False, f"{nom} : {len(jours)} jour{'s' if len(jours) > 1 else ''} jugé{'s' if len(jours) > 1 else ''} sur {n}"
    der = jours[-n:]
    dates = [dt.date.fromisoformat(e["jour"]) for e in der]
    periode = f"du {dates[0]:%d/%m} au {dates[-1]:%d/%m}"
    if any((b - a).days != 1 for a, b in zip(dates, dates[1:])):
        return False, f"{nom} : {n} derniers jours jugés non consécutifs ({', '.join(f'{d:%d/%m}' for d in dates)})"
    fautes = [f"{dt.date.fromisoformat(e['jour']):%d/%m} ({e['fausses']} fausse, {e['manquantes']} manquante)"
              for e in der if e["fausses"] or e["manquantes"]]
    if fautes:
        return False, f"{nom} {periode} : {'; '.join(fautes)}"
    return True, f"{nom} {periode} : {n} jours jugés consécutifs, 0 fausse, 0 manquante"


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("jeu")
    p.add_argument("jour", nargs="?")
    p.add_argument("comptes", nargs="*")
    p.add_argument("--serie", type=int)
    a = p.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    if a.serie:
        ok, preuve = serie(a.jeu, a.serie)
        print(f"série {a.serie} {a.jeu} : {'ouverte' if ok else 'fermée'} — {preuve}")
        return 0 if ok else 1
    if not a.jour:
        p.error("jour AAAA-MM-JJ ou --serie N attendu")
    try:
        comptes = lire_comptes(a.comptes)
    except ValueError as e:
        print(e)
        return 1
    code, msg = ajouter(a.jeu, a.jour, comptes)
    print(msg)
    return code


if __name__ == "__main__":
    sys.exit(main())

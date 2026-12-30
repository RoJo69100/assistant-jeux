"""Chaque jeu est-il passé aujourd'hui, et son plan est-il bon ? (29/12, utilisateur : « toutes les sessions doivent check leur jeu »).

  python -I pipelines/verifier_jeux.py            tous les jeux
  python -I pipelines/verifier_jeux.py hardwood   un seul jeu (sa session)

Lit seulement les fichiers du dépôt (outputs/<jeu>/exports-, que-faire- ou base-indisponible-<jour>.md) et docs/attentes/taches.yaml :
pas de base, moins d'une seconde. Code 1 si un jeu a un problème. Appelé aussi au début de chaque session (rappel_debut.py).
"""
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forme_commune  # noqa: E402
import heure_paris  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
TACHES = RACINE / "docs" / "attentes" / "taches.yaml"
MARGE_MIN = 12  # choisi par Claude : passages mesurés à 1-2 min le 30/12 ; la vérification de 00:55 doit voir celui de 00:41
SIGNES = (("lecture de la base incomplète", "la base n'a pas tout rendu, rien n'est décidé"), ("plan non fiable", "la base n'a pas répondu"),
          ("plan non affiché", "une lecture en échec cache le plan"), ("lectures en échec", "une lecture en échec"),
          ("forme commune non construite", "affichage en échec"), ("réponse finale non construite", "affichage en échec"),
          ("fiche périmée", "une fiche est périmée"), ("lecture impossible aujourd", "l'étude des matchs n'a pas pu lire la base"))


def taches(fichier=TACHES) -> dict:
    import yaml
    return yaml.safe_load(Path(fichier).read_text(encoding="utf-8"))


def du_jour(tache, jour) -> bool:
    return tache["jours"] == "tous" or heure_paris.JOURS[jour.weekday()] in tache["jours"]


def verifier(jeu: str, tache: dict, maintenant, racine=RACINE) -> tuple:
    """(état, texte) ; état : ok, attente (pas encore l'heure ou pas ce jour), exports (étape 1 faite, « fait » attendu), probleme."""
    jour = maintenant.date()
    if not du_jour(tache, jour):
        return "attente", "pas de passage prévu aujourd'hui"
    base = Path(racine) / "outputs" / jeu
    lu = {n: base / f"{n}-{jour.isoformat()}.md" for n in ("que-faire", "exports", "base-indisponible")}
    la = {n: f.read_text(encoding="utf-8") for n, f in lu.items() if f.exists()}
    h, m = map(int, tache["heure"].split(":"))
    limite = dt.datetime.combine(jour, dt.time(h, m)) + dt.timedelta(minutes=MARGE_MIN)
    if not la:
        if maintenant.replace(tzinfo=None) < limite:
            return "attente", f"passage prévu à {tache['heure']}"
        return "probleme", f"aucun fichier du jour : la tâche de {tache['heure']} n'a pas tourné" + (
            " (tâche pas encore créée)" if tache.get("creee") is False else ", ou n'a pas poussé sur main")
    if "que-faire" in la:
        t = la["que-faire"]
        fautes = [clair for signe, clair in SIGNES if signe in t.lower().replace("’", "'")]
        if manque := forme_commune.fautes(t):
            fautes.append("pas la forme commune : " + ", ".join(manque))
        return ("probleme", " ; ".join(dict.fromkeys(fautes))) if fautes else ("ok", "plan du jour écrit, à la forme commune")
    if "exports" in la:
        n = len(re.findall(r"^\| (?!Page \||-)", la["exports"], re.M))
        return "exports", f"liste donnée ({n} export{'s' if n > 1 else ''}) : le plan sort quand tu dis « fait »"
    return "probleme", "la base ne répondait pas au passage : relance « que faire »"


def tableau(maintenant, seul=None, racine=RACINE, fichier=TACHES) -> tuple:
    """(texte, nombre de problèmes)."""
    lignes, ko = [], 0
    for jeu, t in taches(fichier).items():
        if seul and jeu != seul:
            continue
        etat, texte = verifier(jeu, t, maintenant, racine)
        ko += etat == "probleme"
        lignes.append(f"| {t['nom']} | {t['heure']} | {dict(ok='✅', exports='📤', attente='⏳', probleme='🟥')[etat]} | {texte} |")
    return "\n".join([f"# Vérification des jeux — {maintenant:%d/%m/%Y %H:%M}", "", "| Jeu | Passage | État | Ce que je vois |", "|---|---|---|---|", *lignes]) + "\n", ko


def main(argv) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    seul = argv[0] if argv else None
    if seul and seul not in taches():
        print(f"jeu inconnu : {seul} ({', '.join(taches())})")
        return 2
    texte, ko = tableau(heure_paris.paris(), seul)
    print(texte, end="")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

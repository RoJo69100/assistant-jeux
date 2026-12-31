"""Socle des « que faire » écrits en commande : Team Soccer, Hardwood, Six Zero League.

Un seul endroit pour la lecture (aujourdhui.lire_tout), l'heure de Paris, le registre « fait », le tableau d'actions,
la liste des exports et la ligne de commande. Les règles de chaque jeu restent dans aujourdhui_<jeu>.py.
"""
import argparse
import datetime as dt
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I n'ajoute pas le dossier du script
import forme_commune  # noqa: E402  (29/12 : une seule forme pour tous les jeux)
import aujourdhui as auj  # noqa: E402  (lecteur unique et registre « fait » uniques à tous les jeux)
import heure_paris  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
DEPOT = "https://github.com/RoJo69100/assistant-jeux/blob/main/"

URGENT, IMPORTANT, SUIVI = "🟥 URGENT", "🟧 IMPORTANT", "🟩 SUIVI"
RANG = {URGENT: 0, IMPORTANT: 1, SUIVI: 2}


# ---------------------------------------------------------------------------
# Lecture
# ---------------------------------------------------------------------------
def sql_json(requete: str) -> str:
    return f"select to_jsonb(x) as v from ({requete}) x"


def lire(executer, requetes: dict, parallele=None):
    """(données, erreurs) : {nom: [dict]} ; une requête en échec donne None et son message."""
    brut, erreurs, _ = auj.lire_tout(executer, requetes=requetes, parallele=parallele)
    donnees = {}
    for nom in requetes:
        if brut.get(nom) is None:
            donnees[nom] = None
            continue
        donnees[nom] = [json.loads(v) if isinstance(v, str) else v for v in (l["v"] for l in auj.lignes_de(brut, nom))]
    return donnees, erreurs


def lecture_incomplete(erreurs: dict, jeu: str) -> dict:
    """R-9 : aucune décision sur des données partielles."""
    return {"lignes": [(URGENT, "Question", f"Lecture de la base incomplète : relance « que faire {jeu} » ; rien n'est décidé "
                                            "sur des données partielles")],
            "notes": [f"Lectures en échec : {', '.join(sorted(erreurs))}."], "fiche": None}


# ---------------------------------------------------------------------------
# Temps
# ---------------------------------------------------------------------------
def instant(v):
    """Horodatage (avec fuseau, UTC par défaut) depuis une valeur JSON de la base ou un datetime."""
    if v is None:
        return None
    d = v if isinstance(v, dt.datetime) else dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def local(v) -> dt.datetime:
    """Heure de Paris d'un instant."""
    return heure_paris.paris(instant(v))


def jour_heure(v, maintenant) -> str:
    p = local(v)
    return f"{p:%H:%M}" if p.date() == local(maintenant).date() else f"{p:%d/%m %H:%M}"


def dernier(maintenant, jour_semaine: int, heure: int, minute: int = 0) -> dt.datetime:
    """Dernier passage (lundi = 0) de l'heure de Paris donnée, à ou avant maintenant."""
    p = local(maintenant)
    cible = p.replace(hour=heure, minute=minute, second=0, microsecond=0) - dt.timedelta(days=(p.weekday() - jour_semaine) % 7)
    if cible > p:
        cible -= dt.timedelta(days=7)
    return cible


def age_h(quand, maintenant) -> float:
    return math.inf if quand is None else (instant(maintenant) - instant(quand)).total_seconds() / 3600


def derniere_capture(captures, maintenant):
    """« Dernière capture il y a X h. » à partir des dates de capture lues, ou None."""
    dates = [instant(c) for c in captures if c is not None]
    if not dates:
        return None
    h = age_h(max(dates), maintenant)
    return "Dernière capture il y a moins d'une heure." if h < 1 else f"Dernière capture il y a {int(h)} h."


# ---------------------------------------------------------------------------
# Registre, exports, rendu
# ---------------------------------------------------------------------------
# Une ligne « - [21:24] Exports Composition … » dit qu'une page est arrivée, pas que le réglage est saisi dans le jeu.
LIGNE_EXPORT = re.compile(r"^\s*-\s*(\[[^\]]*\]\s*)*(nouveaux\s+)?(ré)?exports?\b")


def fait_pour(fait: str, mots: tuple, verbes: tuple = (), noms: dict | None = None, equipe=None) -> bool:
    """Une ligne du registre du jour dit la chose faite. `noms` : {équipe: noms écrits} ; une ligne qui nomme une autre
    équipe ne compte pas, une ligne sans équipe vaut pour toutes (R-7 : ne jamais redemander).
    Sans tenir compte des majuscules : auj.lire_fait rend le registre en minuscules, les noms de joueurs non."""
    mots = tuple(m.lower() for m in mots)
    for ligne in fait.lower().replace("’", "'").splitlines():
        if not ligne.lstrip().startswith("-") or "pas encore" in ligne or "à faire" in ligne:
            continue
        if "export" not in verbes and LIGNE_EXPORT.search(ligne):
            continue
        if noms:
            nommes = [t for t, n in noms.items() if any(x in ligne for x in n)]
            if nommes and equipe not in nommes:
                continue
        if any(m in ligne for m in mots) and (not verbes or any(v in ligne for v in verbes)):
            return True
    return False


def lignes_exports(liste) -> list:
    """[(priorité, équipe ou None, page, pourquoi, bloquant)] -> une ligne de plan par page, les équipes réunies."""
    groupes = {}
    for prio, equipe, page, pourquoi, _ in liste:
        groupes.setdefault((prio, page, pourquoi), []).append(equipe)
    res = []
    for (prio, page, pourquoi), equipes in groupes.items():
        qui = "" if equipes == [None] else ", " + " et ".join(e for e in equipes if e)
        res.append((prio, "Export", f"Exporte {page}{qui} : {pourquoi}"))
    return res


A_DIRE = re.compile(r"^(?:🟥|🟧|⚠)|illisible|pas lu|en échec|https?://", re.I)  # une note qui reste affichée ; les autres vont au détail


def parties(plan: dict, maintenant, jeu: str, qui: str = "", lien_fiche=None) -> dict:
    """Le plan d'un jeu rangé pour forme_commune. plan : lignes [(priorité, catégorie, action)] ; notes, demain [(heure, rendez-vous)],
    etude [phrases], sans [catégories qui n'existent pas dans ce jeu], details {"faire" | "etude" | "matchs" | "decider": [lignes markdown]} si le jeu en a."""
    titres = {"faire": forme_commune.FAIRE, "decider": forme_commune.DECIDER, "matchs": forme_commune.MATCHS, "etude": forme_commune.ETUDE}
    notes = [str(n) for n in plan.get("notes") or [] if n]
    tri = forme_commune.trier(plan["lignes"])
    if ordre := plan.get("ordre"):  # 31/12 Team Soccer : un club puis l'autre ; tri stable, la priorité reste dedans
        tri["faire"].sort(key=lambda l: ordre(l[2]))
        tri["exports"].sort(key=lambda e: ordre(e[0]))
        tri["matchs"].sort(key=ordre)
        tri["decider"].sort(key=lambda l: ordre(l[1]))
    return {"jeu": jeu, "qui": qui, "maintenant": local(maintenant), "lien": lien_fiche, "demain": plan.get("demain"), "etude": plan.get("etude"),
            "notes": [n for n in notes if A_DIRE.search(n)], "cache": [n for n in notes if not A_DIRE.search(n)],
            "sans": plan.get("sans"), "details": {titres[k]: v for k, v in (plan.get("details") or {}).items() if v}, **tri}


def rendre(plan: dict, maintenant, jeu: str, qui: str, lien_fiche=None, exports_seuls=False,
           tout_a_jour="Rien à exporter. Écris « fait » : je te donne le plan.") -> str:
    """La forme commune à tous les jeux : jamais les compositions ici, le lien de la fiche seulement."""
    p = parties(plan, maintenant, jeu, qui, lien_fiche)
    if exports_seuls:
        return forme_commune.rendre_exports(p, forme_commune.FIN_EXPORTS if p["exports"] else tout_a_jour)
    return forme_commune.rendre(p)


def main(argv, *, jeu: str, doc: str, lire_jeu, construire, exports, rendre_jeu, base: Path, executer=None, page=None,
         lignes=None) -> int:
    """Écrit outputs/<jeu>/que-faire-AAAA-MM-JJ.md (et fiche-… s'il y a quelque chose à saisir) et affiche le que-faire."""
    p = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--exports", action="store_true", help="la liste des exports seule")
    p.add_argument("--jour", help="AAAA-MM-JJ, heure de Paris (tests)")
    p.add_argument("--heure", help="HH:MM, heure de Paris (tests)")
    a = p.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    maintenant = heure_paris.paris()
    if a.jour or a.heure:
        from zoneinfo import ZoneInfo
        jour = dt.date.fromisoformat(a.jour) if a.jour else maintenant.date()
        heure = dt.time.fromisoformat(a.heure) if a.heure else maintenant.time()
        maintenant = dt.datetime.combine(jour, heure, ZoneInfo("Europe/Paris"))
    if executer is None:
        import sql as sqlmod
        executer = sqlmod.executer
    donnees, erreurs = lire_jeu(executer)
    jour = local(maintenant).date()
    fait = auj.lire_fait(jour, base)
    if a.exports and not erreurs:
        d = {k: (v or []) for k, v in donnees.items()}
        texte = rendre_jeu({"lignes": (lignes or lignes_exports)(exports(d, maintenant, fait)), "notes": []}, maintenant, exports_seuls=True)
        base.mkdir(parents=True, exist_ok=True)
        (base / f"exports-{jour.isoformat()}.md").write_text(texte, encoding="utf-8")  # 29/12 : lu par verifier_jeux.py
        print(texte, end="")
        return 0
    plan = construire(donnees, maintenant, fait, erreurs)
    base.mkdir(parents=True, exist_ok=True)
    lien = None
    if plan["fiche"]:
        (base / f"fiche-{jour.isoformat()}.md").write_text(plan["fiche"], encoding="utf-8")
        lien = f"{DEPOT}outputs/{jeu}/fiche-{jour.isoformat()}.md"
        if page:  # page publiée à cases rouges : citée seulement si elle montre la fiche actuelle
            publie, consigne = page(plan["fiche"], base)
            lien = publie or lien
            if consigne:
                print(consigne, file=sys.stderr)
    texte = rendre_jeu(plan, maintenant, lien)
    forme_commune.ecrire(base / f"que-faire-{jour.isoformat()}.md", texte, forme_commune.details(parties(plan, maintenant, jeu)))
    print(texte, end="")
    for nom, err in erreurs.items():
        print(f"lecture {nom} : {err}", file=sys.stderr)
    return 1 if erreurs else 0

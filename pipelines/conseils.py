"""Cycle des conseils exécutables, commun à tous les jeux (moteur unique, étape 1 du 03/12/2026 :
docs/etudes/2026-12-03-moteur-unique.md, section 4).

Fonctions déplacées telles quelles de conseils_basketvibe.py (03/12) ; seuls changements : le fichier, le journal et l'en-tête
sont des paramètres (plus de chemin BasketVibe par défaut), et evaluer / juger reçoivent la fonction `mesurer` du jeu.
Le jeu est décrit par la clé `conseils` de docs/attentes/jeux/<jeu>.yaml :
  conseils: { fichier: outputs/<jeu>/conseils.yaml, journal: outputs/<jeu>/learnings.md, mesures: pipelines/<module>.py }
le module de mesures expose mesurer(critere, donnees_du_match) -> (valeur, libellé) ; valeur None = donnée manquante.

Un conseil : id (C-nnn), date, match visé, reglage, critere (liste de critères machine ou « à écrire »), statut, verdict,
detail, source (format complet : docstring de conseils_basketvibe.py).
"""
import datetime as dt
import importlib
import operator
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
RACINE = ICI.parent

STATUTS = ("ouvert", "conforme", "non conforme", "non testé", "clos sans verdict")
DELAI_SANS_CRITERE_J = 14  # étape 1d-i ter (03/12) : un conseil sans critère machine reste ouvert 14 jours au plus
MOTIF_SANS_CRITERE = "sans critère machine depuis plus de 14 jours (étape 1d-i ter du 03/12)"
OPS = {"=": operator.eq, ">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt}
SIGNE = {">=": "≥", "<=": "≤"}
GENRE = {"league": "ligue", "cup": "coupe", "friendly": "amical"}
ENTETE = "# Conseils exécutables — écrits et jugés par le code (pipelines/conseils.py).\n"


# ---- Jeu ------------------------------------------------------------------------------------------------------------------------

def config(jeu: str, racine=RACINE) -> dict:
    """Clé `conseils` du yaml du jeu, chemins rendus absolus : {fichier, journal, mesures}."""
    import yaml
    cfg = (yaml.safe_load((Path(racine) / "docs" / "attentes" / "jeux" / f"{jeu}.yaml").read_text(encoding="utf-8")) or {}).get("conseils")
    if not cfg or not cfg.get("fichier") or not cfg.get("mesures"):
        raise KeyError(f"clé conseils (fichier, mesures) absente de docs/attentes/jeux/{jeu}.yaml")
    out = {k: Path(racine) / v for k, v in cfg.items() if k in ("fichier", "journal", "mesures")}
    out.setdefault("journal", Path(racine) / "outputs" / jeu / "learnings.md")
    return out


def mesures(jeu: str, racine=RACINE):
    """Module de mesures du jeu (fonction mesurer(critere, donnees_du_match))."""
    return importlib.import_module(config(jeu, racine)["mesures"].stem)


# ---- Fichier --------------------------------------------------------------------------------------------------------------------

def charger(fichier) -> list:
    import yaml
    f = Path(fichier)
    return (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("conseils") or [] if f.exists() else []


def ecrire(conseils: list, fichier, entete=ENTETE):
    import yaml
    txt = yaml.safe_dump({"conseils": conseils}, allow_unicode=True, sort_keys=False, width=140, default_flow_style=False)
    Path(fichier).write_text(entete + txt, encoding="utf-8")


def numero(cid: str) -> int:
    m = re.match(r"C-(\d+)", cid or "")
    return int(m.group(1)) if m else 0


def prochain_id(conseils: list, journal_texte: str) -> str:
    """C-nnn suivant : plus grand C-nnn de learnings.md et de conseils.yaml, + 1."""
    n = max([numero(c["id"]) for c in conseils] + [int(x) for x in re.findall(r"\bC-(\d{3,})", journal_texte)] + [0])
    return f"C-{n + 1:03d}"


def meme_match(a: dict, b: dict) -> bool:
    return a.get("competition") == b.get("competition") and str(a.get("jour")) == str(b.get("jour"))


def clore_sans_verdict(conseils: list, jour: str) -> list:
    """Ouvert, sans critère machine et daté de plus de DELAI_SANS_CRITERE_J jours avant `jour` → « clos sans verdict »
    (motif, date) ; jamais supprimé. Modifie la liste et renvoie les ids clos."""
    limite = dt.date.fromisoformat(str(jour)[:10]) - dt.timedelta(days=DELAI_SANS_CRITERE_J)
    clos = []
    for c in conseils:
        if (c["statut"] == "ouvert" and not isinstance(c["critere"], list)
                and dt.date.fromisoformat(str(c["date"])[:10]) < limite):
            c.update(statut="clos sans verdict", motif=MOTIF_SANS_CRITERE, verdict=str(jour)[:10])
            clos.append(c["id"])
    return clos


def enregistrer(brouillons: list, date: str, source: str, fichier, journal, entete=ENTETE) -> list:
    """Ajoute les conseils d'une fiche. Idempotent : un brouillon identique (match, réglage, critère) déjà ouvert est gardé ;
    un conseil ouvert de la même source pour le même match, absent de la nouvelle fiche, passe « non testé » (remplacé).
    Retour : ids des conseils de la fiche."""
    tous = charger(fichier)
    jt = Path(journal).read_text(encoding="utf-8") if Path(journal).exists() else ""
    ids, gardes = [], set()
    for b in brouillons:
        same = next((c for c in tous if c["statut"] == "ouvert" and c.get("source") == source and meme_match(c["match"], b["match"])
                     and c["reglage"] == b["reglage"] and c["critere"] == b["critere"]), None)
        if same is None:
            same = {"id": prochain_id(tous, jt), "date": date, "match": b["match"], "reglage": b["reglage"], "critere": b["critere"],
                    "statut": "ouvert", "verdict": None, "detail": [], "source": source}
            for k in ("echeance", "sources"):  # 03/12 (Hockey Nation) : échéance en matchs et sources du critère
                if k in b:
                    same[k] = b[k]
            tous.append(same)
        ids.append(same["id"])
        gardes.add(same["id"])
    matchs = [b["match"] for b in brouillons]
    for c in tous:
        if (c["statut"] == "ouvert" and c.get("source") == source and c["id"] not in gardes
                and any(meme_match(c["match"], m) for m in matchs)):
            c.update(statut="non testé", verdict=date, detail=[f"remplacé par {', '.join(ids)} (fiche régénérée)"])
    clore_sans_verdict(tous, date)
    ecrire(tous, fichier, entete)
    return ids


# ---- Jugement (pur) -------------------------------------------------------------------------------------------------------------

def vise(c: dict, m: dict) -> bool:
    """Le conseil vise ce match (m : ligne du rapport de match : competition, match_day, opponent)."""
    v = c["match"]
    if v.get("competition") != GENRE.get(m["competition"]) or str(v.get("jour")) != str(m["match_day"])[:10]:
        return False
    return not v.get("adversaire") or v["adversaire"].lower() == m["opponent"].lower()


def evaluer(k: dict, d: dict, mesurer) -> tuple:
    """(tient : True / False / None, texte)."""
    v, lib = mesurer(k, d)
    op, s = k.get("comparaison", "="), k["seuil"]
    o = SIGNE.get(op, op)
    if v is None:
        return None, f"{lib} : donnée manquante (attendu {o} {s})"
    if isinstance(v, str) or isinstance(s, str):
        tient = str(v) == str(s) if op == "=" else False
    else:
        tient = OPS[op](float(v), float(s))
    vt = v if isinstance(v, str) else (f"{float(v):g}".replace(".", ",").replace("-", "−"))
    st = s if isinstance(s, str) else f"{float(s):g}".replace(".", ",").replace("-", "−")
    return tient, f"{lib} = {vt} (attendu {o} {st}) : {'oui' if tient else 'non'}"


def juger(c: dict, d: dict, mesurer) -> tuple:
    """(statut, lignes de détail) d'un conseil sur les données d'un match. Critère « à écrire » : non testé."""
    if not isinstance(c["critere"], list):
        return "non testé", ["critère à écrire"]
    res = [evaluer(k, d, mesurer) for k in c["critere"]]
    statut = "non conforme" if any(t is False for t, _ in res) else "non testé" if any(t is None for t, _ in res) else "conforme"
    return statut, [txt for _, txt in res]


def appliquer(verdicts: dict, date: str, fichier, entete=ENTETE):
    """verdicts : {id: (statut, detail)} → statut, verdict (date) et detail dans conseils.yaml."""
    tous = charger(fichier)
    for c in tous:
        if c["id"] in verdicts:
            c["statut"], c["detail"] = verdicts[c["id"]]
            c["verdict"] = date
    clore_sans_verdict(tous, date)
    ecrire(tous, fichier, entete)

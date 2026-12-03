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

STATUTS = ("ouvert", "conforme", "non conforme", "non testé", "clos sans verdict", "réglage modifié")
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


def clore_sans_verdict(conseils: list, jour: str, motifs: dict | None = None) -> list:
    """Ouvert, sans critère machine et daté de plus de DELAI_SANS_CRITERE_J jours avant `jour` → « clos sans verdict »
    (motif, date) ; jamais supprimé. motifs {id: motif} (03/12) : clôt aussi ces conseils ouverts avec leur motif (fenêtre
    finie dont un critère ne pourra jamais être mesuré). Modifie la liste et renvoie les ids clos."""
    limite = dt.date.fromisoformat(str(jour)[:10]) - dt.timedelta(days=DELAI_SANS_CRITERE_J)
    clos = []
    for c in conseils:
        if motifs and c["id"] in motifs and c["statut"] == "ouvert":
            c.update(statut="clos sans verdict", motif=motifs[c["id"]], verdict=str(jour)[:10])
            clos.append(c["id"])
            continue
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
            for k in ("echeance", "sources", "hors_critere"):  # 03/12 (Hockey Nation) : échéance en matchs et sources du critère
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


# ---- Jugement sur la fenêtre (03/12) --------------------------------------------------------------------------------------------
# Un conseil à échéance en matchs se juge une seule fois, sur sa fenêtre (les `echeance.matchs` premiers matchs depuis
# `echeance.depuis`), jamais sur le match rejoué : rejouer un match plus tardif donne le verdict de la fin de fenêtre.
# Le critère « reglage » se lit sur chaque match de la fenêtre. Verdicts : conforme ; non conforme (mesuré, critère violé) ;
# non testé (raison) ; réglage modifié (jour) — un conseil dont le réglage a changé dans la fenêtre n'est jamais non conforme.
# Le module du jeu fournit : fenetre(c, d) -> matchs de la fenêtre joués au plus tard au match de d ; jour(m) -> date ;
# mesurer ; facultatifs : changement(k, d, fen) -> jour du changement | None, nuancer(k, d, tient) -> texte | None,
# resumer(k, d) -> texte court de la mesure, cité dans le verdict « non testé » d'un réglage prouvé sur une partie de la fenêtre,
# Règle du 03/12 : « conforme » ou « non conforme » exige le réglage prouvé sur TOUS les matchs de la fenêtre ; sinon
# « non testé : réglage prouvé sur N des M matchs » (mesures rapportées « non concluant »).
# DEFINITIFS (types de critère dont l'absence, fenêtre finie, est définitive : clôture sans verdict).
# Un conseil peut porter `hors_critere` (volets sans seuil écrit) : recopié dans le détail, jamais jugé.

def _fr(j) -> str:
    return f"{j:%d/%m}" if hasattr(j, "strftime") else str(j)


def preuve(n: int, m: int) -> str:
    return f"non testé : réglage prouvé sur {n} des {m} matchs"


def reglage_fenetre(k: dict, d: dict, fen: list, mod) -> tuple:
    """(état, texte) du critère « reglage » sur chaque match de la fenêtre : constant (prouvé au seuil sur tous les matchs) /
    modifié / violé (prouvé sur tous, différent du seuil) / partiel (prouvé sur une partie des matchs : non testé)."""
    lus = [(m, v) for m in fen if (v := mod.mesurer(k, {**d, "match": m})[0]) is not None]
    seuil = str(k["seuil"])
    jour = getattr(mod, "changement", lambda *_: None)(k, d, fen)
    if jour is None:  # repli : un match prouvé au seuil puis un match prouvé ailleurs
        vu = False
        for m, v in lus:
            vu = vu or str(v) == seuil
            if vu and str(v) != seuil:
                jour = mod.jour(m)
                break
    if jour is not None:
        return "modifié", f"{k['mesure']} : réglage modifié dans la fenêtre, le {_fr(jour)} : critère non jugé"
    if len(lus) < len(fen):  # 03/12 : conforme ou non conforme exige le réglage prouvé sur TOUS les matchs de la fenêtre
        return "partiel", f"{k['mesure']} : {preuve(len(lus), len(fen))}"
    faux = [v for _, v in lus if str(v) != seuil]
    if faux:
        return "violé", f"{k['mesure']} = {faux[0]} (attendu {seuil}) sur {len(faux)}/{len(fen)} matchs : non"
    return "constant", f"{k['mesure']} = {seuil} sur les {len(lus)} matchs prouvés des {len(fen)} de la fenêtre : oui"


def juger_fenetre(c: dict, d: dict, mod) -> tuple:
    """(statut, détail, info) d'un conseil à échéance sur sa fenêtre ; info = {complete, fin, cloture}. Pur : le match de d
    ne sert qu'à dire si la fenêtre est finie."""
    n = int(c["echeance"]["matchs"])
    fen = mod.fenetre(c, d)
    if len(fen) < n:
        return "non testé", [f"fenêtre incomplète : {len(fen)}/{n} matchs"], {"complete": False, "fin": None, "cloture": None}
    fin = mod.jour(fen[-1])
    info = {"complete": True, "fin": str(fin), "cloture": None}
    if not isinstance(c["critere"], list):
        return "non testé", ["critère à écrire"], info
    d_fin = {**d, "match": fen[-1]}
    detail, res = [f"fenêtre : {n} matchs, du {_fr(mod.jour(fen[0]))} au {_fr(fin)}"], []
    etats = {i: reglage_fenetre(k, d, fen, mod) for i, k in enumerate(c["critere"]) if k["type"] == "reglage"}
    modifie = any(e == "modifié" for e, _ in etats.values())
    partiel = next((t.split(" : ", 1)[1] for e, t in etats.values() if e == "partiel"), None)
    resumes = []
    for i, k in enumerate(c["critere"]):
        if i in etats:
            etat, txt = etats[i]
            detail.append(txt)
            res.append({"constant": True, "violé": False}.get(etat))
            continue
        tient, txt = evaluer(k, d_fin, mod.mesurer)
        # réglage non prouvé sur toute la fenêtre : la mesure est rapportée « non concluante », jamais « conforme »
        nuance = None if partiel else getattr(mod, "nuancer", lambda *_: None)(k, d_fin, tient)
        detail.append(txt + (f" — {nuance}" if nuance else ""))
        if partiel and (r := getattr(mod, "resumer", lambda *_: None)(k, d_fin)):
            resumes.append(f"{r}, non concluant")
        res.append(tient)
        if tient is None and k["type"] in getattr(mod, "DEFINITIFS", ()):
            info["cloture"] = info["cloture"] or txt
    detail += [str(x) for x in c.get("hors_critere") or []]
    if modifie:
        return "réglage modifié", detail, {**info, "cloture": None}
    if partiel:
        return "non testé", [" ; ".join([partiel] + resumes)] + detail, {**info, "cloture": None}
    return ("non conforme" if False in res else "non testé" if None in res else "conforme"), detail, info


def corriger(fichier, ids, d: dict, mod, date: str, raison: str, entete=ENTETE) -> dict:
    """Rejuge sur sa fenêtre un conseil déjà jugé (correction d'une règle de jugement) ; la trace est gardée : clé
    `correction` {date, raison, ancien_statut, ancien_verdict, ancien_detail} et une ligne « corrigé le … » dans le détail.
    Un conseil dont le verdict ne change pas n'est pas touché. Retour {id: nouveau statut}."""
    tous = charger(fichier)
    fait = {}
    for c in tous:
        if c["id"] not in ids or not isinstance(c.get("echeance"), dict) or (c.get("correction") or {}).get("raison") == raison:
            continue
        statut, detail, info = juger_fenetre(c, d, mod)
        if not info["complete"] or (statut, detail) == (c["statut"], c.get("detail")):
            continue
        c["correction"] = {"date": str(date)[:10], "raison": raison, "ancien_statut": c["statut"],
                           "ancien_verdict": c.get("verdict"), "ancien_detail": c.get("detail")}
        c.update(statut=statut, verdict=str(date)[:10], fin_fenetre=info["fin"],
                 detail=detail + [f"corrigé le {_fr(dt.date.fromisoformat(str(date)[:10]))} (ancien verdict : {c['correction']['ancien_statut']}) : {raison}"])
        fait[c["id"]] = statut
    ecrire(tous, fichier, entete)
    return fait


def juger_echeances(fichier, d: dict, mod, date: str, entete=ENTETE) -> dict:
    """Juge chaque conseil OUVERT à échéance dont la fenêtre est finie au match de d ; un conseil déjà jugé ou clos n'est
    jamais rejugé. Fenêtre finie et critère définitivement non mesurable → clos sans verdict (clore_sans_verdict).
    Retour {id: statut}."""
    tous = charger(fichier)
    fait, motifs = {}, {}
    for c in tous:
        if c["statut"] != "ouvert" or not isinstance(c.get("echeance"), dict):
            continue
        statut, detail, info = juger_fenetre(c, d, mod)
        if not info["complete"]:
            continue
        c["detail"], c["fin_fenetre"] = detail, info["fin"]
        if statut == "non testé" and info["cloture"]:
            motifs[c["id"]] = info["cloture"]
            continue
        c.update(statut=statut, verdict=str(date)[:10])
        fait[c["id"]] = statut
    for cid in clore_sans_verdict(tous, date, motifs):
        fait[cid] = "clos sans verdict"
    ecrire(tous, fichier, entete)
    return fait

"""Étude du Match Engine sans l'utilisateur (02/12, consigne de l'utilisateur).

Chaque lundi, le passage quotidien lance l'agent data-scientist seulement si, depuis la dernière étude
(docs/etudes/AAAA-MM-JJ-match-engine.md), au moins un déclencheur est atteint (seuils dans docs/attentes/jeux/basketvibe.yaml,
clé `etude_match_engine`) :
- au moins `nouveaux_matchs_min` (20) nouveaux matchs de ligue complets en base, dans le groupe de ligue en vigueur
  (docs/attentes/moteur-versions.yaml ; un changement de version est à lui seul un déclencheur, 15/12) ;
- un nouvel amical de l'expérience E1 (agressivité défensive) vérifié ;
- un niveau de focus Lock ou Intense qui atteint `niveau_focus_min` (8) matchs.
Sinon une ligne « étude du Match Engine : rien de neuf (n matchs depuis le JJ/MM) ».
Comptes : pipelines/etudes/match_engine_2026_12_02.py (même périmètre que l'étude). État de la dernière étude :
docs/etudes/match-engine-etat.json. Après une étude, la section « Acquis du Match Engine » de docs/fiches/basketvibe/resume.md
est régénérée depuis la section « ## Acquis confirmés » de l'étude.
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I n'ajoute pas le dossier du script
import heure_paris  # noqa: E402  (28/12 : date de Paris, jamais celle du shell)

RACINE = Path(__file__).resolve().parent.parent
ETUDES = RACINE / "docs" / "etudes"
ETAT = ETUDES / "match-engine-etat.json"
RESUME = RACINE / "docs" / "fiches" / "basketvibe" / "resume.md"
NOM = re.compile(r"^(\d{4}-\d{2}-\d{2})-match-engine\.md$")
DEFAUT = {"jour": 0, "nouveaux_matchs_min": 20, "niveau_focus_min": 8, "agent": "data-scientist", "timeout_min": 30}
TITRE_RESUME = "## Acquis du Match Engine"
DEBUT, FIN = "<!-- acquis-match-engine:debut -->", "<!-- acquis-match-engine:fin -->"


def config(cfg) -> dict:
    return dict(DEFAUT, **((cfg or {}).get("etude_match_engine") or {}))


def derniere_etude(dossier=ETUDES):
    """(date, chemin) de la plus récente docs/etudes/AAAA-MM-JJ-match-engine.md ; (None, None) sans étude."""
    fs = sorted(f for f in Path(dossier).glob("*-match-engine.md") if NOM.match(f.name)) if Path(dossier).is_dir() else []
    if not fs:
        return None, None
    return dt.date.fromisoformat(NOM.match(fs[-1].name).group(1)), fs[-1]


def section(texte: str, titre: str) -> list:
    """Puces (« - … ») de la section « ## titre » jusqu'au titre de même niveau suivant."""
    m = re.search(rf"^## {re.escape(titre)}[^\n]*\n(.*?)(?=^## |\Z)", texte, re.S | re.M)
    return [l[2:].strip() for l in (m.group(1).splitlines() if m else []) if l.startswith("- ")]


def acquis(texte):
    return section(texte, "Acquis confirmés")


def nouveaux(texte):
    return section(texte, "Nouveau")


def exports(texte):
    return [l for l in section(texte, "(c) Exports qui débloquent le plus") + section(texte, "Exports qui débloquent le plus")
            if l.startswith("Pour comprendre le Match Engine, j'ai besoin de :")]


def e1_verifies(rendu: str):
    """Amicaux E1 vérifiés, lus dans la ligne « Avancement des expériences » du plan du jour ; None si absente."""
    m = re.search(r"E1 : (\d+) vérifiés? sur", rendu or "")
    return int(m.group(1)) if m else None


def mesurer(rendu: str = "", jour=None) -> dict:
    """Comptes du jour sur le groupe de ligue EN VIGUEUR (15/12 : docs/attentes/moteur-versions.yaml, v5 ligue depuis le 27/11 ;
    avant, « v4 ligue » écrit en dur) : matchs complets (box 0, Q1 à Q4, événements) ; lit la base (lecture seule).
    `matchs_v4_ligue` garde son nom (état déjà écrit) mais compte les matchs de `groupe_ligue`."""
    sys.path.insert(0, str(RACINE / "pipelines" / "etudes"))
    import match_engine_2026_12_02 as me
    g = me.groupe("league", jour or heure_paris.aujourdhui())
    M = me.matchs_decoupe()
    P = M[(M.groupe == g) & M.p0 & (M.nq == 4) & (M.nev > 0)]
    T = me.C.lire("select t.fixture_id, e->>'focus' as focus from silver.bv_match_tactics t, "
                  "jsonb_array_elements(t.defensive_focus) e")
    T = T[T.fixture_id.isin(set(P.fixture_id))]
    return {"matchs_v4_ligue": int(len(P)), "lock_matchs": int(T[T.focus == "off"].fixture_id.nunique()),
            "intense_matchs": int(T[T.focus == "intense"].fixture_id.nunique()), "e1_verifies": e1_verifies(rendu),
            "groupe_ligue": g}


def lire_etat(f=ETAT) -> dict:
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def ecrire_etat(mesures: dict, jour, f=ETAT) -> None:
    Path(f).write_text(json.dumps(dict(mesures, date=jour.isoformat()), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def declencheurs(mesures: dict, etat: dict, c: dict) -> list:
    """Raisons de lancer l'étude (vide = rien de neuf). Sans état connu : une étude pour poser la référence."""
    if not etat:
        return ["aucun état de la dernière étude (docs/etudes/match-engine-etat.json)"]
    r, d = [], mesures["matchs_v4_ligue"] - int(etat.get("matchs_v4_ligue", 0))
    avant, apres = etat.get("groupe_ligue", "v4 ligue"), mesures.get("groupe_ligue", "v4 ligue")
    if avant != apres:  # 15/12 : nouvelle version du moteur en ligue ; l'écart de matchs entre deux groupes n'a pas de sens
        r.append(f"moteur de ligue changé ({avant} → {apres}) : étude à refaire sur {apres}, sans mélanger les versions")
    elif d >= int(c["nouveaux_matchs_min"]):
        r.append(f"{d} nouveaux matchs de ligue {apres.split()[0]} (≥ {c['nouveaux_matchs_min']})")
    e1, e1_avant = mesures.get("e1_verifies"), etat.get("e1_verifies")
    if e1 is not None and e1_avant is not None and e1 > e1_avant:
        r.append(f"{e1 - e1_avant} nouvel(s) amical(aux) E1 vérifié(s) ({e1} au total)")
    seuil = int(c["niveau_focus_min"])
    for cle, nom in (("lock_matchs", "Lock"), ("intense_matchs", "Intense")):
        if mesures[cle] >= seuil > int(etat.get(cle, 0)):
            r.append(f"focus {nom} : {mesures[cle]} matchs (≥ {seuil})")
    return r


def ligne_rien(mesures: dict, etat: dict) -> str:
    d = mesures["matchs_v4_ligue"] - int(etat.get("matchs_v4_ligue", 0))
    quand = dt.date.fromisoformat(etat["date"]).strftime("%d/%m") if etat.get("date") else "la dernière étude"
    return f"étude du Match Engine : rien de neuf ({d} matchs depuis le {quand})"


def consigne(jour, precedente, raisons, groupe="v4 ligue") -> str:
    """15/12 : `groupe` = groupe de ligue en vigueur (docs/attentes/moteur-versions.yaml), passé au script par ME_GROUPE."""
    sortie = f"docs/etudes/{jour.isoformat()}-match-engine.md"
    return (f"Jeu : BasketVibe. Étude seulement, aucune décision du jour (horizon : aujourd'hui {jour.isoformat()}). "
            f"Déclencheurs : {' ; '.join(raisons)}. Question : qu'est-ce qui a changé dans ce qu'on sait du Match Engine depuis "
            f"{precedente} ? Refais A, B1, B2 ({groupe}, nos matchs et ceux des autres clubs, un résultat par groupe de moteur), "
            "C (focus Lock / Intense, silver.bv_match_tactics, jamais gold.bv_match_opp_focus) et E1 (amicaux comptés par "
            "pipelines/etudes/amicaux_tous.py, n et intervalle par version, « indéterminé » si n trop petit) avec "
            f"ME_GROUPE='{groupe}' python -I pipelines/etudes/match_engine_2026_12_02.py, et compare chaque "
            f"chiffre à l'étude précédente, sans comparer deux versions comme un même effectif. Écris {sortie} (outil Write) avec "
            f"les sections : « ## Acquis confirmés » (une puce par résultat confirmé : résultat — n, IC 95 %, moteur {groupe}, date "
            "de l'étude), « ## Nouveau » (même format), "
            "« ## (c) Exports qui débloquent le plus » (5 puces « Pour comprendre le Match Engine, j'ai besoin de : exporte X, "
            "parce que Y »), puis le détail. Ne commite pas. Réponse : le chemin du fichier, une ligne.")


def regenerer_resume(texte_etude: str, date, resume=RESUME, groupe="v4 ligue") -> bool:
    """Remplace la section « Acquis du Match Engine » de resume.md par les acquis confirmés de l'étude ; False sans fichier."""
    f = Path(resume)
    if not f.is_file():
        return False
    puces = [f"- {a}" for a in acquis(texte_etude)] or ["- aucun résultat confirmé"]
    corps = [f"Résultats confirmés de l'étude du {date:%d/%m/%Y} (docs/etudes/{date.isoformat()}-match-engine.md), "
             f"régénérés à chaque étude ; associations du moteur {groupe.split()[0]} en {groupe.split()[1]}, pas des consignes."] + puces
    bloc = "\n".join([TITRE_RESUME, DEBUT, ""] + corps + ["", FIN])
    t = f.read_text(encoding="utf-8")
    if DEBUT in t and FIN in t:
        t = re.sub(rf"{re.escape(TITRE_RESUME)}\n{re.escape(DEBUT)}.*?{re.escape(FIN)}", lambda _: bloc, t, flags=re.S)
    else:
        t = t.rstrip() + "\n\n" + bloc + "\n"
    f.write_text(t, encoding="utf-8")
    return True


def passer(cfg, jour, rendu, lancer, mesures=None, dossier=ETUDES, etat_f=ETAT, resume=RESUME) -> list:
    """Lignes du passage. Lundi seulement ; `lancer(e) -> (lancé, raison)` (passage_quotidien.lancer_agent) ; `mesures` pour les tests."""
    c = config(cfg)
    if jour.weekday() != int(c["jour"]):
        return []
    etat = lire_etat(etat_f)
    mesures = mesures if mesures is not None else mesurer(rendu, jour)
    raisons = declencheurs(mesures, etat, c)
    if not raisons:
        return [ligne_rien(mesures, etat)]
    _, prec = derniere_etude(dossier)
    sortie = f"{jour.isoformat()}-match-engine.md"
    g = mesures.get("groupe_ligue", "v4 ligue")
    e = {"agent": c["agent"], "sortie": sortie, "prompt": consigne(jour, prec and f"docs/etudes/{prec.name}", raisons, g)}
    ok, raison = lancer(e)
    if not ok:
        return [f"étude du Match Engine non lancée ({' ; '.join(raisons)}) : {raison}"]
    texte = (Path(dossier) / sortie).read_text(encoding="utf-8")
    ecrire_etat(mesures, jour, etat_f)
    regenere = regenerer_resume(texte, jour, resume, g)
    return [f"étude du Match Engine lancée ({' ; '.join(raisons)}) : docs/etudes/{sortie}"
            + ("" if regenere else " ; docs/fiches/basketvibe/resume.md absent, acquis non recopiés")]

"""Conseils exécutables BasketVibe (étape 1d-i bis, 03/12/2026) : outputs/basketvibe/conseils.yaml.

  python -I pipelines/conseils_basketvibe.py --reprendre     reprise des conseils ouverts de learnings.md (une seule fois)
  python -I pipelines/conseils_basketvibe.py --ouverts       liste des conseils ouverts
  python -I pipelines/conseils_basketvibe.py --clore         clôture sans verdict des ouverts sans critère de plus de 14 jours
  python -I pipelines/conseils_basketvibe.py ajouter --source <agent> --reglage "<texte>" (--critere '<JSON : liste de critères>'
         | --critere-a-ecrire "<motif>") [--echeance AAAA-MM-JJ] [--match ligue,AAAA-MM-JJ,adversaire]
         [--id C-nnn] [--date AAAA-MM-JJ]   (--texte = --reglage ; id et date par défaut : C-nnn suivant, jour de Paris)
      seule voie d'écriture d'un conseil pour les agents (étape 1d-ii, 03/12 : learnings.md gelé) ; refuse un conseil sans critère
      machine valide ni « critère à écrire » motivé (code 1).

Un conseil : id (C-nnn), date, match visé {competition (ligue/coupe/amical), jour, adversaire, journee}, reglage (texte),
critere (liste de critères machine, ou « à écrire »), statut (ouvert / conforme / non conforme / non testé / clos sans verdict,
alors avec `motif`), verdict (date ou
null), detail (lignes du dernier jugement), source (générateur ou reprise).
Critère machine : {type, mesure, vue, comparaison, seuil, fenetre} + paramètres du type :
  a  joueur adverse en Intense : pts/36 du match − pts/36 de sa saison (avant le match) ; `attendu` = acquis −8,8 (hypothèse)
  b  marge d'un quart (`quart` 1 à 4)
  c  minutes maximales (`joueur`, ou « tous » = nombre de joueurs `over_36`)
  d  part de tirs d'un joueur adverse (FGA / FGA de l'équipe, %)
  e  conformité de la saisie : `champ` focus (joueur adverse), minutes ou defense_tier (nos joueurs ; « tous » = ceux qui ont joué)
  g  gain d'entraînement : |gain mesuré − `attendu`| de `joueur` sur `competence`, `semaine` (gold.bv_training_gains_exact) ≤ seuil
     (étape 1d-ii ; écrit et jugé par rapport_entrainement_basketvibe.py au cycle suivant ; `echeance` = jour du traitement)
Jugement : juger() pure, sur les données du rapport (rapport_match_basketvibe.lire_donnees). Numérotation : continue après le plus
grand C-nnn de learnings.md et de conseils.yaml.

Compatibilité (point 4 de l'étape) : learnings.md n'est ni réécrit ni élagué. Ce que lisent les scripts :
  - dossier.py : learnings.md entier (git diff du delta, l. 173 ; présence du fichier, l. 373) et learn.* (export_learnings_md.lire_base).
  - police.py : les L-nnn et leur statut (H6), via migrer_learnings.lire_jeu ; aucun C-nnn.
  - migrer_learnings.py : toutes les lignes de learnings.md (enseignements, conseils, journal) vers learn.*, avec ordre et ligne brute.
  - export_learnings_md.py : régénère learnings.md depuis learn.* (sauf BasketVibe, gelé le 03/12) ; --check retiré le 03/12.
  - match_engine_etat.py : outputs/hockeynation/learnings.md seulement.
  - aujourdhui_sources.lire_conseils (L4 du plan) : conseils « ouvert » de learnings.md dont la date du critère tombe aujourd'hui
    ou demain ; les conseils écrits par les fiches ne sont pas dans learnings.md (la fiche elle-même est dans le plan).
  Donc aucun conseil clos n'est archivé hors de learnings.md : migrer_learnings et police (L-nnn) le lisent ; il est gelé (03/12).
"""
import datetime as dt
import operator
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

RACINE = Path(__file__).resolve().parent.parent
BASE = RACINE / "outputs" / "basketvibe"
FICHIER = BASE / "conseils.yaml"
JOURNAL = BASE / "learnings.md"
STATUTS = ("ouvert", "conforme", "non conforme", "non testé", "clos sans verdict")
DELAI_SANS_CRITERE_J = 14  # étape 1d-i ter (03/12) : un conseil sans critère machine reste ouvert 14 jours au plus
MOTIF_SANS_CRITERE = "sans critère machine depuis plus de 14 jours (étape 1d-i ter du 03/12)"

# ---- Fraîcheur de gold.bv_match_report (migration n° 1 du 03/12) ---------------------------------------------------------------
# gold.bv_match_report lit la vue matérialisée gold.bv_match_report_m : un match exporté après le dernier rafraîchissement n'y est
# pas. Avant toute lecture qui sert au jugement (rapport_match_basketvibe.lire_donnees), la vue doit être à jour : plafond 0 h
# (une seule page arrivée depuis le rafraîchissement suffit), sinon rafraîchissement demandé et attendu 12 min au plus.
VUE_MAT = "gold.bv_match_report_m"
ATTENTE_MAX_S = 12 * 60
MSG_PERIMEE = "vue périmée, rafraîchissement en cours"
RAFRAICHIR = RACINE / "pipelines" / "rafraichir_avant_aujourdhui.py"


class VuePerimee(Exception):
    """La vue matérialisée est restée périmée après l'attente : jamais « aucun match »."""


def _perimee(executer):
    import passage_quotidien as pq
    return pq.vues_perimees(executer, seuil_h=0, vues=(VUE_MAT,))


def _demander(attente_s, executer=None):
    """Demande le rafraîchissement et l'attend (rafraichir_avant_aujourdhui.py --attendre), `attente_s` secondes au plus."""
    import subprocess
    executer = executer or subprocess.run
    cmd = [sys.executable, "-I", str(RAFRAICHIR), "--attendre", "--max-s", str(attente_s)]
    try:
        executer(cmd, cwd=RACINE, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=attente_s + 30)
    except subprocess.TimeoutExpired:
        pass


def garantir_vue_fraiche(executer, demander=None, perimee=None, attente_max_s=ATTENTE_MAX_S) -> bool:
    """False : vue à jour, rien demandé. True : vue périmée, rafraîchie après la demande. VuePerimee(MSG_PERIMEE) : toujours
    périmée après `attente_max_s` secondes."""
    perimee = perimee or _perimee
    if not perimee(executer):
        return False
    (demander or _demander)(attente_max_s)
    if perimee(executer):
        raise VuePerimee(MSG_PERIMEE)
    return True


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
OPS = {"=": operator.eq, ">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt}
SIGNE = {">=": "≥", "<=": "≤"}
GENRE = {"league": "ligue", "cup": "coupe", "friendly": "amical"}
ACQUIS_INTENSE = {"valeur": -8.8, "texte": "acquis du Match Engine : −8,8 pts/36 attendus (hypothèse)",
                  "source": "docs/fiches/basketvibe/resume.md, Acquis du Match Engine"}
ENTETE = ("# Conseils exécutables BasketVibe — écrits par le code (fiche_amical, fiche_ligue), jugés par rapport_match_basketvibe.py.\n"
          "# Format et types de critère : pipelines/conseils_basketvibe.py. learnings.md garde l'historique, sans réécriture.\n")


# ---- Fichier --------------------------------------------------------------------------------------------------------------------

def charger(fichier=FICHIER) -> list:
    import yaml
    f = Path(fichier)
    return (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("conseils") or [] if f.exists() else []


def ecrire(conseils: list, fichier=FICHIER):
    import yaml
    txt = yaml.safe_dump({"conseils": conseils}, allow_unicode=True, sort_keys=False, width=140, default_flow_style=False)
    Path(fichier).write_text(ENTETE + txt, encoding="utf-8")


def numero(cid: str) -> int:
    m = re.match(r"C-(\d+)", cid or "")
    return int(m.group(1)) if m else 0


def prochain_id(conseils: list, journal_texte: str) -> str:
    """C-nnn suivant : plus grand C-nnn de learnings.md et de conseils.yaml, + 1."""
    n = max([numero(c["id"]) for c in conseils] + [int(x) for x in re.findall(r"\bC-(\d{3,})", journal_texte)] + [0])
    return f"C-{n + 1:03d}"


def meme_match(a: dict, b: dict) -> bool:
    return a.get("competition") == b.get("competition") and str(a.get("jour")) == str(b.get("jour"))


def enregistrer(brouillons: list, date: str, source: str, fichier=FICHIER, journal=JOURNAL) -> list:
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
            tous.append(same)
        ids.append(same["id"])
        gardes.add(same["id"])
    matchs = [b["match"] for b in brouillons]
    for c in tous:
        if (c["statut"] == "ouvert" and c.get("source") == source and c["id"] not in gardes
                and any(meme_match(c["match"], m) for m in matchs)):
            c.update(statut="non testé", verdict=date, detail=[f"remplacé par {', '.join(ids)} (fiche régénérée)"])
    clore_sans_verdict(tous, date)
    ecrire(tous, fichier)
    return ids


# ---- Jugement (pur) -------------------------------------------------------------------------------------------------------------

def vise(c: dict, m: dict) -> bool:
    """Le conseil vise ce match (m : ligne de gold.bv_match_report)."""
    v = c["match"]
    if v.get("competition") != GENRE.get(m["competition"]) or str(v.get("jour")) != str(m["match_day"])[:10]:
        return False
    return not v.get("adversaire") or v["adversaire"].lower() == m["opponent"].lower()


def _nom(liste, nom):
    return next((x for x in liste if x["name"] == nom or x["name"].endswith(" " + nom)), None)


def mesurer(k: dict, d: dict):
    """(valeur, libellé) d'un critère sur les données du rapport ; valeur None = donnée manquante."""
    t, q = k["type"], (d.get("match") or {}).get("quarter_margins") or []
    if t == "g":
        g = next((x for x in d.get("gains") or [] if str(x["week"])[:10] == str(k["semaine"])[:10] and x["skill"] == k["competence"]
                  and (x["name"] == k["joueur"] or x["name"].endswith(" " + k["joueur"]))), None)
        att = f"{float(k['attendu']):g}".replace(".", ",")
        return (None if g is None or g.get("gain") is None else round(abs(float(g["gain"]) - float(k["attendu"])), 3)), \
            f"{k['joueur']} {k['competence']} semaine {str(k['semaine'])[:10]} : |gain − {att}|"
    if t == "a":
        a = _nom(d["adverses"], k["joueur"])
        if a is None or not a.get("min") or a.get("pts36_saison") is None:
            return None, f"{k['joueur']} : pts/36 du match − pts/36 de saison"
        v = round(36.0 * float(a["pts"] or 0) / float(a["min"]) - float(a["pts36_saison"]), 1)
        att = str(k.get("attendu", ACQUIS_INTENSE["valeur"])).replace(".", ",").replace("-", "−")
        return v, f"{k['joueur']} : pts/36 du match − pts/36 de saison ({att} attendu, hypothèse)"
    if t == "b":
        return (q[k["quart"] - 1] if len(q) >= k["quart"] else None), f"marge Q{k['quart']}"
    if t == "c":
        if k["joueur"] == "tous":
            return sum(1 for j in d["joueurs"] if j.get("over_36")), "joueurs au-delà de 36 min"
        j = _nom(d["joueurs"], k["joueur"])
        return (0.0 if j is None else float(j["min"] or 0)), f"{k['joueur']} min"
    if t == "d":
        a = _nom(d["adverses"], k["joueur"])
        return (None if a is None else a.get("shot_share")), f"part de tirs de {k['joueur']} (%)"
    if t == "e":
        ch = k["champ"]
        if ch == "focus":
            a = _nom(d["adverses"], k["joueur"])
            return (None if a is None else a.get("our_focus")), f"focus saisi sur {k['joueur']}"
        if ch == "minutes":
            j = _nom(d["joueurs"], k["joueur"])
            return (0.0 if j is None else float(j["min"] or 0)), f"{k['joueur']} min saisies et jouées"
        if ch == "zone":  # rapport_match.lire_donnees : règle de gold.bv_zone_jouee (Perimeter, Middle, Rim ou mixte)
            return d["match"].get("zone_jouee"), "zone saisie (gold.bv_zone_jouee)"
        if ch == "defense_tier":
            js = [j for j in d["joueurs"] if float(j.get("min") or 0) > 0]
            vals = {j.get("defense_tier") for j in js}
            if not js or None in vals:
                return None, "defense_tier des joueurs entrés"
            return (vals.pop() if len(vals) == 1 else "mixte " + ", ".join(sorted(map(str, vals)))), "defense_tier des joueurs entrés"
    if t == "points":
        a = _nom(d["adverses"], k["joueur"])
        return (None if a is None else a.get("pts")), f"points de {k['joueur']}"
    return None, f"type de critère inconnu « {t} »"


def evaluer(k: dict, d: dict) -> tuple:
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


def juger(c: dict, d: dict) -> tuple:
    """(statut, lignes de détail) d'un conseil sur les données d'un match. Critère « à écrire » : non testé."""
    if not isinstance(c["critere"], list):
        return "non testé", ["critère à écrire"]
    res = [evaluer(k, d) for k in c["critere"]]
    statut = "non conforme" if any(t is False for t, _ in res) else "non testé" if any(t is None for t, _ in res) else "conforme"
    return statut, [txt for _, txt in res]


def appliquer(verdicts: dict, date: str, fichier=FICHIER):
    """verdicts : {id: (statut, detail)} → statut, verdict (date) et detail dans conseils.yaml."""
    tous = charger(fichier)
    for c in tous:
        if c["id"] in verdicts:
            c["statut"], c["detail"] = verdicts[c["id"]]
            c["verdict"] = date
    clore_sans_verdict(tous, date)
    ecrire(tous, fichier)


# ---- Constructeurs de critères (générateurs) -------------------------------------------------------------------------------------

def crit(type_, mesure, vue, comparaison, seuil, fenetre="match", **p) -> dict:
    return {"type": type_, "mesure": mesure, "vue": vue, "comparaison": comparaison, "seuil": seuil, "fenetre": fenetre, **p}


def crit_intense(joueur: str) -> list:
    return [crit("e", "focus saisi", "silver.bv_match_tactics (gold.bv_match_opp_focus)", "=", "intense", champ="focus", joueur=joueur),
            crit("a", "pts/36 du match − pts/36 de saison", "silver.bv_match_player_stats (période 0)", "<", 0,
                 fenetre="match contre saison de l'adversaire avant le match", joueur=joueur, attendu=ACQUIS_INTENSE["valeur"],
                 hypothese=ACQUIS_INTENSE["texte"])]


def crit_quart(quart: int, seuil: float) -> dict:
    return crit("b", f"marge Q{quart}", "gold.bv_match_report.quarter_margins", ">=", seuil, quart=quart)


def crit_minutes_max(joueur="tous", seuil=36) -> dict:
    if joueur == "tous":
        return crit("c", "joueurs au-delà de 36 min", "gold.bv_match_player_lines.over_36", "=", 0, joueur="tous")
    return crit("c", "minutes", "gold.bv_match_player_lines.min", "<=", seuil, joueur=joueur)


def crit_saisie_minutes(joueur: str, minutes) -> dict:
    return crit("e", "minutes saisies et jouées", "gold.bv_match_player_lines.min", "=", minutes, champ="minutes", joueur=joueur)


def crit_agressivite(cran: int) -> dict:
    return crit("e", "agressivité saisie (cran = écran − 1)", "gold.bv_match_player_lines.defense_tier", "=", cran,
                champ="defense_tier", joueur="tous")


def crit_zone(zone: str) -> dict:
    return crit("e", "zone saisie", "gold.bv_zone_jouee", "=", zone, champ="zone", joueur="tous")


def match_vise(competition: str, jour, adversaire: str, journee=None) -> dict:
    return {"competition": competition, "jour": str(jour)[:10], "adversaire": adversaire, "journee": journee}


# ---- Reprise de learnings.md (point 4) ------------------------------------------------------------------------------------------

def _m(comp, jour, adv, journee=None):
    return {"competition": comp, "jour": jour, "adversaire": adv, "journee": journee}


def _pts(j, s, op="<"):
    return crit("points", f"points de {j}", "silver.bv_match_player_stats", op, s, joueur=j)


def _foc(j, f):
    return crit("e", "focus saisi", "silver.bv_match_tactics (gold.bv_match_opp_focus)", "=", f, champ="focus", joueur=j)


def _min(j, v, op="="):
    return crit("e", "minutes saisies et jouées", "gold.bv_match_player_lines.min", op, v, champ="minutes", joueur=j)


# Matchs visés et critères machine des conseils repris, écrits depuis leur colonne « critère » de learnings.md.
REPRIS = {
    "C-149": (_m("ligue", "2026-11-28", "Chara legends", 12),
              [_foc("Molina", "intense"), crit_minutes_max(), _min("Durand", 0), crit("b", "marge Q3", "gold.bv_match_report.quarter_margins",
                                                                                     ">", -5, quart=3), _pts("Molina", 25)]),
    "C-174": (_m("ligue", "2026-11-30", "Eindhoven Wizards", 13),
              crit_intense("Huisman") + [_pts("Huisman", 25), crit_minutes_max(), _min("Bourdon", 24)]),
    "C-177": (_m("ligue", "2026-11-30", "Eindhoven Wizards", 13),
              [_foc("de Groot", "normal"), _foc("Scholten", "normal"), crit("b", "marge Q2", "gold.bv_match_report.quarter_margins",
                                                                             ">", -5, quart=2),
               _min("Boyer", 12, "<="), _min("Bourdon", 24), _pts("Scholten", 15, "<="), _pts("de Groot", 15, "<=")]),
    "C-178": (_m("ligue", "2026-11-30", "Eindhoven Wizards", 13), "à écrire"),
    "C-180": (_m("ligue", "2026-12-02", "Póvoa Riptide", 14),
              crit_intense("Monteiro") + [_foc("Castro", "normal"), _pts("Castro", 20), _foc("Freitas", "light"), crit_minutes_max(),
                                          crit("b", "marge Q2", "gold.bv_match_report.quarter_margins", ">", -5, quart=2)]),
    "C-182": (_m("ligue", "2026-12-02", "Póvoa Riptide", 14),
              [_min("Gimenez", 0), _min("Legrand", 36), _min("Boyer", 12), _min("Bourdon", 24), crit_minutes_max(),
               crit_quart(1, -3), crit_quart(4, -3)]),
}


def lignes_conseils(texte: str) -> list:
    res, dedans = [], False
    for l in texte.splitlines():
        if l.startswith("## "):
            dedans = l.strip() == "## Conseils"
        if dedans and re.match(r"^\| C-\d+", l):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            if len(c) >= 6:
                res.append({"id": c[0], "date": c[1], "conseil": c[2], "critere": c[3], "statut": c[4], "effet": c[5]})
    return res


def ouvert(c: dict) -> bool:
    return c["statut"].replace("*", "").strip().lower().startswith("ouvert") and c["effet"].strip() in ("", "—", "-")


def reprendre(texte: str) -> list:
    """Conseils encore ouverts de learnings.md (statut « ouvert » sans effet, plus ceux de REPRIS) → entrées de conseils.yaml."""
    res, vus = [], set()
    for c in lignes_conseils(texte):
        if c["id"] in vus or not (ouvert(c) or c["id"] in REPRIS):
            continue
        vus.add(c["id"])
        match, critere = REPRIS.get(c["id"], (None, "à écrire"))
        res.append({"id": c["id"], "date": c["date"], "match": match, "reglage": c["conseil"], "critere": critere, "statut": "ouvert",
                    "verdict": None, "detail": [], "source": "reprise de learnings.md (03/12/2026)",
                    "critere_texte": c["critere"]})
    return res


# ---- Ajout par un agent (étape 1d-ii, 03/12) ------------------------------------------------------------------------------------

CLES_CRITERE = ("type", "mesure", "vue", "comparaison", "seuil")
TYPES = ("a", "b", "c", "d", "e", "g", "points")
MOTIF_MIN = 15  # caractères : « critère à écrire » sans vraie raison refusé


def refus_conseil(reglage: str, critere, motif: str = None) -> list:
    """Raisons de refus d'un conseil (liste vide = accepté). critere : liste de critères machine, ou None avec `motif`."""
    r = []
    if not (reglage or "").strip():
        r.append("réglage vide")
    if critere is None:
        if len((motif or "").strip()) < MOTIF_MIN:
            r.append(f"ni critère machine ni « critère à écrire » motivé (motif d'au moins {MOTIF_MIN} caractères)")
        return r
    if not isinstance(critere, list) or not critere:
        return r + ["critère : liste non vide de critères machine attendue"]
    for i, k in enumerate(critere, 1):
        if not isinstance(k, dict):
            r.append(f"critère {i} : objet attendu")
            continue
        manque = [c for c in CLES_CRITERE if c not in k]
        if manque:
            r.append(f"critère {i} : clé(s) manquante(s) {', '.join(manque)}")
        if k.get("type") not in TYPES:
            r.append(f"critère {i} : type « {k.get('type')} » inconnu ({', '.join(TYPES)})")
        if k.get("comparaison") not in OPS:
            r.append(f"critère {i} : comparaison « {k.get('comparaison')} » inconnue ({', '.join(OPS)})")
    return r


def ajouter(reglage: str, critere, source: str, date: str, motif: str = None, echeance: str = None, match: dict = None,
            fichier=FICHIER, journal=JOURNAL, cid: str = None) -> str:
    """Ajoute un conseil ouvert et renvoie son id ; ValueError si refus_conseil n'est pas vide, si `cid` (C-nnn imposé) est mal
    formé ou déjà pris, ou si `date` / `echeance` ne sont pas AAAA-MM-JJ."""
    import datetime as dt
    r = refus_conseil(reglage, critere, motif)
    for nom, v in (("date", date), ("échéance", echeance)):
        try:
            v is None or dt.date.fromisoformat(str(v))
        except ValueError:
            r.append(f"{nom} « {v} » : format AAAA-MM-JJ attendu")
    tous = charger(fichier)
    jt = Path(journal).read_text(encoding="utf-8") if Path(journal).exists() else ""
    if cid is not None:
        if not re.fullmatch(r"C-\d{3,}", cid):
            r.append(f"identifiant « {cid} » : format C-nnn attendu")
        elif any(c["id"] == cid for c in tous) or re.search(rf"\b{re.escape(cid)}\b", jt):
            r.append(f"identifiant {cid} déjà pris (conseils.yaml ou learnings.md)")
    if r:
        raise ValueError(" ; ".join(r))
    c = {"id": cid or prochain_id(tous, jt), "date": date, "match": match, "reglage": reglage.strip(),
         "critere": critere if critere is not None else "à écrire", "statut": "ouvert", "verdict": None, "detail": [],
         "source": source}
    if critere is None:
        c["motif_critere"] = motif.strip()
    if echeance:
        c["echeance"] = str(echeance)[:10]
    tous.append(c)
    ecrire(tous, fichier)
    return c["id"]


def main_ajouter(argv, fichier=FICHIER) -> int:
    import json
    opt = lambda k: argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else None  # noqa: E731
    try:
        critere = json.loads(opt("--critere")) if opt("--critere") else None
    except json.JSONDecodeError as x:
        print(f"CONSEIL REFUSÉ : --critere n'est pas du JSON ({x})")
        return 1
    if critere is not None and opt("--critere-a-ecrire"):
        print("CONSEIL REFUSÉ : --critere et --critere-a-ecrire s'excluent")
        return 1
    match = None
    if opt("--match"):
        p = [x.strip() for x in opt("--match").split(",")]
        match = {"competition": p[0], "jour": p[1] if len(p) > 1 else None, "adversaire": p[2] if len(p) > 2 else None,
                 "journee": None}
    if not opt("--source"):
        print("CONSEIL REFUSÉ : --source manquante (nom de l'agent)")
        return 1
    from heure_paris import paris
    try:
        cid = ajouter(opt("--reglage") or opt("--texte") or "", critere, f"agent {opt('--source')}",
                      opt("--date") or paris().strftime("%Y-%m-%d"), motif=opt("--critere-a-ecrire"), echeance=opt("--echeance"),
                      match=match, fichier=fichier, cid=opt("--id"))
    except ValueError as x:
        print(f"CONSEIL REFUSÉ : {x}")
        return 1
    print(f"{cid} ajouté à {Path(fichier).name}")
    return 0


def main(argv) -> int:
    if argv[:1] == ["ajouter"]:
        return main_ajouter(argv[1:])
    if "--reprendre" in argv:
        if FICHIER.exists():
            print(f"{FICHIER.relative_to(RACINE)} existe déjà : reprise non refaite")
            return 1
        r = reprendre(JOURNAL.read_text(encoding="utf-8"))
        ecrire(r)
        print(f"{len(r)} conseils repris, {sum(isinstance(c['critere'], list) for c in r)} avec critère machine")
        return 0
    if "--clore" in argv:
        from heure_paris import paris
        tous = charger()
        clos = clore_sans_verdict(tous, paris().strftime("%Y-%m-%d"))
        ecrire(tous)
        print(f"{len(clos)} conseils clos sans verdict ; ouverts : {sum(c['statut'] == 'ouvert' for c in tous)}")
        return 0
    if "--ouverts" in argv:
        for c in charger():
            if c["statut"] == "ouvert":
                print(c["id"], (c["match"] or {}).get("jour"), "critère à écrire" if not isinstance(c["critere"], list) else "")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

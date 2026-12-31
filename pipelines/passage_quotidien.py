"""Passage quotidien BasketVibe (P1, 17/11 ; décision D2 : lancé par une routine planifiée Claude, pas par GitHub Actions).

1. Rejoue le plan du jour (mêmes lectures et même rendu que `aujourdhui.py`, instantané `aujourdhui-AAAA-MM-JJ.md` compris).
2. Calcule l'état de chaque événement (`etat_jour`) et lance les agents de `etat_jour.agents_a_lancer` (table `agents` de
   docs/attentes/jeux/basketvibe.yaml), chacun par `claude -p --agent <nom>`, avec sa sortie attendue.
3. Écrit outputs/basketvibe/que-faire-AAAA-MM-JJ.md : ligne de statut des agents, une ligne « agent X non lancé : raison » par
   échec (jamais un silence), garde-fous, puis le plan.
4. Commit et push de outputs/ directement sur main (28/12, utilisateur : « qu'on ne crée plus de branche du tout ») ; main avancé par une
   autre session = rebase puis nouvel essai, jamais de forçage. « git : » dit « poussé sur main » ou la raison de l'échec.

Garde-fous : aucun achat, vente ni enchère (règle 2) — le script ne parle à aucun jeu, chaque agent reçoit l'interdiction ;
toute somme au-dessus de police.SEUIL_GROS_MONTANT écrite par un agent lancé par ce passage (15/12 : plus le détail), sans trace
police du jour, donne une ligne 🟥 ; la police passe par
`dossier.py` d'abord (colonne `avant` de la table).
Police des gros transferts (18/11) : toute enchère ou achat proposé de maximum > SEUIL dont l'enchère finit dans les 36 h →
`dossier.py <jeu> achat` puis `claude -p --agent police` (3 au plus par passage, au-delà une ligne de refus) ; sortie
outputs/basketvibe/police-AAAA-MM-JJ.md, poussée avec outputs/ sur main. La ligne du plan dit « police faite
à HH:MM, prix de l'export de HH:MM » (+ « à relire en jeu avant d'enchérir » au-delà de 2 h ; refus de la police en premier).

Lancer : python -I pipelines/passage_quotidien.py [--sans-agents] [--sans-git] [--relance]
"""
import argparse
import datetime as dt
import re
import shlex
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))  # python -I n'ajoute pas le dossier du script
RACINE = ICI.parent
BASE = RACINE / "outputs" / "basketvibe"
JEU = "basketvibe"

import amical_auto  # noqa: E402  (18/12 : interrupteur de l'amical)
from police import SEUIL_GROS_MONTANT  # noqa: E402

SEUIL = SEUIL_GROS_MONTANT[JEU]
_CLAUDE = object()  # sentinelle : chercher la CLI dans le PATH
SOMME = re.compile(r"(?<![\d\-/:.])(\d{1,3}(?:[  ]\d{3})+)(?![\d\-/:])")
OUTILS = "Read,Grep,Glob,Write,Edit,Bash(python:*),Bash(python3:*)"


def _fr(n: int) -> str:
    return f"{n:,}".replace(",", " ")


# ---- Garde-fous ------------------------------------------------------------------------------------------------------------

def texte_garde(res: list, base=BASE) -> tuple:
    """(texte, sorties) lus par la garde : seulement les sorties des agents LANCÉS par ce passage. 15/12 (utilisateur, ligne jugée
    inutile) : la garde lisait aussi le détail (table des prix et prix actuels du Marché, bloc 4) et les briefs déjà faits — 46
    sommes dont aucune n'était une proposition. Les achats du plan ont leur propre police (decisions_achat, alerte_police)."""
    sorties = [e["sortie"] for e in res if e.get("lance") and (Path(base) / e["sortie"]).is_file()]
    return "\n".join((Path(base) / s).read_text(encoding="utf-8") for s in sorties), sorties


def garde_fous(texte: str, police_du_jour: str, sources=()) -> list:
    """UNE ligne 🟥 (25/11 : lignes regroupées) quand une sortie d'agent du passage écrit une somme au-dessus du seuil de gros
    montant et que l'agent police n'a laissé aucune trace aujourd'hui ; 15/12 : en clair (quoi, où, action attendue)."""
    if police_du_jour.strip():
        return []
    sommes = sorted(s for s in {int(re.sub(r"\D", "", m)) for m in SOMME.findall(texte)} if s > SEUIL)
    if not sommes:
        return []
    quoi = f"la somme {_fr(sommes[0])}" if len(sommes) == 1 else f"{len(sommes)} sommes ({_fr(sommes[0])} à {_fr(sommes[-1])})"
    ou = f" dans {', '.join(sources)}" if sources else ""
    return [f"🟥 Transferts : un agent a écrit {quoi} au-dessus de {_fr(SEUIL)}{ou}, sans contrôle de la police aujourd'hui — "
            f"n'enchéris pas sur ces montants avant `python -I pipelines/dossier.py {JEU} achat` puis l'agent police"]


def consigne_agent(e: dict, jour, vendus=()) -> str:
    interdits = f"Ne fais jouer aucun de ces joueurs (leur vente est proposée au plan) : {', '.join(vendus)}. " if vendus else ""
    if e.get("agent") == "analyste":  # 03/12 (étape 1d-i) : l'analyste continue sur le rapport du code, sans en réécrire les chiffres
        r = rapport_de(e.get("cle"))
        interdits += (f"Pars du rapport de match {r.relative_to(RACINE)} (chiffres calculés par le code) : ne recalcule ni ne réécris "
                      "ses chiffres, cite ses sections. " if r else "Rapport de match du code absent : écris « rapport de match absent » "
                      "en première ligne et n'écris aucun chiffre de match. ")
    return (interdits +f"Jeu : BasketVibe. Horizon d'action = aujourd'hui {jour.isoformat()} (aucune action reportée à un autre jour). "
            f"Événement : {e['evenement']}. À faire : {e['consigne']}. "
            f"Écris ta sortie dans outputs/{JEU}/{e['sortie']} (fichier non vide). "
            f"Interdit : aucun achat, aucune vente, aucune enchère (règle 2) — tu proposes, l'utilisateur exécute. "
            f"Toute somme au-dessus de {_fr(SEUIL)} : écris « police requise », sans plafond d'enchère.")


# ---- Lancement des agents --------------------------------------------------------------------------------------------------

def _derniere(s) -> str:
    lignes = [l for l in (s or "").strip().splitlines() if l.strip()]
    return lignes[-1][:160] if lignes else "sans message"


def lancer_agent(e: dict, jour, base=BASE, executer=subprocess.run, claude=_CLAUDE, timeout_min=15, vendus=()) -> tuple:
    """(lancé ?, raison) : commande préalable (`avant`), puis `claude -p --agent`, puis contrôle de la sortie attendue."""
    claude = shutil.which("claude") if claude is _CLAUDE else claude
    if not claude:
        return False, "CLI claude introuvable"
    try:
        if e.get("avant"):
            r = executer(shlex.split(e["avant"]), cwd=RACINE, capture_output=True, text=True, timeout=300)
            if r.returncode:
                return False, f"commande préalable « {e['avant']} » en échec (code {r.returncode} : {_derniere(r.stderr)})"
        cmd = [claude, "-p", e.get("prompt") or consigne_agent(e, jour, vendus), "--agent", e["agent"], "--permission-mode", "acceptEdits",
               "--allowedTools", OUTILS, "--output-format", "text"]
        r = executer(cmd, cwd=RACINE, capture_output=True, text=True, timeout=timeout_min * 60)
    except subprocess.TimeoutExpired:
        return False, f"délai de {timeout_min} min dépassé"
    except OSError as x:
        return False, f"lancement impossible ({x})"
    if r.returncode:
        return False, f"code {r.returncode} : {_derniere(r.stderr or r.stdout)}"
    f = Path(base) / e["sortie"]
    if not f.is_file() or f.stat().st_size == 0:
        return False, f"sortie {e['sortie']} absente après l'exécution"
    return True, None


def _valider_fiche(chemin: Path) -> tuple:
    r = subprocess.run([sys.executable, "-I", str(RACINE / "pipelines" / "valider_fiche_basketvibe.py"), str(chemin)], cwd=RACINE,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    return r.returncode, (r.stdout or r.stderr).strip()


def valider_fiches(res: list, base=BASE, valider=_valider_fiche) -> tuple:
    """02/12 (étape 1a) : chaque fiche de match écrite par l'agent tactique passe le validateur. Refusée ou non validée :
    l'agent est compté non lancé (la fiche n'est jamais présentée comme valide) et une ligne d'alerte est rendue."""
    sortie, alertes = [], []
    for e in res:
        f = Path(base) / e.get("sortie", "")
        if e.get("agent") == "tactique" and e.get("type") == "match" and e.get("lance") and f.is_file():
            code, texte = valider(f)
            if code:
                detail = "; ".join(l.lstrip("- ") for l in texte.splitlines()[1:4]) or texte.splitlines()[0] if texte else "sans sortie"
                etat = "refusée par le validateur" if code == 1 else "non validée (données illisibles)"
                e = dict(e, lance=False, raison=f"fiche {etat} : {detail}")
                alertes.append(f"🟥 Tactique : fiche {e['sortie']} {etat} — ne pas la saisir ({detail})")
        sortie.append(e)
    return sortie, alertes


GENERATEURS = {"amical": "fiche_amical_basketvibe.py", "ligue": "fiche_ligue_basketvibe.py", "coupe": "fiche_ligue_basketvibe.py"}
DE_GENRE = {"amical": "d'amical", "ligue": "de ligue", "coupe": "de coupe"}


def est_amical(e: dict) -> bool:
    """02/12 (étape 1b) : fiche d'amical générée par le code, plus par l'agent tactique ; 03/12 (étape 1c) : ligue et coupe aussi."""
    return e.get("agent") == "tactique" and e.get("genre") in GENERATEURS


def generer_amical(e: dict, jour, executer=subprocess.run, base=BASE) -> tuple:
    """(écrite ?, raison) : python -I pipelines/<générateur du genre> <jour> <clé> ; porte fermée = raison « Étape 0 : … »."""
    genre = e.get("genre", "amical")
    cmd = [sys.executable, "-I", str(RACINE / "pipelines" / GENERATEURS[genre]), jour.isoformat(), str(e.get("cle"))]
    # 03/12 (étape 1c) : même chemin que la sortie prévue par etat_jour ; 16/12 : fiche périmée régénérée à la même place (amical aussi)
    if (genre != "amical" or e.get("perimee")) and e.get("sortie"):
        cmd += ["--sortie", str(Path(base) / e["sortie"])]
    try:
        r = executer(cmd, cwd=RACINE, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    except subprocess.TimeoutExpired:
        return False, f"générateur de fiche {DE_GENRE[genre]} : délai de 5 min dépassé"
    if r.returncode == 0:
        return True, None
    return False, _derniere(r.stdout or r.stderr)


def alertes_amical(res: list) -> list:
    """Porte fermée → « Étape 0 : exporte la page de l'amical … » (en tête du que-faire) ; autre échec → 🟥 Tactique."""
    out = []
    for e in res:
        if est_amical(e) and e["statut"] == "a_lancer" and not e.get("lance") and e.get("raison"):
            r = e["raison"]
            out.append(r if r.startswith("Étape 0") else f"🟥 Tactique : fiche {DE_GENRE[e['genre']]} {e['sortie']} non générée — {r}")
    return _uniques(out)  # 15/12 : deux amicaux fermés par la même porte donnaient deux fois la même Étape 0 (que-faire du 13/12)


def rapports_match(donnees, jour, executer=subprocess.run, base=BASE, jours=3) -> list:
    """03/12 (étape 1d-i), amicaux depuis le 28/12 : après chaque match joué et exporté (page du match en base) des `jours` derniers
    jours, python -I pipelines/rapport_match_basketvibe.py <jour du match> <clé> → briefs/<jour>-match-<clé>.md ; rapport déjà
    présent = pas de relance. Retour : alertes « 🟥 Analyse » des rapports non générés (l'agent analyste part de ce rapport)."""
    import etat_jour as ej
    import fiche_amical_basketvibe as fa
    alertes = []
    for r in ej._rows(donnees, "etat_match"):
        d = ej._date(r.get("day"))
        if r.get("competition_kind") not in ("ligue", "coupe", "amical") or not r.get("played") or not r.get("page_paris") or d is None \
                or not (jour - dt.timedelta(days=jours) <= d <= jour):
            continue
        cle = fa.cle_de(r["opponent"], d)
        if (Path(base) / "briefs" / f"{d.isoformat()}-match-{cle}.md").is_file():
            continue
        cmd = [sys.executable, "-I", str(RACINE / "pipelines" / "rapport_match_basketvibe.py"), d.isoformat(), cle]
        try:
            x = executer(cmd, cwd=RACINE, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=RAPPORT_MAX_S)
            if x.returncode != 0:
                alertes.append(f"🟥 Analyse : rapport du match {r['opponent']} ({d:%d/%m}) non généré — {_derniere(x.stdout or x.stderr)}")
        except subprocess.TimeoutExpired:
            alertes.append(f"🟥 Analyse : rapport du match {r['opponent']} ({d:%d/%m}) non généré — délai de 13 min dépassé (attente du rafraîchissement comprise)")
    return alertes


def rapport_de(cle, base=BASE):
    """Rapport de match du code pour la clé (briefs/*-match-<clé>.md), le plus récent ; None s'il manque."""
    fs = sorted((Path(base) / "briefs").glob(f"*-match-{cle}.md")) if cle else []
    return fs[-1] if fs else None


def generer_entrainement(e: dict, jour, executer=subprocess.run, base=BASE) -> tuple:
    """(écrit ?, raison) : python -I pipelines/rapport_entrainement_basketvibe.py --jour <jour> --sortie <sortie prévue> ; le
    script juge les conseils d'entraînement échus et écrit celui du cycle dans conseils.yaml (étape 1d-ii, 03/12)."""
    cmd = [sys.executable, "-I", str(RACINE / "pipelines" / "rapport_entrainement_basketvibe.py"), "--jour", jour.isoformat(),
           "--sortie", str(Path(base) / e["sortie"])]
    try:
        r = executer(cmd, cwd=RACINE, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    except subprocess.TimeoutExpired:
        return False, "rapport d'entraînement : délai de 5 min dépassé"
    return (True, None) if r.returncode == 0 else (False, _derniere(r.stdout or r.stderr))


def lancer_tous(prevus: list, jour, base=BASE, timeout_min=15, generer=generer_amical, **kw) -> list:
    res = []
    for e in prevus:
        e = dict(e)
        if e["statut"] == "a_lancer":
            if est_amical(e):
                e["lance"], e["raison"] = generer(e, jour)
            elif e.get("agent") == "rapport_entrainement":  # 03/12 (étape 1d-ii) : script à la place de l'agent entrainement
                e["lance"], e["raison"] = generer_entrainement(e, jour, base=base)
            else:
                e["lance"], e["raison"] = lancer_agent(e, jour, base=base, timeout_min=timeout_min, **kw)
        res.append(e)
    return res


# ---- Relance (22/11) --------------------------------------------------------------------------------------------------------
# Second passage du jour (16:30 Paris) : un aperçu de match exporté après le passage de 10:40 n'a aucune fiche avant le lendemain.
# --relance ne lance que les agents dont le prérequis (aperçu, page, rapport) est arrivé après le dernier passage du jour.

def horodatage_passage(base, jour):
    """Heure de Paris du dernier passage du jour (« généré le AAAA-MM-JJ HH:MM » de l'instantané) ; None sans instantané."""
    f = Path(base) / f"aujourdhui-{jour.isoformat()}.md"
    if not f.is_file():
        return None
    m = re.search(r"généré le (\d{4}-\d{2}-\d{2} \d{2}:\d{2})", f.read_text(encoding="utf-8")[:300])
    return dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M") if m else None


def filtrer_relance(prevus: list, etats: list, depuis) -> list:
    """Agents « a_lancer » dont la ligne d'état n'a pas reçu de prérequis après `depuis` : statut « inchange » (jamais lancés).
    Sans passage antérieur (depuis None), rien n'est filtré."""
    if depuis is None:
        return prevus
    arrivee = {l.get("id"): l.get("arrivee") for l in etats}
    res = []
    for e in prevus:
        a = arrivee.get(e["id"])
        # 16/12 (point 1) : une fiche périmée l'est par une donnée arrivée (effectif, match joué, aperçu, test) : jamais écartée
        if e["statut"] == "a_lancer" and not e.get("perimee") and not (a is not None and a > depuis):
            e = dict(e, statut="inchange", raison=f"aucun prérequis arrivé depuis le passage de {depuis:%H:%M}")
        res.append(e)
    return res


# ---- Police des gros transferts (18/11) ------------------------------------------------------------------------------------
# Toute enchère ou achat proposé dont le maximum dépasse SEUIL et dont l'enchère finit dans les 36 h : dossier.py puis l'agent
# police, lancés par la routine (3 au plus par passage). La ligne reste une proposition : accord écrit requis (règle 2).
POLICES_MAX = 3
HORIZON_POLICE_H = 36
PRIX_FRAIS_H = 2
REFUS = ("ne pas acheter", "ne pas vendre")


def _date(v):
    if v in (None, ""):
        return None
    return v if isinstance(v, dt.datetime) else dt.datetime.fromisoformat(str(v)[:19])


def candidats_police(cibles: list, decisions, maintenant, seuil=SEUIL, horizon_h=HORIZON_POLICE_H) -> list:
    """Décisions d'achat ouvertes (S['cibles'] : max) et annonces que le moteur unique décide d'acheter (etat_jour.decisions_achat,
    09/12 : plus le plafond de revente de gold.bv_market_bargains) de plafond > seuil dont la fin tombe dans les `horizon_h` heures ; fin inconnue : exclue (pas
    de plafond à donner loin de la fin). Un joueur une fois. `decisions` : dict {auction_id: décision} ou liste de décisions."""
    decisions = list(decisions.values()) if isinstance(decisions, dict) else list(decisions or ())
    lim, vus, res = maintenant + dt.timedelta(hours=horizon_h), set(), []
    lignes = [(c.get("nom"), c.get("max"), c.get("fin")) for c in cibles] \
        + [(d.get("nom"), d.get("plafond"), d.get("fin")) for d in decisions if d.get("decision") == "acheter"]
    for nom, mx, fin in lignes:
        fin = _date(fin)
        if not nom or mx in (None, "") or float(mx) <= seuil or fin is None or not maintenant < fin <= lim \
                or str(nom).lower() in vus:
            continue
        vus.add(str(nom).lower())
        res.append({"nom": str(nom), "max": float(mx), "fin": fin, "type": "achat"})
    return res


def candidats_plan(donnees, S, maintenant, seuil=SEUIL, horizon_h=HORIZON_POLICE_H) -> list:
    """19/11 (consigne de l'utilisateur) : lignes de vente du plan (etat_jour.ventes_du_jour, mêmes seuils que le plan) dont le prix
    attendu dépasse le seuil (annonce à créer, pas de fin). 09/12 : les achats viennent seulement de candidats_police (décisions du
    moteur unique). Joueur déjà nommé par la police du jour (S['police']) : exclu."""
    import etat_jour as ej
    import que_faire_blocs as qfb
    o = ej.charger_offres()
    refus, deja = S.get("refus_police", ""), str(S.get("police", "")).lower()
    if ej.ventes_a_valider(o):  # 10/12 (utilisateur) : ancienne règle fermée ; 22/12 : ventes de la rotation (vente_rotation.py)
        import vente_rotation as vr
        return [{"nom": j["nom"], "max": float(j["prix"]), "fin": None, "type": "vente"} for j in vr.depuis_donnees(donnees, S).get("vendre", [])
                if j["prix"] is not None and float(j["prix"]) > seuil and j["nom"].lower() not in deja]
    ventes = ej.ventes_du_jour(donnees, o, qfb._tolerance(donnees), f"{S.get('police', '')}\n{refus}")[:int(o["max_ventes"])]
    res = [{"nom": x["nom"], "max": float(x["prix"]), "fin": None, "type": "vente"} for x in ventes if float(x["prix"]) > seuil]
    return [c for c in res if c["nom"].lower() not in deja]


def candidats_achat(donnees, S, maintenant) -> list:
    """09/12 (utilisateur, « un seul calcul du prix d'achat ») : candidats d'achat de la police = décisions de etat_jour.decisions_achat
    à la capacité du plan (etat_jour.capacite_restante). Joueur déjà nommé par la police du jour : exclu."""
    import etat_jour as ej
    da = ej.decisions_achat(donnees, ej.capacite_restante(donnees, S, maintenant), S, maintenant)
    deja = str(S.get("police", "")).lower()
    return [c for c in candidats_police(S.get("cibles", []), da["decisions"], maintenant) if c["nom"].lower() not in deja]


def consigne_police(c: dict, jour) -> str:
    t = c.get("type", "achat")  # 19/11 : achat (enchère) ou vente (ligne de vente du plan)
    verbe = "acheter" if t == "achat" else "vendre"
    quand = f"fin d'enchère {c['fin']:%d/%m %H:%M}" if c.get("fin") else "annonce à créer"
    return (f"Jeu : BasketVibe. Type : {t}. Joueur : {c['nom']}, {'maximum proposé' if t == 'achat' else 'prix attendu'} {_fr(int(c['max']))}, "
            f"{quand}. Horizon d'action = aujourd'hui {jour.isoformat()}. "
            f"Dossier : outputs/{JEU}/dossier/{jour.isoformat()}-{t}.md. Brouillon : la ligne du plan du jour sur {c['nom']}. "
            f"Plafond : 12 appels d'outil, 3 minutes. Ajoute à outputs/{JEU}/police-{jour.isoformat()}.md une section "
            f"« ## {t} — {c['nom']} — HH:MM » (Verdict, Décision ; écris « ne pas {verbe} {c['nom']} » si tu refuses). "
            f"Interdit : aucun achat, aucune vente, aucune enchère (règle 2) — tu proposes, l'utilisateur exécute.")


def lancer_polices(cands: list, jour, base=BASE, horloge=None, plafond=POLICES_MAX, **kw) -> list:
    """[{nom, lance, raison, heure}] : dossier.py (`avant`) puis `claude -p --agent police` pour les `plafond` premiers ;
    au-delà, refus avec message. Lancée = la trace du jour nomme le joueur après l'exécution."""
    if horloge is None:
        import aujourdhui as auj
        horloge = auj.heure_paris_naive
    sortie, res = f"police-{jour.isoformat()}.md", []
    for i, c in enumerate(cands):
        r = dict(c, lance=False, raison=None, heure=None)
        if i >= plafond:
            r["raison"] = f"plafond de {plafond} polices par passage atteint — lance-la en session (dossier.py puis agent police)"
        else:
            e = {"agent": "police", "sortie": sortie, "prompt": consigne_police(c, jour),
                 "avant": f"python -I pipelines/dossier.py {JEU} {c.get('type', 'achat')} --mots {shlex.quote(c['nom'])} --date {jour.isoformat()}"}
            ok, raison = lancer_agent(e, jour, base=base, timeout_min=kw.pop("timeout_min", 5), **kw)
            f = Path(base) / sortie
            if ok and c["nom"].lower() not in f.read_text(encoding="utf-8").lower():
                ok, raison = False, f"{sortie} ne nomme pas {c['nom']} après l'exécution"
            r.update(lance=ok, raison=raison, heure=horloge() if ok else None)
        res.append(r)
    return res


def polices_non_lancees(res: list) -> list:
    return [f"police non lancée pour {r['nom']} (maximum {_fr(int(r['max']))}) : {r['raison']}" for r in res if not r["lance"]]


def verdict_police(police_txt: str, nom: str):
    """« ne pas acheter » / « ne pas vendre » si une section de la trace police qui nomme `nom` le dit, sinon None."""
    for s in re.split(r"\n(?=## )", police_txt.lower()):
        if nom.lower() in s:
            v = next((x for x in REFUS if f"{x} {nom.lower()}" in s
                      or any(x in l for l in s.splitlines() if l.lstrip("- ").startswith("décision"))), None)
            if v:
                return v
    return None


def annoter(rendu: str, res: list, police_txt: str, prix_export, maintenant) -> str:
    """Lignes d'enchère ou d'achat du plan qui nomment un joueur contrôlé : « police faite à HH:MM, prix de l'export de HH:MM »
    (+ « à relire en jeu avant d'enchérir » si les prix ont plus de 2 h) ; refus de la police écrit en premier."""
    faits = [r for r in res if r["lance"]]
    out = []
    for l in rendu.splitlines():
        r = next((r for r in faits if r["nom"].lower() in l.lower()
                  and re.search(r"ench[èe]r|achet|achat|revente", l, re.I)), None)
        if r is None or not l.lstrip().startswith(("-", "|")):
            out.append(l)
            continue
        if prix_export is None:
            fin = f" — police faite à {r['heure']:%H:%M}, heure de l'export des prix inconnue — à relire en jeu avant d'enchérir"
        else:
            jour = "" if prix_export.date() == maintenant.date() else f" du {prix_export:%d/%m}"
            fin = f" — police faite à {r['heure']:%H:%M}, prix de l'export{jour} de {prix_export:%H:%M}"
            if maintenant - prix_export > dt.timedelta(hours=PRIX_FRAIS_H):
                fin += " — à relire en jeu avant d'enchérir"
        v = verdict_police(police_txt, r["nom"])
        tete = f"Police : {v} — " if v else ""
        if l.lstrip().startswith("|"):
            cel = l.rstrip().split("|")
            i = 3 if len(cel) >= 5 else len(cel) - 2
            cel[i] = f" {tete}{cel[i].strip()}{fin} "
            out.append("|".join(cel))
        else:
            ind, corps = l[:len(l) - len(l.lstrip())], l.lstrip()[1:].lstrip()
            out.append(f"{ind}- {tete}{corps}{fin}")
    return "\n".join(out)


# ---- Rendu -----------------------------------------------------------------------------------------------------------------

def _uniques(lignes) -> list:
    """Lignes dans l'ordre, chacune une fois (15/12, règle N51 : une même décision n'est rendue qu'une fois)."""
    vus = set()
    return [l for l in lignes if not (l in vus or vus.add(l))]


def _non_lances_groupes(res: list) -> list:
    """[(agent, raison, [entrées])] des agents non lancés, regroupés par (agent, raison), dans l'ordre de première apparition.
    15/12 : le 13/12, deux amicaux fermés par la même porte donnaient deux fois « tactique non lancé » avec la même raison."""
    groupes = {}
    for e in res:
        if e["statut"] == "refus" or (e["statut"] == "a_lancer" and not e.get("lance")):
            groupes.setdefault((e["agent"], e["raison"]), []).append(e)
    return [(a, r, es) for (a, r), es in groupes.items()]


def non_lances(res: list) -> list:
    out = []
    for agent, raison, es in _non_lances_groupes(res):
        if len(es) == 1:
            out.append(f"agent {agent} non lancé : {raison}")
        else:
            quoi = " ; ".join(str(e.get("evenement") or e.get("sortie") or e.get("id")) for e in es)
            out.append(f"agent {agent} non lancé pour {len(es)} événements ({quoi}) : {raison}")
    return out


def statut_agents(res: list) -> str:
    if not res:
        return "Agents : aucun à lancer"
    morceaux, groupes = [], {(a, r): es for a, r, es in _non_lances_groupes(res)}
    for e in res:
        if e["statut"] == "deja_fait":
            morceaux.append(f"{e['agent']} déjà fait ({e['sortie']})")
        elif e["statut"] == "a_lancer" and e.get("lance"):
            morceaux.append(f"{e['agent']} lancé → {e['sortie']}")
        else:
            nb = len(groupes.get((e["agent"], e["raison"]), [e]))
            morceaux.append(f"{e['agent']} non lancé{f' ×{nb}' if nb > 1 else ''} ({e['raison']})")
    morceaux = _uniques(morceaux)
    n = sum(1 for e in res if e.get("lance"))
    return f"Agents : {n} lancé{'s' if n > 1 else ''} sur {len(res)} prévu{'s' if len(res) > 1 else ''} — " + " · ".join(morceaux)


def lignes_composition(rendu: str) -> list:
    """Lignes du tableau du plan de catégorie Composition (23/11 : chacune porte le lien GitHub complet du brief)."""
    return [l for l in rendu.splitlines() if re.match(r"\|[^|]*\|\s*Composition\s*\|", l)]


def refaites_du_passage(res: list) -> dict:
    """16/12 (point 1) : {fiche: {ok, raison, avant}} des fiches périmées que ce passage a voulu régénérer (entrées tactique
    « perimee » d'etat_jour.agents_a_lancer) : ok = régénérée ET validée. Entrée illisible : ignorée, jamais d'exception."""
    out = {}
    for e in res or []:
        try:
            if e.get("agent") == "tactique" and e.get("perimee") and e.get("sortie") and e.get("statut", "a_lancer") == "a_lancer":
                out[e["sortie"]] = {"ok": bool(e.get("lance")), "raison": None if e.get("lance") else (e.get("raison") or "raison inconnue"),
                                    "avant": e.get("effectif_avant")}
        except Exception:  # noqa: BLE001
            continue
    return out


def _bloc_saisie(e, ech, texte, maintenant, refaite):
    """Bloc d'un match de « À saisir aujourd'hui » ; None si la fiche n'a pas d'Écran 1. Fiche périmée (fiche_perimee.perimee, lue
    par etat_jour) ou régénération en échec : ligne rouge, jamais le tableau (16/12, point 1)."""
    import fiche_perimee as fp
    tete = f"### {e['evenement']} — échéance {ech:%d/%m %H:%M}"
    if refaite is not None and not refaite["ok"]:
        raison = (e.get("perimee") or "fiche périmée") + f" ; régénération en échec : {refaite['raison']}"
        return f"{tete}\n\n🟥 Fiche périmée, ne pas la saisir : {raison}"
    if e.get("perimee") and refaite is None:
        return f"{tete}\n\n🟥 Fiche périmée, ne pas la saisir : {e['perimee']}"
    m = re.search(r"^### Écran 1.*?(?=^## |\Z)", texte, re.S | re.M)
    if not m:
        return None
    g = fp.entete(texte)
    quand = f"{g['genere']:%d/%m %H:%M}" if g else "?"
    if refaite is not None:  # régénérée et validée par ce passage
        tete += f" — fiche refaite le {quand} (effectif du {g['effectif_txt'] if g else 'inconnu'} au lieu du {refaite.get('avant') or 'inconnu'}"
        tete += (f", aperçu adverse {g['apercu_txt']})" if g and e.get("genre") in ("ligue", "coupe") else ")")
    elif e.get("genre") in ("ligue", "coupe") and g:
        tete += f" — fiche faite le {quand} après tes exports (effectif {g['effectif_txt']}, aperçu adverse {g['apercu_txt']})"
    if e.get("genre") in ("ligue", "coupe"):
        tete += f" — après la saisie, exporte la page du match sauvegardé avant {ech:%H:%M}"
    if e.get("perimee"):  # régénérée mais encore signalée périmée (donnée de la base incohérente) : dit, pas caché
        tete += f"\n\n🟥 Fiche refaite mais encore signalée périmée : {e['perimee']}"
    if e.get("perimee_erreur"):  # contrôle en échec : ancien comportement (recopiée) + ligne rouge
        tete += f"\n\n🟥 Contrôle « fiche périmée » en échec ({e['perimee_erreur']}) : fiche recopiée sans ce contrôle"
    return tete + "\n\n" + m.group(0).strip()


def a_saisir(etats: list, maintenant, base=BASE, refaites=None) -> str:
    """Section « À saisir aujourd'hui » : tableaux Écran 1, 2 et 3 de chaque brief à saisir aujourd'hui (horizon_saisie, copie
    unique de la règle, la même que la mention de la fiche), par échéance, recopiés tels quels (23/11 : l'utilisateur n'ouvre rien
    d'autre). 15/12 (utilisateur) : la ligue et la coupe disent que la fiche est faite après ses exports (commentaire « généré le »
    de la fiche) et demandent l'export de la page du match sauvegardé avant le verrou (règle du 24/11).
    16/12 (point 1) : fiche périmée (e["perimee"], etat_jour ← fiche_perimee.perimee) ou régénération en échec (`refaites`, de
    refaites_du_passage) → « 🟥 Fiche périmée, ne pas la saisir : <raison> » à la place du tableau ; fiche refaite → « fiche refaite
    le JJ/MM HH:MM (effectif du … au lieu du …) ». Une erreur sur un match : ligne rouge, les autres matchs restent."""
    import fiche_html_basketvibe
    import horizon_saisie
    refaites = refaites or {}
    blocs, vus = [], set()
    try:
        ordre = sorted(etats, key=lambda e: e.get("echeance") if isinstance(e.get("echeance"), dt.datetime) else dt.datetime.max)
    except Exception:  # noqa: BLE001
        ordre = list(etats or [])
    for e in ordre:
        try:
            f, ech = e.get("fiche"), e.get("echeance")
            if e.get("type") != "match" or not f or e.get("declaree") or not horizon_saisie.a_saisir_aujourdhui(ech, maintenant) or f in vus:
                continue
            chemin = Path(base) / f
            if not chemin.is_file():
                continue
            vus.add(f)
            b = _bloc_saisie(e, ech, chemin.read_text(encoding="utf-8"), maintenant, refaites.get(f))
            if b:
                rouge = fiche_html_basketvibe.lien_page(f, base=base) if "### Écran 1" in b else None  # 28/12 : page à cases rouges
                blocs.append(b.replace("\n\n### Écran 1", f"\n\nCases à changer en rouge : {rouge}\n\n### Écran 1", 1) if rouge else b)
        except Exception as x:  # noqa: BLE001 — le passage ne tombe jamais sur la section
            blocs.append(f"### {e.get('evenement', 'match')}\n\n🟥 Section « À saisir » illisible pour ce match "
                         f"({type(x).__name__} : {str(x)[:100]}) : ouvre la fiche {e.get('fiche')} et vérifie-la avant de saisir")
    return ("## À saisir aujourd'hui\n\n" + "\n\n".join(blocs) + "\n") if blocs else ""


def joueurs_en_vente(rendu: str) -> list:
    """Noms des joueurs dont une ligne « vente : Prénom Nom (… » est au plan."""
    return sorted({m.strip() for m in re.findall(r"vente : ([^,(|]+?) \(", rendu)})


def fiches_avec_vendus(base, fichiers, vendus: list) -> list:
    """(fiche, nom) pour chaque joueur en vente qui a des minutes > 0 à l'Écran 2 d'une fiche."""
    import composition as comp
    res = []
    for f in sorted(set(fichiers)):
        chemin = Path(base) / f
        lue = comp.lire_fiche(chemin.read_text(encoding="utf-8")) if chemin.is_file() else None
        for c in (lue[0] if lue else []):
            joue = re.sub(r"\D", "", str(c[7])) not in ("", "0")
            if joue and any(v.lower().split()[-1] == str(c[0]).lower().split()[-1] for v in vendus):
                res.append((str(f), str(c[0])))
    return res


def liens_md(jour) -> str:
    """Lien complet du fichier de police : le nom seul existe pour deux jeux, `liens.lier` ne le résout pas (30/12)."""
    import liens
    return liens.md(f"outputs/basketvibe/police-{jour.isoformat()}.md")


def que_faire(jour, plan: str, res: list, gardes: list, alerte, polices=(), saisie="") -> str:
    t = [f"# Que faire — BasketVibe — {jour:%d/%m/%Y}", "",
         "Propositions seulement : aucun achat, aucune vente, aucune enchère sans ton accord écrit (règle 2).", ""]
    if alerte:
        t += [f"🟥 {alerte}", ""]
    gardes = _uniques(gardes)  # 15/12 : une garde venue de deux blocs n'est écrite qu'une fois (que-faire du 13/12)
    etape0 = [g for g in gardes if g.startswith("Étape 0")]  # 02/12 (étape 1b) : la porte de l'amical passe en tête
    gardes = [g for g in gardes if g not in etape0]
    t += etape0 + ([""] if etape0 else [])
    t += [statut_agents(res), ""]
    t += [f"- {l}" for l in non_lances(res)] + ([""] if non_lances(res) else [])
    if polices:
        n = sum(1 for r in polices if r["lance"])
        t += [f"Police : {n} lancée{'s' if n > 1 else ''} sur {len(polices)} (maximum > {_fr(SEUIL)}, fin dans {HORIZON_POLICE_H} h, "
              f"{POLICES_MAX} au plus)" + (f" → {liens_md(jour)}" if n else ""), ""]  # 26/12 : 0 lancée, pas de fichier
        t += [f"- {l}" for l in polices_non_lancees(polices)] + ([""] if polices_non_lancees(polices) else [])
    t += gardes + ([""] if gardes else [])
    t += [saisie] if saisie else []
    return "\n".join(t + [plan.rstrip(), ""])


# ---- Git -------------------------------------------------------------------------------------------------------------------

BRANCHE_PASSAGE = "main"  # 28/12 (utilisateur) : aucune branche ; remplace claude/passage-quotidien (403 sur main le 17/11)


def commit_push(fichiers: list, jour, executer=subprocess.run, branche=BRANCHE_PASSAGE, attente=time.sleep) -> tuple:
    """(ok, message) : add, commit si quelque chose change, push de HEAD sur `branche` (main), 4 nouvelles tentatives (2, 4, 8, 16 s),
    chacune après un rebase sur la branche distante (une autre session a pu la faire avancer) ; jamais de forçage."""
    run = lambda c: executer(c, cwd=RACINE, capture_output=True, text=True)  # noqa: E731
    r = run(["git", "add", "--", *fichiers])
    if r.returncode:
        return False, f"git add en échec : {_derniere(r.stderr)}"
    if run(["git", "diff", "--cached", "--quiet"]).returncode == 0:
        return True, "rien à commiter"
    r = run(["git", "commit", "-m", f"Passage quotidien BasketVibe du {jour.isoformat()} (routine planifiée)"])
    if r.returncode:
        return False, f"git commit en échec : {_derniere(r.stderr or r.stdout)}"
    for i in range(5):
        r = run(["git", "push", "origin", f"HEAD:refs/heads/{branche}"])
        if r.returncode == 0:
            return True, f"poussé sur {branche}"
        if "403" in f"{r.stderr or ''}{r.stdout or ''}":
            return False, PUSH_403  # refus de droits : réessayer ne change rien
        if i < 4:
            attente(2 ** (i + 1))
            p = run(["git", "pull", "--rebase", "--autostash", "origin", branche])
            if p.returncode and "CONFLICT" in f"{p.stdout or ''}{p.stderr or ''}":
                run(["git", "rebase", "--abort"])
                return False, f"conflit avec {branche} : commit gardé dans la session, pas poussé"
    return False, f"git push en échec : {_derniere(r.stderr)}"


PUSH_403 = "403 sur main — droits d'écriture de l'application GitHub à donner"


# ---- Étiquettes d'expérience ----------------------------------------------------------------------------------------------

def etiqueter_experiences(executer=subprocess.run) -> str:
    """18/11 : `experiences_deduites.py --ecrire` avant le plan ; les lignes écrites dans outputs/basketvibe/fait-*.md partent
    avec les autres sorties de la routine (commit_push sur main). Échec : une ligne, jamais un arrêt.
    18/12 (étape 2) : amical_auto faux, en pause (ces étiquettes ne servent qu'aux tests d'amical)."""
    if not amical_auto.actif():
        return "étiquettes d'expérience : en pause (tests d'amical en pause)"
    try:
        r = executer([sys.executable, "-I", str(ICI / "experiences_deduites.py"), "--ecrire"], cwd=RACINE,
                     capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired) as x:
        return f"étiquettes d'expérience : lancement impossible ({x})"
    if r.returncode:
        return f"étiquettes d'expérience en échec (code {r.returncode} : {_derniere(r.stderr or r.stdout)})"
    return f"étiquettes d'expérience : {_derniere(r.stdout)}"


# ---- Base indisponible (24/11) ----------------------------------------------------------------------------------------------
# Le 24/11 à 17:40, base saturée : 66 requêtes sur 66 en échec, et le passage --relance a écrasé le que-faire du matin.
# Désormais : plus de la moitié des requêtes en échec (sonde avant toute écriture, puis lecture du plan) → rien n'est écrasé
# (que-faire, briefs, instantané, outputs) ; une ligne 🟥 « base indisponible » en tête d'un fichier à part, puis sortie (code 2).
SONDES = ("select 1 as ok", "select count(*) as n from core.rafraichi_etat", "select max(id) as m from bronze.raw_pages")


def sonde_base(executer, sondes=SONDES):
    """Message d'échec si plus de la moitié des sondes échouent, sinon None. `executer(sql)` lève en cas d'échec."""
    import aujourdhui as auj
    erreurs = []
    for q in sondes:
        try:
            executer(q)
        except SystemExit as e:  # sql.py termine par sys.exit(message)
            erreurs.append(str(e))
        except Exception as e:  # noqa: BLE001
            erreurs.append(f"{type(e).__name__}: {e}")
    if auj.echec_massif(erreurs, len(sondes)):
        return f"{len(erreurs)} sondes sur {len(sondes)} en échec ({_derniere(erreurs[-1])})"
    return None


def fichier_indisponible(base, jour):
    return Path(base) / f"base-indisponible-{jour.isoformat()}.md"


# ---- Vues périmées (25/11) --------------------------------------------------------------------------------------------------
# Les 8 vues matérialisées (gold.bv_match_report_m depuis le 03/12) sont rafraîchies ensemble, dans une seule transaction (core.rafraichir_vues) : elles ont toutes l'âge
# de core.rafraichi_etat.rafraichi_a. vues_perimees(executer, seuil_h) : périmées si des pages sont arrivées depuis ce rafraîchissement
# et qu'il date de plus de seuil_h heures (conseils_basketvibe.py, seuil 0). Le passage lit vues_en_attente (15/12, ci-dessous) :
# PEREMPTION_H (3 h) est retiré, aucun seuil d'âge ne sert plus au passage.
VUES_MAT = ("core.standing", "core.player_daily", "gold.match_objective", "gold.daily_alerts", "gold.bv_sell_candidates",
            "gold.bv_sell_replacement", "gold.bv_matchs_autres", "gold.bv_match_report_m")
RAPPORT_MAX_S = 13 * 60  # rapport de match : attente du rafraîchissement de gold.bv_match_report_m (12 min) comprise
# 16/12 (sql/core/044) : max_page = dernière page BasketVibe (jeu_du_passage de docs/attentes/passages.yaml) : une page d'un autre
# jeu ne rend plus la vue périmée pour le rapport de match lancé par le passage.
SQL_FRAICHEUR = ("select rafraichi_a, last_page_id, (select max(p.id) from bronze.raw_pages p where lower(p.game) = 'basketvibe') as max_page, "
                 "now() as maintenant from core.rafraichi_etat where id = 1")


def _instant(v):
    if v in (None, ""):
        return None
    return v if isinstance(v, dt.datetime) else dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))


def vues_perimees(executer, seuil_h, vues=VUES_MAT):
    """Message « vues périmées : vue âge, … » si des pages sont arrivées depuis le dernier rafraîchissement et qu'il a plus de
    `seuil_h` heures ; None sinon (lecture impossible comprise : la sonde de la base couvre déjà la panne)."""
    try:
        cols, lignes = executer(SQL_FRAICHEUR)
    except (SystemExit, Exception):  # noqa: BLE001
        return None
    if not lignes:
        return None
    r = dict(zip(cols, lignes[0]))
    raf, maint = _instant(r.get("rafraichi_a")), _instant(r.get("maintenant"))
    if r.get("last_page_id") is not None and r.get("max_page") is not None and int(r["last_page_id"]) >= int(r["max_page"]):
        return None
    if raf is not None and maint is not None and (maint - raf).total_seconds() <= seuil_h * 3600:
        return None
    if raf is None or maint is None:
        return "vues périmées : " + " · ".join(f"{v} âge inconnu" for v in vues) + " (aucun rafraîchissement réussi connu)"
    age = (maint - raf).total_seconds() / 3600
    from zoneinfo import ZoneInfo
    quand = raf.astimezone(ZoneInfo("Europe/Paris"))
    return ("vues périmées : " + " · ".join(f"{v} {age:.1f} h" for v in vues)
            + f" (dernier rafraîchissement le {quand:%d/%m à %H:%M}, pages arrivées depuis ; plafond {seuil_h} h)")


# 15/12 (correctif du passage, sql/core/043) : pour le passage, les vues sont périmées dès qu'une page BasketVibe (16/12,
# sql/core/044 ; avant : d'un jeu de core.rafraichir_jeux()) est en attente (id > last_page_id), quel que soit l'âge du dernier rafraîchissement. Le rafraîchissement est
# demandé et attendu par l'étape 0 de la routine (rafraichir_avant_aujourdhui.py --passage --attendre, docs/routine-quotidienne.md) ;
# le passage ne le demande pas lui-même. Une page encore en attente = échec, coupure ou base hors service : base-indisponible.
ETAPE_0 = "python -I pipelines/rafraichir_avant_aujourdhui.py --passage --attendre"
# 16/12 (sql/core/044) : pages BasketVibe seulement (jeu_du_passage de docs/attentes/passages.yaml, cas_critere_passage).
_EN_ATTENTE = "from bronze.raw_pages p where p.id > coalesce(e.last_page_id, 0) and lower(p.game) = 'basketvibe'"
SQL_ATTENTE = ("select e.rafraichi_a, e.demande_passage_a, e.debut_a, now() as maintenant, "
               f"(select count(*) {_EN_ATTENTE}) as en_attente, (select min(p.inserted_at) {_EN_ATTENTE}) as plus_ancienne "
               "from core.rafraichi_etat e where e.id = 1")


def vues_en_attente(executer):
    """« vues périmées : <raison> — N page(s) … » si une page BasketVibe est en attente ; None sinon (lecture impossible
    comprise : la sonde de la base couvre la panne). Raison : « rafraîchissement demandé à HH:MM, non terminé » (demande du jour
    sans rafraîchissement réussi depuis), « … terminé à HH:MM ; pages arrivées depuis » ou « aucun rafraîchissement demandé par
    ce passage (étape 0 : …) »."""
    from zoneinfo import ZoneInfo
    try:
        cols, lignes = executer(SQL_ATTENTE)
    except (SystemExit, Exception):  # noqa: BLE001
        return None
    if not lignes:
        return None
    r = dict(zip(cols, lignes[0]))
    n = int(r.get("en_attente") or 0)
    if n == 0:
        return None
    paris = ZoneInfo("Europe/Paris")
    raf, dem, anc, maint = (_instant(r.get(k)) for k in ("rafraichi_a", "demande_passage_a", "plus_ancienne", "maintenant"))
    raf, dem, anc, maint = (v.astimezone(paris) if v is not None else None for v in (raf, dem, anc, maint))
    if dem is not None and maint is not None and dem.date() == maint.date():
        raison = (f"rafraîchissement demandé à {dem:%H:%M}, non terminé" if raf is None or raf < dem
                  else f"rafraîchissement demandé à {dem:%H:%M}, terminé à {raf:%H:%M} ; pages arrivées depuis")
    else:
        raison = f"aucun rafraîchissement demandé par ce passage (étape 0 : {ETAPE_0})"
    depuis = f" depuis {anc:%H:%M}" if anc is not None else ""
    dernier = f"dernier rafraîchissement réussi le {raf:%d/%m à %H:%M}" if raf is not None else "aucun rafraîchissement réussi connu"
    return f"vues périmées : {raison} — {n} page(s) BasketVibe en attente{depuis} ; {dernier}"


# 23/12 (lot 5, docs/etudes/2026-12-23-rafraichissement-30s.md) : après les exports, le passage attend lui-même au lieu de sortir
# en code 2 (23/12 : lancé avant la fin du rafraîchissement). Borné : rafraîchissement mesuré à 16-45 s ce jour-là.
ATTENTE_APRES_EXPORTS_S = 180


def attendre_rafraichissement(executer, max_s=ATTENTE_APRES_EXPORTS_S, appel=None, pause=time.sleep, horloge=time.monotonic):
    """Demande le rafraîchissement et attend qu'aucune page BasketVibe ne reste en attente, `max_s` au plus. Rend le message
    « vues périmées » restant, ou None. Demande impossible : le dit et rend le message."""
    reste = vues_en_attente(executer)
    t0 = horloge()
    while reste and horloge() - t0 < max_s:
        try:
            if appel is None:
                import rafraichir_avant_aujourdhui as ra
                appel = ra.avec_repli(ra.appeler)
            print(appel(), flush=True)
        except (SystemExit, Exception) as x:  # noqa: BLE001 — le passage dira « base indisponible » avec le message
            print(f"rafraîchissement non demandé : {x}")
            break
        pause(5)
        reste = vues_en_attente(executer)
    return reste


# ---- Durée du rafraîchissement (03/12) -------------------------------------------------------------------------------------
# Les jobs pg_cron coupent core.rafraichir_vues à 15 min (statement_timeout, 8 min jusqu'au 03/12, sql/core/037). Une coupure
# annule la transaction : core.rafraichi_etat n'est pas mis à jour et les 8 vues restent périmées. assistant_ro ne lit pas
# cron.job_run_details : une coupure se voit à une demande (demande_a) restée sans exécution réussie au-delà de la coupure + 1 min
# de démarrage, hors créneaux bloqués des passages (core.rafraichir_bloque, tirés de docs/attentes/passages.yaml, Paris).
COUPURE_MIN = 15
# 11/12 (sql/core/041) : sans demande explicite, au plus un rafraîchissement par INTERVALLE_AUTO_MIN minutes (core.rafraichi_etat.debut_a),
# et seulement pour une page d'un jeu de core.rafraichir_jeux() (copies SQL : test_sql_rafraichir).
INTERVALLE_AUTO_MIN = 60
# 15/12 (sql/core/042, point D3) : un rafraîchissement automatique attend SILENCE_AUTO_MIN minutes sans page des jeux des vues,
# sauf si la plus ancienne page en attente a ATTENTE_MAX_AUTO_MIN minutes (plafond de retard). Copies SQL : test_sql_rafraichir.
SILENCE_AUTO_MIN = 20
ATTENTE_MAX_AUTO_MIN = 120
# 15/12 (D6) : 13 min, au-dessus des durées réussies du 09/12 au 14/12 (486 à 652 s) ; 10 min les signalait à tort.
DUREE_ALERTE_MIN = 13
PASSAGES = RACINE / "docs" / "attentes" / "passages.yaml"


def creneaux_bloques(chemin=PASSAGES) -> tuple:
    """((début, fin), …) des passages actifs de docs/attentes/passages.yaml : heure − avant_min à heure + apres_min (Paris).
    Les jours ne sont pas lus : un créneau sert ici à taire une alerte de demande bloquée, jamais à en lancer une."""
    import yaml
    conf = yaml.safe_load(Path(chemin).read_text(encoding="utf-8")) or {}
    res = []
    for p in conf.get("passages") or []:
        if p.get("actif"):
            h = dt.datetime.combine(dt.date(2026, 1, 1), dt.time.fromisoformat(str(p["heure"])))
            res.append(((h - dt.timedelta(minutes=conf["avant_min"])).time(), (h + dt.timedelta(minutes=conf["apres_min"])).time()))
    # 28/12 : un créneau qui passe minuit (23:46-00:36 pour le passage de 00:01) est coupé en deux : (23:46, fin du jour) et (00:00, 00:36)
    coupes = [x for a, b in res for x in (((a, dt.time.max), (dt.time.min, b)) if a > b else ((a, b),))]
    return tuple(sorted(coupes))


CRENEAUX_BLOQUES = creneaux_bloques()
SQL_RAFRAICHI = ("select debut_a, rafraichi_a, duree_ms, demande_a, now() as maintenant from core.rafraichi_etat where id = 1")


def _mmss(ms) -> str:
    s = int(round(float(ms) / 1000))
    return f"{s // 60} min {s % 60:02d} s"


def alerte_rafraichissement(executer):
    """🟥 si une demande de rafraîchissement n'a été suivie d'aucune exécution réussie (coupée ou bloquée) ; 🟨 si la dernière
    exécution réussie a duré plus de DUREE_ALERTE_MIN minutes ; None sinon, ou si core.rafraichi_etat est illisible."""
    from zoneinfo import ZoneInfo
    try:
        cols, lignes = executer(SQL_RAFRAICHI)
    except (SystemExit, Exception):  # noqa: BLE001
        return None
    if not lignes:
        return None
    r = dict(zip(cols, lignes[0]))
    paris = ZoneInfo("Europe/Paris")
    raf, dem, maint = _instant(r.get("rafraichi_a")), _instant(r.get("demande_a")), _instant(r.get("maintenant"))
    if dem is not None and maint is not None and (raf is None or raf < dem) \
            and (maint - dem).total_seconds() > (COUPURE_MIN + 1) * 60 \
            and not any(a <= dem.astimezone(paris).time() < b for a, b in CRENEAUX_BLOQUES):
        vues = f"vues du {raf.astimezone(paris):%d/%m à %H:%M}" if raf is not None else "aucun rafraîchissement réussi connu"
        return (f"🟥 Rafraîchissement des vues : demandé à {dem.astimezone(paris):%H:%M}, aucune exécution réussie depuis "
                f"(coupé à {COUPURE_MIN} min ou bloqué) — {vues}, plan calculé sur des vues périmées")
    d = r.get("duree_ms")
    if d is not None and float(d) > DUREE_ALERTE_MIN * 60000:
        quand = f" (fin à {raf.astimezone(paris):%H:%M})" if raf is not None else ""
        return (f"🟨 Rafraîchissement des vues : dernière exécution {_mmss(d)}{quand}, au-dessus de {DUREE_ALERTE_MIN} min ; "
                f"coupure à {COUPURE_MIN} min")
    return None


def sortie_base_indisponible(jour, maintenant, raison, base=None, commit=None, titre="base indisponible") -> int:
    """Écrit la ligne 🟥 en tête de base-indisponible-AAAA-MM-JJ.md (les lignes plus anciennes du jour restent dessous) ;
    ne touche à aucun autre fichier. `commit(fichiers)` (optionnel) ne pousse que ce fichier. Code retour 2.
    Une `raison` qui commence par « vues périmées » s'écrit telle quelle."""
    f = fichier_indisponible(BASE if base is None else base, jour)
    tete = raison if raison.startswith("vues périmées") else f"{titre} : {raison}"
    ligne = (f"🟥 {tete} (passage de {maintenant:%H:%M}) — que-faire, briefs et outputs du jour "
             f"inchangés ; aucun agent lancé.")
    ancien = f.read_text(encoding="utf-8") if f.is_file() else ""
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(ligne + "\n" + ancien, encoding="utf-8")
    print(ligne)
    if commit:
        ok, msg = commit([str(f.relative_to(RACINE)) if f.is_relative_to(RACINE) else str(f)])
        print(f"git : {msg}")
    return 2


# ---- Exports d'abord (22/12, règle de l'utilisateur du 21/12) --------------------------------------------------------------
# « C'est la première chose à faire : à 10 h 40 je fais les exports et ensuite il fait ces actions. » Sans --apres-exports, un export
# qui ferme une porte du plan arrête le passage : la liste seule, dans exports-AAAA-MM-JJ.md. Pas de que-faire : un jour sans plan ne
# compte pas comme un jour réussi (avancement.porte_plan). Rien ne manque : le plan sort tout de suite.
MARQUE_EXPORTS = "EXPORTS D'ABORD"
EXPORT_BLOQUANT = re.compile(r"acad[ée]mie", re.I)  # rapport du scout attendu : aucune porte de fraîcheur, mais une décision en dépend


def exports_a_faire(ctx, jour, maintenant, S, plan=None) -> tuple:
    """(exports à faire avant le plan, exports facultatifs) : mêmes listes que le plan court (plan_court.liste_exports)."""
    import aujourdhui as auj
    import plan_court
    donnees, erreurs, _, fait = ctx
    portes, autres = plan_court.liste_exports((plan or auj.plan)(donnees, erreurs, jour, maintenant, fait, S), donnees, jour, maintenant, S=S)
    ls = plan_court.ligne_sponsor(donnees, maintenant)  # 22/12 : offres du sponsor à exporter avant le plan
    if "exporte" in ls:
        portes = portes + [ls.removeprefix("Sponsor : 🟥 ")]
    return portes + [e for e in autres if EXPORT_BLOQUANT.search(e)], [e for e in autres if not EXPORT_BLOQUANT.search(e)]


def liste_seule(chemin=PASSAGES) -> bool:
    """28/12 (utilisateur) : le passage actif de docs/attentes/passages.yaml donne seulement la liste des exports (`liste_seule`) ;
    le plan sort quand l'utilisateur répond « fait », à n'importe quelle heure."""
    import yaml
    conf = yaml.safe_load(Path(chemin).read_text(encoding="utf-8")) or {}
    return any(p.get("actif") and p.get("liste_seule") for p in conf.get("passages") or [])


def avec_marche(avant: list) -> list:
    """28/12 (utilisateur) : le Marché est toujours dans la liste du passage (il sera périmé à ton « fait » s'il date de cette nuit) ;
    déjà listé par la porte de fraîcheur : inchangé. Le seuil (6 h, fraicheur.porte) se vérifie au moment du « fait »."""
    if any(str(e).lower().startswith(("le marché", "marché")) for e in avant):
        return list(avant)
    import fraicheur
    h = fraicheur.porte("basketvibe", "transferts")["marche"]["max_h"]
    return [f"le Marché (toutes les pages) : à exporter juste avant ton « fait » (périmé après {h:g} h, vérifié à ton « fait »)"] + list(avant)


def avec_academie(avant: list, maintenant) -> list:
    """31/12 (utilisateur : « pk tu as pas demandé académie, on est jeudi ? ») : la liste du jeudi sort avant le rapport de 09:00 et
    l'oubliait ; après 09:00, c'est aujourdhui.academie qui le demande. Déjà demandée : inchangé."""
    if maintenant.weekday() != 3 or maintenant.hour >= 9 or any("Académie" in str(e) for e in avant):
        return list(avant)
    return list(avant) + ["la page Académie, après 09:00 : le rapport du scout du jeudi"]


def page_exports(jour, maintenant, avant, facultatifs) -> str:
    """Première étape : la liste d'exports de la forme commune, seule."""
    import exports_basketvibe
    import forme_commune as fc
    return fc.rendre_exports({"jeu": "BasketVibe", "maintenant": maintenant,
                              "exports": exports_basketvibe.liste([("🟥", e) for e in avant] + [("🟩", e) for e in facultatifs])})


def sortie_exports(jour, maintenant, avant, facultatifs, base=None, commit=None) -> int:
    """Écrit et affiche la liste seule ; aucun agent, aucune police, aucun que-faire. Code 0 (1 si le push échoue)."""
    import liens
    f = Path(BASE if base is None else base) / f"exports-{jour.isoformat()}.md"
    texte = liens.lier(page_exports(jour, maintenant, avant, facultatifs))
    f.write_text(texte, encoding="utf-8")
    print(f"{MARQUE_EXPORTS} (réponse finale : ce qui suit, sans cette ligne ni la ligne git)\n\n{texte}")  # lue par la tâche planifiée
    if not commit:
        return 0
    d = f.parent  # 26/12 : tout le dossier (instantané, étiquettes) — un fichier laissé non suivi déclenche le contrôle de session
    ok, msg = commit([str(d.relative_to(RACINE)) if d.is_relative_to(RACINE) else str(d)])
    print(f"git : {msg}")
    return 0 if ok else 1


# ---- Rejeu du plan---------------------------------------------------------------------------------------------------------

def rejouer():
    """(jour, maintenant, rendu du plan, lignes d'état, sources, alerte) : lectures et rendu de aujourdhui.py, instantané écrit."""
    import aujourdhui as auj
    import etat_jour as ej
    maintenant = auj.heure_paris_naive()
    jour = maintenant.date()
    donnees, erreurs, n = auj.lire_tout(auj.charger_sql().executer)
    fait, S = auj.lire_fait(jour), auj.lire_sources(donnees, jour)
    _, rendu = auj.rendre_jour(auj.plan(donnees, erreurs, jour, maintenant, fait, S), donnees, erreurs, jour, maintenant, S, fait=fait)
    alerte = f"plan non fiable : {len(erreurs)} requêtes sur {n} en échec" if auj.echec_massif(erreurs, n) else None
    if not alerte:
        auj.ecrire_instantane(BASE / f"aujourdhui-{jour.isoformat()}.md", f"<!-- généré le {maintenant:%Y-%m-%d %H:%M} -->\n{rendu}\n", erreurs, n)
    cfg = ej.charger_config()
    etats = ej.lignes(ej.construire(donnees, S, BASE, jour, maintenant, cfg), cfg, maintenant)
    return jour, maintenant, rendu, etats, S, alerte, cfg, (donnees, erreurs, n, fait)


def plan_court_du_passage(ctx, jour, maintenant, S, plan=None, construire=None, capture=None) -> str:
    """09/12 (utilisateur) : le que-faire de la routine porte le PLAN COURT (plan_court.construire, comme `aujourdhui.py basketvibe`),
    plus le plan long. Le détail reste l'instantané aujourdhui-<jour>.md, déjà écrit et poussé par la routine (aucun nouveau fichier)."""
    import aujourdhui as auj
    import plan_court
    donnees, erreurs, n, fait = ctx
    res = (plan or auj.plan)(donnees, erreurs, jour, maintenant, fait, S)
    if capture is not None:  # 28/12 : la réponse finale relit le même calcul (tableau Transferts, exports), jamais un second plan
        capture["res"] = res
    detail = (BASE / f"aujourdhui-{jour.isoformat()}.md")
    detail = detail.relative_to(RACINE).as_posix() if detail.is_relative_to(RACINE) else None
    return (construire or plan_court.construire)(res, donnees, jour, maintenant, detail, S=S)  # 10/12 : jeunes lus dans res["jeunes"]


def passage_police(ctx, jour, maintenant, S, rendu, refus=None, lancer=None, plan_cands=None):
    """(rendu annoté, résultats police) : candidats > SEUIL finissant dans 36 h → lancer_polices ; si une police a tourné, le
    plan est rendu de nouveau (la trace du jour lève « police d'abord ») et l'instantané réécrit ; puis annoter()."""
    import aujourdhui as auj
    import aujourdhui_sources as src
    donnees, erreurs, n, fait = ctx
    cands = candidats_achat(donnees, S, maintenant)  # 09/12 : décisions du moteur unique (etat_jour.decisions_achat)
    vus = {c["nom"].lower() for c in cands}  # 19/11 : + lignes de vente du plan au-dessus du seuil
    cands += [c for c in (plan_cands if plan_cands is not None else candidats_plan(donnees, S, maintenant)) if c["nom"].lower() not in vus]
    if not cands:
        return rendu, []
    if refus:
        return rendu, [dict(c, lance=False, raison=refus, heure=None) for c in cands]
    res = (lancer or lancer_polices)(cands, jour)
    while any(r["lance"] for r in res) and len(res) < POLICES_MAX:  # 30/12 (« Damiani à acheter mais pas contrôlé ? ta réponse doit être
        # définitive ») : un refus fait remonter le joueur suivant ; il est contrôlé dans le même passage
        vus = {str(r["nom"]).lower() for r in res}
        suite = [c for c in candidats_achat(donnees, auj.lire_sources(donnees, jour), maintenant) if c["nom"].lower() not in vus][:POLICES_MAX - len(res)]
        if not suite:
            break
        res = res + (lancer or lancer_polices)(suite, jour)
    if any(r["lance"] for r in res):
        S = auj.lire_sources(donnees, jour)
        _, rendu = auj.rendre_jour(auj.plan(donnees, erreurs, jour, maintenant, fait, S), donnees, erreurs, jour, maintenant, S, fait=fait)
        auj.ecrire_instantane(BASE / f"aujourdhui-{jour.isoformat()}.md",
                              f"<!-- généré le {maintenant:%Y-%m-%d %H:%M} -->\n{rendu}\n", erreurs, n)
    m = next((r for r in auj.lignes_de(donnees, "gold.bv_exports_state") if r.get("ecran") == "Marché (enchères)"), {})
    return annoter(rendu, res, src.lire_police(BASE, jour), _date(m.get("dernier_paris")), maintenant), res


MESURES_TACTIQUE = ("curseurs_joueur", "defense_adversaires", "previsions_retro")


def mesures_tactique(jour, executer=subprocess.run, dossier=RACINE / "docs" / "etudes") -> list:
    """22/12 (utilisateur : « continuer à entraîner le Match Engine »), 28/12 (« tu dois apprendre des choses, le data scientist doit manger les données ») :
    chaque jour, mesures des curseurs, de la défense et des prévisions refaites sans agent, dans docs/etudes/mesures-tactique-<jour>.md ; la fiche suivante
    les lit (calcul_reglages_basketvibe.effets_mesures). Rend aussi ce que le relevé établit de neuf par rapport au précédent."""
    import calcul_reglages_basketvibe as cr
    avant = [f for f in sorted(Path(dossier).glob("mesures-tactique-*.md")) if f.name < f"mesures-tactique-{jour.isoformat()}.md"]
    L, rates = [f"# Curseurs, défense et prévisions mesurés le {jour:%d/%m/%Y} (sans agent, aucun seuil changé)", ""], []
    for nom in MESURES_TACTIQUE:
        try:
            r = executer([sys.executable, "-I", f"pipelines/etudes/{nom}.py"], cwd=RACINE, capture_output=True, text=True, timeout=120)
            ok, texte = r.returncode == 0, (r.stdout if r.returncode == 0 else _derniere(r.stderr)).strip()
        except Exception as x:  # noqa: BLE001 — une mesure ratée n'arrête pas le passage
            ok, texte = False, type(x).__name__
        rates += [] if ok else [nom]
        L += [f"## {nom}", "```", texte, "```", ""]
    f = Path(dossier) / f"mesures-tactique-{jour.isoformat()}.md"
    f.write_text("\n".join(L), encoding="utf-8")
    neuf = cr.appris(avant[-1].read_text(encoding="utf-8"), "\n".join(L)) if avant else []
    return [f"mesures de la tactique : {f.name}" + (f" ; en échec : {', '.join(rates)}" if rates else "")] + [f"appris : {x}" for x in neuf]


def conseils_juges(executer=subprocess.run) -> list:
    """29/12 (utilisateur : « on devrait tous les juger ») : les conseils dont le match est passé reçoivent leur verdict à chaque passage, trois
    matchs au plus (juger_conseils_basketvibe --passage). Une ligne pour la réponse finale, [] si rien à juger ; un échec n'arrête pas le passage."""
    try:
        r = executer([sys.executable, "-I", "pipelines/juger_conseils_basketvibe.py", "--passage"], cwd=RACINE, capture_output=True, text=True,
                     encoding="utf-8", timeout=180)
    except Exception as x:  # noqa: BLE001 — un jugement raté n'arrête pas le passage
        return [f"jugement des conseils interrompu ({type(x).__name__})"]
    if r.returncode:
        return [f"jugement des conseils interrompu ({_derniere(r.stdout or r.stderr)[:120]})"]
    rates = sum(l.startswith("échec : ") for l in r.stdout.splitlines())
    return [f"conseils jugés : {l.removeprefix('BILAN ')}" for l in r.stdout.splitlines() if l.startswith("BILAN ")] \
        + ([f"{rates} match{'s' if rates > 1 else ''} de conseils non lu{'s' if rates > 1 else ''} en base"] if rates else [])


def etude_match_engine(cfg, jour, rendu, lancer=True, passer=None) -> list:
    """02/12 (règle de l'utilisateur) : le lundi, étude du Match Engine par l'agent data-scientist si un déclencheur est atteint
    (pipelines/me_veille.py, seuils `etude_match_engine` du yaml) ; sinon « rien de neuf ». Sans agents : jamais lancée.
    18/12 (étape 2) : amical_auto faux, en pause (ses compteurs E1 à E5 viennent des amicaux)."""
    if not amical_auto.actif():
        return ["étude du Match Engine : en pause (tests d'amical en pause)"]
    import me_veille
    passer = passer or me_veille.passer
    c = me_veille.config(cfg)
    lanceur = (lambda e: lancer_agent(e, jour, base=me_veille.ETUDES, timeout_min=int(c["timeout_min"]))) if lancer \
        else (lambda e: (False, "passage sans agents"))
    try:
        return passer(cfg, jour, rendu, lanceur)
    except Exception as x:  # noqa: BLE001 — une étude ratée n'arrête pas le passage
        return [f"étude du Match Engine : comptes illisibles ({type(x).__name__}: {str(x)[:120]})"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sans-agents", action="store_true", help="calcule les agents prévus sans les lancer")
    ap.add_argument("--sans-git", action="store_true", help="n'écrit ni commit ni push")
    ap.add_argument("--relance", action="store_true", help="second passage : seulement les agents dont le prérequis est arrivé depuis le dernier passage")
    ap.add_argument("--apres-exports", action="store_true", help="seconde étape : l'utilisateur a fait ses exports, le plan sort même s'il en manque")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    import aujourdhui_sources as src
    import etat_jour as ej
    import aujourdhui as auj0
    commit = None if a.sans_git else (lambda fs: commit_push(fs, auj0.heure_paris_naive().date()))
    h0 = auj0.heure_paris_naive()
    executer = auj0.charger_sql().executer
    CHRONO.clear()
    chrono("départ")
    panne = sonde_base(executer)  # avant toute écriture (étiquettes, instantané, que-faire)
    if not panne and a.apres_exports and vues_en_attente(executer):
        attendre_rafraichissement(executer)  # 23/12 : pages des exports pas encore prises en compte
    panne = panne or vues_en_attente(executer)
    if panne:
        return sortie_base_indisponible(h0.date(), h0, panne, commit=commit)
    depuis = horodatage_passage(BASE, h0.date()) if a.relance else None  # avant que rejouer() réécrive l'instantané
    print(etiqueter_experiences())  # avant le plan : le niveau du prochain amical suit l'étiquette écrite
    jour, maintenant, rendu, etats, S, alerte, cfg, ctx = rejouer()
    chrono("lecture de la base")
    if alerte:  # échec massif des lectures du plan : rien n'est écrasé
        # 26/12 : les étiquettes sont peut-être écrites → tout outputs/, rien de non suivi
        return sortie_base_indisponible(jour, maintenant, alerte, commit=commit and (lambda fs: commit(["outputs"])))
    if not (a.apres_exports or a.relance):  # 22/12 : exports d'abord
        avant, facultatifs = exports_a_faire(ctx, jour, maintenant, S)
        if liste_seule():  # 28/12 : le passage de 00:01 ne donne que la liste, le Marché y est toujours ; le plan sort à « fait »
            avant = avec_academie(avec_marche(avant), maintenant)
        if avant:
            return sortie_exports(jour, maintenant, avant, facultatifs, commit=commit)
    import fraicheur  # 30/11 : porte de fraîcheur — aucun agent ni police sur des exports périmés
    manquants = fraicheur.verifier(ctx[0], maintenant)
    prevus = ej.agents_a_lancer(etats, cfg, BASE, jour, manquants=manquants)
    if a.relance:
        prevus = filtrer_relance(prevus, etats, depuis)
    if "transferts" in fraicheur.portes_fermees(manquants):
        alerte_police = fraicheur.raison(manquants, "transferts")
    else:
        alerte_police = None
    if alerte or a.sans_agents:
        raison = alerte or "passage sans agents (--sans-agents)"
        res = [dict(e, statut="refus", raison=raison) if e["statut"] == "a_lancer" else e for e in prevus]
        alertes_fiches = []
    else:
        alertes_rap = rapports_match(ctx[0], jour)  # 03/12 (étape 1d-i) : rapport du code avant l'analyste
        res = lancer_tous(prevus, jour, timeout_min=cfg.get("agent_timeout_min", 15), vendus=joueurs_en_vente(rendu))
        alertes_am = alertes_amical(res)  # 02/12 (étape 1b) : porte (Étape 0) ou échec du générateur d'amical
        res, alertes_fiches = valider_fiches(res)  # 02/12 : juste après l'agent tactique et le générateur d'amical
        alertes_fiches = alertes_rap + alertes_am + alertes_fiches
        if any(e.get("lance") for e in res):  # les fiches viennent d'être écrites : relire les états
            etats = ej.lignes(ej.construire(ctx[0], S, BASE, jour, maintenant, cfg), cfg, maintenant)
            # 22/12 (utilisateur) : le plan est refait avec les fiches écrites ; sinon il demandait encore de les (re)générer
            S = auj0.lire_sources(ctx[0], jour)
            _, rendu = auj0.rendre_jour(auj0.plan(ctx[0], ctx[1], jour, maintenant, ctx[3], S), ctx[0], ctx[1], jour, maintenant, S, fait=ctx[3])
            auj0.ecrire_instantane(BASE / f"aujourdhui-{jour.isoformat()}.md", f"<!-- généré le {maintenant:%Y-%m-%d %H:%M} -->\n{rendu}\n", ctx[1], ctx[2])
    # 30/12 (« 20 minutes c'est très long ») : jugements et mesures tournent pendant l'étude et la police ; aucun des quatre n'attend l'autre
    chrono("fiches et rapports")
    fond = ThreadPoolExecutor(max_workers=2)
    f_juges, f_mesures = fond.submit(conseils_juges) if not alerte else None, fond.submit(mesures_tactique, jour)
    print("\n".join(etude_match_engine(cfg, jour, rendu, lancer=not (alerte or a.sans_agents))))
    rendu, polices = passage_police(ctx, jour, maintenant, S, rendu,
                                    refus=alerte or ("passage sans agents (--sans-agents)" if a.sans_agents else None) or alerte_police)
    if any(p.get("lance") for p in polices):  # 28/12 : un « ne pas acheter » écrit par la police ce passage-ci vaut dans le plan court du même passage
        S = auj0.lire_sources(ctx[0], jour)
    chrono("police")
    juges, mesures = f_juges.result() if f_juges else [], f_mesures.result()
    fond.shutdown()
    print("\n".join(juges + mesures))
    chrono("fin des mesures")
    texte_agents, sorties_agents = texte_garde(res)  # 15/12 : sorties des agents lancés par ce passage, jamais le détail
    gardes = alertes_fiches + garde_fous(texte_agents, src.lire_police(BASE, jour), sorties_agents)
    gardes += [x for x in [alerte_rafraichissement(executer)] if x]  # 03/12 : durée ou coupure du rafraîchissement des vues
    f = BASE / f"que-faire-{jour.isoformat()}.md"
    gardes += [f"🟥 Composition : la fiche {x} fait jouer {n}, dont la vente est proposée au plan — retire-le de la fiche"
               for x, n in fiches_avec_vendus(BASE, [e["fiche"] for e in etats if e.get("fiche")], joueurs_en_vente(rendu))]
    import liens  # 25/11 : tout fichier cité est un lien complet sur main
    capture = {}
    court = plan_court_du_passage(ctx, jour, maintenant, S, capture=capture)  # 09/12 : plan court (08/12 : plan long, 6 exports en rouge, aucune décision)
    import reponse_finale
    reponse_finale.marquer_declarees(etats, src.lire_cles(BASE, jour))  # 30/12 : déclaré fait = jamais redemandé
    saisie = a_saisir(etats, maintenant, refaites=refaites_du_passage(res))  # 16/12 (point 1) : fiches périmées jamais recopiées
    import forme_commune
    import nouveautes_basketvibe
    try:  # 29/12 : les 9 nouveautés du jeu, mesurées sur nos données ; jamais un plan en moins
        etude, question = nouveautes_basketvibe.phrases(executer, auj0.heure_paris_naive(), BASE) if executer is not None else ((), None)
    except (Exception, SystemExit) as e:  # noqa: BLE001
        etude, question = [f"Nouveautés du jeu : non mesurées aujourd'hui ({type(e).__name__})."], None
    if executer is not None:  # 29/12 : le calendrier des 8 jours suit chaque passage, produit par le code
        if (faute := ecrire_calendrier(executer, auj0.heure_paris_naive(), BASE / "calendrier.md")):
            print(faute)
    finale = lambda g, lien=None: reponse_finale_du_passage(  # noqa: E731
        ctx, jour, maintenant, S, court, etats, res, polices, g, capture.get("res"), BASE,
        appris=juges + [x.removeprefix("appris : ") for x in mesures if x.startswith("appris : ")], etude=etude, question=question, lien_fiche=lien)
    import fiche_suivi_basketvibe  # 30/12 : transferts, académie, personnel, finances et Match Engine sur la même page
    suivi = fiche_suivi_basketvibe.sections(capture.get("res"), ctx[0], rendu, jour, maintenant, BASE)
    lien, a_publier = fiche_du_jour(etats, maintenant, finale(""), executer, suivi=suivi)  # 30/12 : une seule fiche, tous les matchs
    chrono("plan et fiche")
    forme_commune.ecrire(f, finale("poussé avec ce fichier", lien).replace(MARQUE_FINALE, "", 1).lstrip(),
                         liens.lier(que_faire(jour, court, res, gardes, alerte, polices, saisie)) + f"\n{durees()}\n")
    code = 2 if alerte else 0
    git_txt = "non demandé (--sans-git)"
    if not a.sans_git:
        ok, git_txt = commit_push(["outputs", "docs/etudes", "docs/fiches/basketvibe/resume.md"], jour)  # 02/12 : étude ME
        code = code or (0 if ok else 1)
    if a_publier:
        print("AVANT LA RÉPONSE FINALE (à exécuter, ne pas afficher) :\n" + a_publier)
    print(f"{statut_agents(res)}\ngit : {git_txt}\n{durees()}\n")  # pour la session, avant la réponse finale (30/12 : plus rien de technique dedans)
    print(finale(git_txt, lien))
    return code


CHRONO = []  # [(étape, seconde)] du passage en cours : la durée de chaque étape est écrite dans le fichier du jour


def chrono(etape: str) -> None:
    CHRONO.append((etape, time.monotonic()))


def durees() -> str:
    """« Durée : 4 min 10 s (lecture 1 min 5 s, …) » ; vide si rien n'a été mesuré."""
    dit = lambda s: f"{int(s) // 60} min {int(s) % 60} s" if s >= 60 else f"{int(s)} s"  # noqa: E731
    if len(CHRONO) < 2:
        return ""
    return f"Durée : {dit(CHRONO[-1][1] - CHRONO[0][1])} (" + ", ".join(f"{b[0]} {dit(b[1] - a[1])}" for a, b in zip(CHRONO, CHRONO[1:])) + ")"


def fiche_du_jour(etats, maintenant, reponse, executer, base=None, suivi=()) -> tuple:
    """(lien de la page, consigne de publication) de la fiche unique du jour ; jamais d'exception : sans elle, la réponse cite la fiche de chaque match."""
    import fiche_du_jour_basketvibe as fj
    base = Path(base or BASE)
    try:
        cal = base / "calendrier.md"
        texte = fj.construire(etats, maintenant, reponse, cal.read_text(encoding="utf-8") if cal.is_file() else "", base,
                              (lambda t: fj.reference(t, maintenant.date(), executer)) if executer is not None else None, suivi)
        _, lien, consigne = fj.ecrire(texte, maintenant, base)
        return lien, consigne
    except (Exception, SystemExit) as e:  # noqa: BLE001 — le passage ne tombe jamais sur la fiche
        print(f"🟥 Fiche du jour non écrite ({type(e).__name__} : {str(e)[:160]})")
        return None, None


MARQUE_FINALE = "RÉPONSE FINALE (à recopier telle quelle, rien d'autre)"


def ecrire_calendrier(executer, maintenant, chemin, essais=2) -> str | None:
    """31/12 (« calendrier non écrit » : TimeoutError en base) : deux essais ; None si écrit, sinon la ligne 🟥. Jamais d'arrêt du passage."""
    import calendrier_basketvibe
    for i in range(essais):
        try:
            calendrier_basketvibe.ecrire(executer, maintenant, chemin)
            return None
        except (Exception, SystemExit) as e:  # noqa: BLE001 — le passage ne tombe jamais sur le calendrier
            faute = f"🟥 Calendrier non écrit ({type(e).__name__} : {str(e)[:120]})"
    return faute


def reponse_finale_du_passage(ctx, jour, maintenant, S, court, etats, res, polices, git_txt, res_plan, base=BASE, appris=(), etude=(), question=None, lien_fiche=None) -> str:
    """28/12 (utilisateur) : la réponse finale = UN tableau d'actions (reponse_finale.py) et les liens des fiches, jamais les compositions ni
    les consignes. Le tableau Transferts à 10 colonnes est dans le que-faire (lien « Détail »). Erreur de construction : ligne 🟥, jamais
    de silence. Remplace les anciennes lignes (agents, lignes Composition, polices non lancées, git) imprimées une à une."""
    import fiche_html_basketvibe
    import horizon_saisie
    import liens
    import plan_court
    import reponse_finale as rfin
    try:
        tab, rangs = plan_court.tableau_transferts(res_plan, jour, maintenant)
        avant, apres = exports_a_faire(ctx, jour, maintenant, {}, plan=lambda *a: res_plan) if res_plan is not None else ([], [])
        texte = rfin.construire(jour, maintenant, court, etats, rangs, statut_agents(res), non_lances(res) + polices_non_lancees(polices), git_txt,
                                horizon_saisie.a_saisir_aujourdhui, refaites=refaites_du_passage(res),
                                lien_plan=liens.md(f"outputs/basketvibe/que-faire-{jour.isoformat()}.md"), exports_avant=avant, exports_apres=apres, appris=appris, etude=etude, question=question,
                                lien_page=(lambda f: lien_fiche) if lien_fiche else fiche_html_basketvibe.lien_page, page_du_jour=lien_fiche)
        faute = rfin.fautes(texte)
    except Exception as x:  # noqa: BLE001 — jamais de silence : la ligne rouge, puis les lignes brutes
        return (f"{MARQUE_FINALE}\n\n🟥 Réponse finale non construite ({type(x).__name__} : {str(x)[:120]}) : ouvre le que-faire "
                f"{liens.md(f'outputs/basketvibe/que-faire-{jour.isoformat()}.md')}\n{statut_agents(res)}\ngit : {git_txt}")
    return f"{MARQUE_FINALE}\n\n{liens.lier(texte)}" + (f"\n🟥 Forme : {' ; '.join(faute)}" if faute else "")


if __name__ == "__main__":
    sys.exit(main())

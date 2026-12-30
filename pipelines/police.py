"""Hook Stop / SubagentStop : refuse une réponse incomplète ou une décision rendue sans preuve.

Contrôles (plan docs/plan-conception-iso-basketvibe.md, étape 0a) :
  aveux  « pas tout lu », « non relevé »… ou « il me manque » sans « cherché dans : … »
         (règle docs/decisions/variables.md) — session et agents.
  H1     achat, vente ou enchère au-dessus du seuil de gros montant rendu sans dossier du jour :
         outputs/<jeu>/dossier/<date>-<type>.md ou `pipelines/dossier.py <jeu> <type>` lancé dans la session
         — session seulement. Refonte v3, S1 (2026-11-05) : composition, tactique, entraînement, académie
         et finances ne demandent plus ni dossier ni police.
  H2     même périmètre que H1, sans trace police : outputs/<jeu>/police-<date>.md qui cite le type.
         Seuil : SEUIL_GROS_MONTANT[jeu] (montant du jeu ; BasketVibe 250 000) ; absent = 0, tout transfert est contrôlé, en
         attendant `core.club_strategy.seuil_gros_montant_pct` (S2). Montant illisible = contrôlé.
  H3     décision importante sans ligne au journal : `pipelines/decision.py new <jeu> <domaine>` lancé dans
         la session (ou son témoin du jour), domaine compatible avec le type (étape 3.2 de la refonte).
  H6     leçon L-nnn citée absente de outputs/<jeu>/learnings.md (export de learn.lesson) ou retirée.
  H4     discussion de conception (hooks, scripts, refonte) : les aveux ne bloquent plus, sauf si
         la réponse rend aussi une décision de jeu (H1/H2 restent actifs).
  H5     plus de 5 demandes dans la session sans le tableau des décisions : demandé une fois (29/12 : skill retro-session ; avant, une simple
         proposition de rétro), avec la mesure mesure_session.py. Après un push de code : controle.py n, à chaque fois.
Une décision importante = une ligne 🟥 URGENT / 🟧 IMPORTANT d'un tableau de plan dans les catégories
Composition, Tactique, Transferts, Entraînement, Académie/Draft, Finances, ou un tableau de saisie
(tactique, entraînement, adversaires, composition Team Soccer). Le texte entre « », "", `` ou ``` est ignoré.
Une seule relance par réponse (stop_hook_active).
"""

import json
import re
import sys
import tempfile
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heure_paris  # noqa: E402  (28/12 : date de Paris, jamais celle du shell)
import forme  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent

INTERDITS = [
    "pas tout lu", "pas encore lu", "non lu", "je n'ai pas lu", "pas pu lire", "lu a moitie",
    "lu partiellement", "partiellement lu", "lecture partielle", "non releve", "pas releve",
    "pas eu le temps", "survol", "lu un echantillon", "sur un echantillon", "a lire plus tard",
    "reste a lire", "non exploite", "pas exploite", "les premiers messages", "pas tout parcouru",
]
MANQUE = re.compile(r"il me manqu|donnees? manquantes?|manque de donnees|faute de donnees")
PREUVE = "cherche dans"
CODE = re.compile(r"```.*?```", re.S)
CITATION = re.compile(r"«[^»]*»|\"[^\"]*\"|“[^”]*”|`[^`]*`")
CONCEPTION = re.compile(r"\bconc(ep|oi|ev)|\bhooks?\b|\brefonte\b|plan de conception|\betape 0")

JEUX = forme.JEUX
CAT_TYPE = {"composition": "composition", "tactique": "composition", "entrainement": "entrainement",
            "academie/draft": "academie", "finances": "finances"}
VENTE = re.compile(r"\bvend|\bvente\b|\bliber")
# jeu → montant ; rempli depuis la charte en S2. BasketVibe (2026-11-07) : 250 000, capacité d'investissement du jour
# (279 666, gold.finance_health) arrondie vers le bas ; sous ce montant, journal (H3) seulement, ni dossier ni police.
SEUIL_GROS_MONTANT: dict[str, float] = {"basketvibe": 250_000}
MONTANT = re.compile(r"(\d{1,3}(?:[  .]\d{3})+|\d+(?:[.,]\d+)?)\s*(k|m|millions?)?\b", re.I)
SEUIL_H5 = 5
DOM_TYPE = {"achat": ("achat",), "vente": ("vente",), "composition": ("composition", "tactique"),
            "entrainement": ("entrainement",), "academie": ("academie",),
            "finances": ("finances", "infrastructure", "personnel")}
LECON = re.compile(r"\bL-\d{3}[a-z]?\b")
# texte normalisé (sans accent) : la session dit avoir pris la décision ; « decision attendue » n'en fait pas partie
DECISION_PRISE = re.compile(r"\bdecisions? prises?\b|\bj'ai (?:decide|tranche)\b|\bnous avons (?:decide|tranche)\b|\bje decide\b")


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower().replace("’", "'"))
    return "".join(c for c in s if not unicodedata.combining(c))


def nettoie(text: str) -> str:
    return norm(CITATION.sub(" ", CODE.sub(" ", text)))



entrees, commandes, jeu_de = forme.entrees, forme.commandes, forme.jeu_de


def last_text(ents: list[dict]) -> str:
    for e in reversed(ents):
        if e.get("type") != "assistant":
            continue
        parts = e.get("message", {}).get("content", [])
        text = "\n".join(p.get("text", "") for p in parts if isinstance(p, dict) and p.get("type") == "text")
        if text.strip():
            return text
    return ""


def demandes(ents: list[dict]) -> list[str]:
    """Messages tapés par l'utilisateur (ni résultats d'outils, ni commandes, ni rappels système)."""
    res = []
    for e in ents:
        if e.get("type") != "user" or e.get("isMeta"):
            continue
        c = e.get("message", {}).get("content")
        if isinstance(c, list):
            if any(isinstance(p, dict) and p.get("type") == "tool_result" for p in c):
                continue
            c = "\n".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text")
        if isinstance(c, str) and c.strip() and not c.lstrip().startswith("<"):
            res.append(c)
    return res



def decisions(text: str) -> set[str]:
    """Types de décision importante rendus dans la réponse."""
    types = set()
    for cols, lignes in forme.tableaux(text):
        if not cols or not lignes:
            continue
        j = " ".join(cols)
        if cols[0] == "priorite" and len(cols) > 2 and cols[1] == "categorie":
            for c in lignes:
                if len(c) < 3 or not c[0].replace("*", "").startswith(("🟥", "🟧")) or "decision attendue" in norm(c[2]):
                    continue
                cat = forme.norm(c[1])
                if cat == "transferts":
                    types.add("vente" if VENTE.search(norm(c[2])) else "achat")
                elif cat in CAT_TYPE:
                    types.add(CAT_TYPE[cat])
        elif cols[0] == "joueur" and (forme.idx(cols, "principale") >= 0 or forme.idx(cols, "a mettre") >= 0):
            types.add("entrainement")
        elif (cols[0] == "joueur" and forme.idx(cols, "q1") >= 0) or "adversaire" in cols[0] \
                or forme.idx(cols, "ultra") >= 0 or ("empl" in j and forme.idx(cols, "finition") >= 0):
            types.add("composition")
    return types


def montant(cellule: str) -> float | None:
    """Plus grand montant lu dans une cellule Action (« 300 000 », « 300k », « 1,2 M ») ; None si aucun."""
    vals = []
    for m in MONTANT.finditer(cellule.replace(" ", " ")):
        brut, unite = m.group(1), (m.group(2) or "").lower()
        if re.search(r"[  .]\d{3}$", brut) and not unite:
            v = float(re.sub(r"[  .]", "", brut))
        else:
            v = float(brut.replace(",", "."))
        vals.append(v * (1_000 if unite == "k" else 1_000_000 if unite.startswith("m") else 1))
    return max(vals) if vals else None


def gros_transferts(text: str, jeu: str | None) -> set[str]:
    """achat / vente rendus en 🟥/🟧 dont le montant dépasse le seuil du jeu (illisible = au-dessus)."""
    seuil = SEUIL_GROS_MONTANT.get(jeu or "", 0)
    types = set()
    for cols, lignes in forme.tableaux(text):
        if cols[:2] != ["priorite", "categorie"] or len(cols) < 3:
            continue
        for c in lignes:
            if len(c) < 3 or forme.norm(c[1]) != "transferts" or not c[0].replace("*", "").startswith(("🟥", "🟧")):
                continue
            m = montant(c[2])
            if m is None or m > seuil:
                types.add("vente" if VENTE.search(norm(c[2])) else "achat")
    return types


def jours() -> list[str]:
    return sorted({heure_paris.aujourdhui().isoformat(), datetime.now(timezone.utc).date().isoformat()})


def dossier_fait(jeu: str, type_: str, cmds: str) -> bool:
    if re.search(rf"dossier\.py\s+{jeu}\s+{type_}\b", cmds):
        return True
    return any((RACINE / f"outputs/{jeu}/dossier/{d}-{type_}.md").exists() for d in jours())


def police_faite(jeu: str, type_: str) -> bool:
    for d in jours():
        p = RACINE / f"outputs/{jeu}/police-{d}.md"
        if p.exists() and type_ in norm(p.read_text(encoding="utf-8", errors="replace")):
            return True
    return False


def travail_du_jeu(jeu: str, cmds: str) -> bool:
    """17/11 (H3) : la session a pris une décision pour ce jeu = une commande de plan, de dossier, de décision ou de lecture de la base
    lancée avec le jeu en argument (jamais un test, jamais un simple nom dans la réponse), ou un fichier `outputs/<jeu>/` touché."""
    return bool(re.search(rf"\b(?:aujourdhui|dossier|decision|sql|garde)\w*\.py\b(?!\w)[^\n]*?\b{re.escape(jeu)}\b|outputs[/\\]{re.escape(jeu)}[/\\]", cmds))


def decision_faite(jeu: str, type_: str, cmds: str) -> bool:
    doms = DOM_TYPE.get(type_, (type_,))
    if re.search(rf"decision\.py\s+new\s+{jeu}\s+({'|'.join(doms)})\b", cmds):
        return True
    import decision
    return any(decision.marque(jeu, d, date.fromisoformat(j)).exists() for d in doms for j in jours())


def lecons_du(jeu: str) -> dict[str, str] | None:
    """L-nnn → statut, lus dans outputs/<jeu>/learnings.md ; None si le fichier manque."""
    if not (RACINE / f"outputs/{jeu}/learnings.md").exists():
        return None
    import migrer_learnings
    res = {}
    for l in migrer_learnings.lire_jeu(jeu)[0]:
        ref = l["origine"]["ref"]
        res[ref] = "retired" if l["status"] == "retired" or res.get(ref) == "retired" else l["status"]
    return res


COLONNES_DECISIONS = "| Décision | Gardée | Contrôle | Preuve dans le vrai plan |"
CELLULE_VIDE = re.compile(r"[\s\-–—?.*`]*|aucune?|a faire|a ecrire|non")


def tableau_decisions(text: str) -> str:
    """29/12 (utilisateur : « mets ce texte directement dans le repo pour tous les jeux ») : le tableau de fin du skill retro-session.
    "" s'il est complet, sinon ce qui manque : une décision dite gardée a son contrôle et sa preuve ; une décision non gardée dit pourquoi."""
    for cols, lignes in forme.tableaux(text):
        rangs = [forme.idx(cols, c) for c in ("decision", "gardee", "controle", "preuve")]
        if min(rangs) < 0 or not lignes:
            continue
        for l in lignes:
            quoi, gardee, controle, preuve = (l[i] if i < len(l) else "" for i in rangs)
            vide = [bool(CELLULE_VIDE.fullmatch(norm(x).strip())) for x in (controle, preuve)]
            if norm(gardee).strip("* `✅").startswith("oui"):
                if any(vide):
                    return f"« {quoi[:60]} » est dite gardée sans " + " ni ".join(m for m, v in zip(("contrôle", "preuve"), vide) if v)
            elif all(vide) and len(norm(gardee).strip("* `❌")) < 8:
                return f"« {quoi[:60]} » n'est pas gardée, sans dire pourquoi"
        return ""
    return "tableau absent"


def h5_du(session: str, nb: int, text: str) -> bool:
    """Tableau des décisions demandé en cours de session, une seule fois par session."""
    if nb <= SEUIL_H5 or not session or not tableau_decisions(text):
        return False
    marque = Path(tempfile.gettempdir()) / f"claude-police-h5-{re.sub(r'[^A-Za-z0-9_-]', '', session)}"
    if marque.exists():
        return False
    try:
        marque.write_text(heure_paris.aujourdhui().isoformat(), encoding="utf-8")
    except OSError:
        return False
    return True


def fautes_de(text: str, ents: list[dict], principal: bool, session: str = "") -> list[str]:
    n = nettoie(text)
    dem = demandes(ents)
    cmds = commandes(ents)
    types = decisions(text) if principal else set()
    conception = any(CONCEPTION.search(norm(d)) for d in dem)
    f = []
    if not (conception and not types):
        f += [p for p in INTERDITS if p in n]
        if MANQUE.search(n) and PREUVE not in n:
            f.append("« il me manque » sans « cherché dans : <sources> »")
    citees = sorted(set(LECON.findall(text))) if principal else []
    jeu = jeu_de(text, cmds) if types or citees else None
    gros = gros_transferts(text, jeu) if jeu else set()
    prise = bool(DECISION_PRISE.search(n))  # 17/11 (H3) : ni « décision attendue » ni ligne du plan, seulement une décision dite prise
    for t in sorted(types):
        if not jeu:
            break
        if t in gros and not dossier_fait(jeu, t, cmds):
            f.append(f"H1 : décision {t} ({jeu}) sans dossier — lance `python pipelines/dossier.py {jeu} {t}`")
        if t in gros and not police_faite(jeu, t):
            f.append(f"H2 : décision {t} ({jeu}) sans trace police — agent `police`, qui écrit "
                     f"outputs/{jeu}/police-{heure_paris.aujourdhui().isoformat()}.md")
        if prise and travail_du_jeu(jeu, cmds) and not decision_faite(jeu, t, cmds):
            f.append(f"H3 : décision {t} ({jeu}) absente du journal — `python -I pipelines/decision.py new {jeu} "
                     f"{DOM_TYPE.get(t, (t,))[0]} --label … --prediction '<json>' --evaluer-le AAAA-MM-JJ`")
    nommes = [j for j, noms in JEUX.items() if any(x in norm(text) for x in noms)]
    # H6 seulement si la réponse nomme au plus un jeu : sinon on ne sait pas à quel jeu la L-nnn appartient
    connues = lecons_du(jeu) if jeu and citees and len(nommes) <= 1 else None
    if connues is not None:
        inconnues = [c for c in citees if c not in connues]
        retirees = [c for c in citees if connues.get(c) == "retired"]
        if inconnues:
            f.append(f"H6 : leçon(s) {', '.join(inconnues)} inconnue(s) pour {jeu} — vérifie avec "
                     f"`python -I pipelines/garde.py {jeu} <domaine>`")
        if retirees:
            f.append(f"H6 : leçon(s) {', '.join(retirees)} retirée(s) — ne pas la reconseiller (A-7)")
    if principal and h5_du(session, len(dem), text):
        f.append(f"H5 : {len(dem)} demandes dans la session — skill `retro-session` : reprends toutes ses décisions et corrections, puis termine "
                 f"par le tableau {COLONNES_DECISIONS} et la mesure `python pipelines/mesure_session.py` avant `/clear`")
    return f


def main() -> int:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    data = json.load(sys.stdin)
    if data.get("stop_hook_active"):
        return 0
    principal = data.get("hook_event_name", "Stop") == "Stop"
    ents = entrees(data.get("transcript_path", ""))
    agent = entrees(data.get("agent_transcript_path", "")) if not principal else ents
    text = data.get("last_assistant_message") or last_text(agent)
    fautes = fautes_de(text, ents, principal, data.get("session_id", ""))
    if not fautes:
        return 0
    if all(x.startswith("H5") for x in fautes):
        raison = "Police : " + fautes[0] + "."
    else:
        raison = ("Police : réponse incomplète (" + " ; ".join(fautes) + "). Corrige seulement ce qui est cité : "
                  "dossier et agent `police` pour un achat, une vente ou une enchère au-dessus du seuil (H1/H2) ; "
                  "ligne de journal pour H3 ; aucune police pour les autres décisions. Un manque réel s'écrit : "
                  "« il me manque X — cherché dans : … — on le réunit comme ça : … ».")
    if principal:
        raison += forme.DEJA_AFFICHEE  # 30/12 : jamais toute la réponse une deuxième fois
    print(json.dumps({"decision": "block", "reason": raison}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

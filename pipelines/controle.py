"""Hook Stop : contrôleur de sortie des règles globales de CLAUDE.md jusqu'ici non contrôlées par code.

Conçu le 2026-11-02 (rétro du soir, tâche S7 : « le rappel de début de session informe, il ne bloque pas »).
Contrôles sur la réponse finale de la session principale :
  a  modèle     fichiers de conception modifiés dans la session (sql/, .claude/agents/, docs/fiches/,
                pipelines/, .claude/settings.json) sans rappel du modèle : « /model opus » si la session
                n'est pas sur Opus, « /model sonnet » (retour après le commit) si elle l'est.
  b  deja-fait  retiré (refonte v3, S1) : le skill `deja-fait` est chargé AVANT le premier rendu d'un plan
                (étape 0 des skills <jeu>-aujourdhui), il ne bloque plus après coup.
  c  preuve     tableau chiffré sans source dans le tour : requête SQL, fichier lu ou agent `synthese`.
  d  tranche    phrase fermée : « veux-tu que », « oui ou non », « à toi de voir », « peut-être »…
  e  concision  réponse de conception de plus de 15 lignes hors tableaux et code, ou identifiant interne
                (R-1, G3, « règle 75 ») dans une réponse de conception.
  f  horizon    seulement la colonne Action des tableaux : une cellule qui reporte (« demain matin »,
                « plus tard »…). Les blocs « Si » et « Plan de saison » (forme.sans_blocs) ne sont pas lus.
  g  preuve     « je ne peux pas » sans « je ne sais pas encore » ni preuve.
  h  agent      agent lancé sans type propre (general-purpose), sauf si la réponse dit « introuvable ».
  i  Write      fichier écrit par heredoc dans le terminal (Bash ou PowerShell).
  k  registre   l'utilisateur dit « j'ai saisi / exporté / fait X » (hors conception) sans écriture de
                `outputs/<jeu>/fait-<jour>.md` dans le tour (N10, rétro du 2026-11-06).
  l  catégories « que faire » rendu en plan sans l'une des catégories S1 (Composition, Tactique, Entraînement,
                Transferts, Finances, Analyse) : ni ligne du plan, ni nommée dans le commentaire après une
                requête sur la base ; BasketVibe : Composition toujours en ligne (amical du jour, S1)
                sauf amical_auto faux (18/12, défaut) : Composition n'est alors plus obligatoire en ligne.
  m  plan entier « que faire » ou « fait » sur BasketVibe (29/12) : plan relancé dans le tour, chaque match d'aujourd'hui et de
                demain du plan écrit par le code (plan-court-<jour>.md) est nommé, et une ligne Export s'il y a des exports.
  q  forme      la commande « que faire » d'un jeu a tourné et la réponse n'en a pas la forme commune (forme_commune.py, 29/12).
  n  décisions  code, règle ou consigne changé et poussé dans le tour, tous les jeux (29/12, « mets ce texte directement dans le repo pour
                tous les jeux ») : la réponse finit par le tableau des décisions du skill retro-session, avec contrôle et preuve.
  o  redemande  la réponse finit en demandant si une action est faite (29/12).
  p  « code »   il a dit « code » ou « corrige » et le tour n'a changé aucun code (29/12, « je lui dis tjrs code mais il fait rien ») : une
                proposition, une question ou un document à approuver ne suffit pas ; sinon « Déjà codé : … » ou « Bloqué : <cause> ».
Le texte entre « », "", `` ou ``` est ignoré. Une seule relance (stop_hook_active), qui ne demande jamais
de relancer dossier ni police, ni de redonner la réponse (forme.DEJA_AFFICHEE, 30/12). La sortie d'une commande de jeu recopiée telle quelle
n'est pas reprise sur sa forme (c, d, e, f, g, j, l, o) : c'est le script et ses tests qui la garantissent. Tests : test_controle.py.
"""

import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import amical_auto  # noqa: E402  (18/12 : interrupteur de l'amical, lu sans PyYAML garanti)
import forme  # noqa: E402
import forme_commune  # noqa: E402
import heure_paris  # noqa: E402
import police  # noqa: E402

CHEMINS_CONCEPTION = re.compile(r"(^|[/\\])(sql|pipelines|\.claude[/\\]agents|docs[/\\]fiches)[/\\]|\.claude[/\\]settings\.json$")
CHEMINS_DECISION = re.compile(r"(^|/)(sql|pipelines|userscripts|\.claude|docs/(?:attentes|regles|fiches))/|(^|/)(CLAUDE\.md|docs/regles[\w-]*\.(?:md|yaml))$")
POUSSE = re.compile(r"fusion_main\.py(?![^\n;&|]*--essai)|\bgit\b[^\n;&|]*\spush\b")
FERMEES = [
    "veux-tu", "voulez-vous", "souhaites-tu", "souhaitez-vous", "tu veux que je", "vous voulez que je",
    "dois-je", "je lance ?", "je continue ?", "oui ou non", "oui/non", "a toi de voir", "a vous de voir",
    "je te laisse choisir", "je te laisse decider", "a toi de choisir", "dis-moi si", "peut-etre",
]
IDENTIFIANT = re.compile(r"\b[RAGHSE]-?\d{1,2}\b")
REGLE_N = re.compile(r"\bregles? (apprises? )?\d{1,3}\b")
SEUIL_LIGNES = 15
FORME_SEULE = ("c :", "d :", "e :", "f :", "g :", "j :", "l :", "o :")  # 30/12 : sans objet quand la réponse est la sortie de la commande du jeu
CHIFFRE = re.compile(r"\d")
SQL = re.compile(r"\bpsql\b|\bselect\b[\s\S]+\bfrom\b", re.I)
LECTURE = re.compile(r"\b(cat|head|tail|sed|grep|rg|wc)\b")


def tour(ents: list[dict]) -> list[dict]:
    """Entrées depuis la dernière demande tapée par l'utilisateur."""
    debut = 0
    for i, e in enumerate(ents):
        if police.demandes([e]):
            debut = i
    return ents[debut:]


def outils(ents: list[dict]) -> list[tuple[str, dict]]:
    res = []
    for e in ents:
        if e.get("type") != "assistant":
            continue
        for p in e.get("message", {}).get("content", []):
            if isinstance(p, dict) and p.get("type") == "tool_use":
                res.append((p.get("name", ""), p.get("input", {}) or {}))
    return res


def textes(ents: list[dict]) -> str:
    morceaux = []
    for e in ents:
        if e.get("type") == "assistant":
            morceaux += [p.get("text", "") for p in e.get("message", {}).get("content", [])
                         if isinstance(p, dict) and p.get("type") == "text"]
    return "\n".join(morceaux)


def modele(ents: list[dict]) -> str:
    for e in reversed(ents):
        m = e.get("message", {}).get("model") if e.get("type") == "assistant" else None
        if m:
            return m.lower()
    return ""


VOIE_COURTE = re.compile(r"tient lieu de conception")
# 29/12 : « code » ou « corrige » donné comme un ordre. Lu avec les accents : « corrigé », « codé » dans un rapport collé ne sont pas des ordres.
# « le code » est un nom, « le coder » un ordre ; « corrige pas » et « si … corrige » n'en sont pas.
AVANT_ORDRE = (r"(?:^|[,:(]|\b(?:ok|oki|oui|go|allez|vas[- ]y|va[- ]y|bon|donc|alors|puis|et|maintenant|tu dois|tu peux(?: pas)?|peux[- ]tu|il faut|faut|"
               r"je veux que tu|je te dis de))")
ORDRE_CODE = re.compile(AVANT_ORDRE + r"[\s\-–•*]*(?:(?:moi|tout|ça|ca)\s+)*(?:(?P<verbe>code|corrige)|(?:(?:le|la|les|l'|me|nous)\s*)*"
                        r"(?P<inf>code[rs]|codez|corrige[rs]|corrigez))\b(?!\s+(?:pas|rien|plus|couleurs?|promo|barres?)\b)")
COLLE = re.compile(r"<pasted_content.*?</pasted_content[^>]*>|```.*?```", re.S)
CHEMINS_CODE = re.compile(r"(^|/)(sql|pipelines|userscripts|\.claude|\.github|docs/attentes)/")
SANS_EFFET = re.compile(r"(^|/)docs/(superpowers/|regles|journal|ligne)")  # une règle notée ou un document de conception ne corrige rien
CODE_AUTREMENT = re.compile(r"\bsed\s+-i|\bgit\b[^\n;&|]*\s(?:apply|revert|cherry-pick)\b")
EMPECHE = re.compile(r"^\W*(?:bloque|deja code|deja corrige|rien a (?:coder|corriger))\s*:\s*(\S.{14,})$", re.M)
ATTEND_ACCORD = re.compile(r"\baccord|\bapprouv|\bapprobation|\bvalid(?:e|es|er|ation)\b|\bton choix\b|\bchoisis|\breponds\b|\bconception\b")
ACCORD_DU = re.compile(r"\bachat|\bachet|\bvente|\bvend|\bencher|\bsupprim|\bsuppression|\beffac")  # règle 2 et données : son accord reste dû


def ordre_code(demande: str) -> str:
    """« code », « corrige » ou vide : l'ordre donné dans ce message (texte collé exclu)."""
    texte = unicodedata.normalize("NFC", COLLE.sub(" ", demande)).lower().replace("’", "'")
    for phrase in re.split(r"[.!?;\n]+", texte):
        for m in ORDRE_CODE.finditer(phrase.strip()):
            if not re.search(r"\b(?:si|s'il|s'ils)\b", phrase.strip()[:m.start() + 1]):
                return "corrige" if (m.group("verbe") or m.group("inf")).startswith("corr") else "code"
    return ""


def code_change(ordre: str, ops: list[tuple[str, dict]]) -> bool:
    """Le tour a changé du code (« code ») ou au moins le fichier fautif (« corrige »), lui-même, par un agent ou par une migration."""
    for nom, inp in ops:
        chemin = str(inp.get("file_path", "") or inp.get("notebook_path", "")).replace("\\", "/")
        if nom in ("Edit", "Write", "MultiEdit", "NotebookEdit") and not SANS_EFFET.search(chemin) and (ordre == "corrige" or CHEMINS_CODE.search(chemin)):
            return True
        if nom in ("Agent", "Task", "Workflow") or "apply_migration" in nom or CODE_AUTREMENT.search(str(inp.get("command", ""))):
            return True
    return False


def empechement(text: str) -> bool:
    """« Déjà codé : … » ou « Bloqué : <cause> ». Attendre son accord n'est pas une cause : « code » est cet accord, sauf achat, vente ou données effacées."""
    m = EMPECHE.search(police.norm(text).replace("*", ""))
    return bool(m) and (not ATTEND_ACCORD.search(m.group(1)) or bool(ACCORD_DU.search(m.group(1))))


def voie_courte(ents: list[dict]) -> bool:
    """Voie courte (CLAUDE.md règle 13) : l'utilisateur a dit « code » ou écrit que son plan approuvé tient lieu de conception."""
    return any(VOIE_COURTE.search(police.norm(d)) or ordre_code(d) for d in police.demandes(ents))


def conception_modifiee(ops: list[tuple[str, dict]]) -> bool:
    return any(nom in ("Edit", "Write", "MultiEdit", "NotebookEdit")
               and CHEMINS_CONCEPTION.search(str(inp.get("file_path", "")).replace("\\", "/"))
               for nom, inp in ops)


def correction_poussee(ops: list[tuple[str, dict]]) -> bool:
    """Le tour a changé du code, une règle ou une consigne, puis l'a envoyé dans le dépôt."""
    return (any(nom in ("Edit", "Write", "MultiEdit", "NotebookEdit")
                and CHEMINS_DECISION.search(str(inp.get("file_path", "")).replace("\\", "/")) for nom, inp in ops)
            and any(POUSSE.search(str(inp.get("command", ""))) for _, inp in ops))


def source(ops: list[tuple[str, dict]]) -> bool:
    for nom, inp in ops:
        if "execute_sql" in nom or nom in ("Read", "Grep"):
            return True
        if nom == "Agent" and inp.get("subagent_type") == "synthese":
            return True
        if nom == "Bash" and (SQL.search(inp.get("command", "")) or LECTURE.search(inp.get("command", ""))):
            return True
    return False


def chiffre(text: str) -> bool:
    return any(CHIFFRE.search(" ".join(c)) for _, lignes in forme.tableaux(text) for c in lignes)


def lignes_hors_tableau(text: str) -> int:
    sans_code = police.CODE.sub("", text)
    return sum(1 for l in sans_code.splitlines() if l.strip() and not l.strip().startswith("|"))


REPORT = [
    "demain matin", "demain soir", "a faire demain", "fais demain", "apres-demain", "apres demain",
    "la semaine prochaine", "plus tard", "apres le prochain match", "ce week-end", "le mois prochain",
]
NE_PEUT_PAS = ["je ne peux pas", "je n'ai pas la possibilite", "impossible pour moi"]
ISSUE = ["je ne sais pas encore", "je le trouve", "preuve"]
HEREDOC = re.compile(r"<<-?\s*['\"]?\w+['\"]?")
ECRIT_FICHIER = re.compile(r"\b(cat|tee)\b[^\n|]*>|>>?\s*[\w./~\\-]+\s*<<|write_text\(|open\([^)]*['\"][wa]b?['\"]")


def reports(text: str) -> list[str]:
    """Phrases de report (horizon) dans les cellules « Action » des tableaux de plan (règle E1 de actives.md)."""
    trouves = []
    for cols, lignes in forme.tableaux(forme.sans_blocs(text)):
        if forme.idx(cols, "action") < 0:
            continue
        ia = forme.idx(cols, "action")
        for l in lignes:
            cellule = police.norm(l[ia]) if ia < len(l) else ""
            trouves += [p for p in REPORT if p in cellule]
    return sorted(set(trouves))


def heredoc_ecrit(ops: list[tuple[str, dict]]) -> bool:
    """Un fichier réellement écrit par heredoc. 17/11 : un appel refusé par garde_heredoc n'a rien écrit, il ne compte pas."""
    import garde_heredoc
    for nom, inp in ops:
        cmd = str(inp.get("command", ""))
        if nom in ("Bash", "PowerShell") and HEREDOC.search(cmd) and ECRIT_FICHIER.search(cmd) and garde_heredoc.verdict(cmd) is None:
            return True
    return False


def rappel_deja_demande(ents: list[dict]) -> bool:
    """17/11 : le rappel de modèle (contrôle a) ne se demande qu'une fois par session ; lu dans les retours de hook déjà reçus
    (jamais dans les réponses de l'assistant, qui peuvent le citer)."""
    return any(e.get("type") != "assistant" and "a : fichiers de conception modifiés sans rappel" in json.dumps(e, ensure_ascii=False)
               for e in ents)


def tableau_plan(text: str) -> bool:
    """17/11 : un tableau de plan = colonnes Priorité | Catégorie | Action (les trois)."""
    return forme_commune.est_plan(text) or any(c[:3] == ["priorite", "categorie", "action"] for c, _ in forme.tableaux(text))


ABSENCE = ["pas en base", "absente de la base", "absent de la base", "pas dans la base", "aucune source", "il me manque"]
BASE = re.compile(r"raw_pages|exports_state|\bgold\.|\bsilver\.|\bcore\.|sql\.py")


def requete_base(ops: list[tuple[str, dict]]) -> bool:
    for nom, inp in ops:
        if "execute_sql" in nom and BASE.search(str(inp.get("query", ""))):
            return True
        if nom in ("Bash", "PowerShell") and BASE.search(str(inp.get("command", ""))):
            return True
    return False


# 19/11 : seulement une déclaration d'action de jeu (exporté, fait, saisi, vendu, enchéri, testé…), jamais une demande de code : une
# proposition au conditionnel (« si un point est déjà fait sur main ») ou une phrase qui parle de code (main, commit, test…) ne compte pas.
ACTION_JEU = r"(saisie?s?|exportee?s?|faite?s?|vendue?s?|encherie?s?|testee?s?|mise?s?|corrigee?s?|changee?s?|reglee?s?)"
FAIT_DECLARE = re.compile(rf"\bj'ai (deja )?(saisi|exporte|fait|vendu|enchere|teste|mis|corrige|change|regle)\b|\bc'est fait\b"
                          rf"|\b(sont|est) (deja )?{ACTION_JEU}\b|\bdeja (fait|saisi|exporte|vendu|enchere|teste)\b")
PHRASE_CODE = re.compile(r"\bsi\b|\bsur main\b|\bcommit|\bpush|\btests?\b|\bfin_etape\b|\bcode\b|\bdis[- ]le\b")


# 30/12 : un export se voit en base, il ne va pas au registre ; sinon chaque « j'ai fait les exports » faisait redonner toute la réponse
EXPORT_SEUL = re.compile(r"\bexport\w*")


def fait_declare(nd: str) -> bool:
    """Vrai si une phrase du message déclare une action faite dans le jeu (FAIT_DECLARE) sans être une phrase de demande de code
    (PHRASE_CODE : « si », « sur main », commit, test…)."""
    return any(FAIT_DECLARE.search(p) and not PHRASE_CODE.search(p) and not EXPORT_SEUL.search(p) for p in re.split(r"[.!?;\n]+", nd))


REGISTRE = re.compile(r"outputs[/\\]\w+[/\\]fait-\d{4}-\d{2}-\d{2}\.md$")
QUE_FAIRE = re.compile(r"\bque faire\b|faut\W*faire\b|\bqu'est[- ]ce que je fais\b|\breprenons\b|\bplan du jour\b|"
                       r"\bon fait quoi\b|^\W*(?:ok\W+|c'est\s+)?fait\W*$|\bexports? (?:sont )?faits?\b")
PLAN_LANCE = re.compile(r"aujourdhui\.py\s+basketvibe|passage_quotidien\.py")
CATEGORIES_S1 = ["composition", "tactique", "entrainement", "transferts", "finances", "analyse"]


def registre_ecrit(ops: list[tuple[str, dict]]) -> bool:
    return any(nom in ("Edit", "Write", "MultiEdit") and REGISTRE.search(str(inp.get("file_path", "")))
               for nom, inp in ops)


def categories_manquantes(text: str, prouve: bool, jeu: str | None) -> list[str]:
    """Catégories S1 absentes du plan : ni en ligne, ni nommées hors tableau avec une requête sur la base."""
    en_ligne = {forme.norm(l[1]) for cols, lignes in forme.tableaux(text) if cols[:2] == ["priorite", "categorie"]
                for l in lignes if len(l) > 1}
    hors_tableau = police.norm("\n".join(l for l in text.splitlines() if not l.strip().startswith("|")))
    manque = []
    for c in CATEGORIES_S1:
        if c in en_ligne:
            continue
        if c == "composition" and jeu == "basketvibe":
            if amical_auto.actif():  # 18/12 (étape 2, G8) : sans fiche d'amical automatique, la ligne Composition n'est plus obligatoire
                manque.append("Composition (amical du jour, toujours une ligne en BasketVibe)")
        elif c not in hors_tableau or not prouve:
            manque.append(c.capitalize())
    return manque


REDEMANDE = re.compile(r"\b(?:Tu (?:as|l['’]as|les as)|As-tu)\s+(?:bien\s+)?(?:déplacé|offert|fait|exporté|saisi|rechargé|envoyé|réglé|ajusté|signé|passé)\b[^?]*\?\s*$", re.I)


def plan_du_jour() -> str:
    """Le plan court que le code a écrit aujourd'hui (heure de Paris) ; vide s'il n'y en a pas."""
    p = forme.RACINE / f"outputs/basketvibe/plan-court-{heure_paris.aujourdhui().isoformat()}.md"
    return p.read_text(encoding="utf-8") if p.exists() else ""


def plan_incomplet(text: str, ops_tour: list[tuple[str, dict]], plan: str) -> list[str]:
    """29/12 (règle E15) : ce que la réponse a laissé du plan du code."""
    if not any(PLAN_LANCE.search(str(inp.get("command", ""))) for _, inp in ops_tour):
        return ["plan non relancé dans ce tour : python -I pipelines/aujourdhui.py basketvibe"]
    manque, n = [], police.norm(text)
    bloc = re.search(r"Matchs d’aujourd’hui et de demain :\n((?:- .*\n?)+)", plan)
    for adv in re.findall(r"^- \w+ \d{2}/\d{2}(?: \d{2}:\d{2})? (.+?) : ", bloc.group(1) if bloc else "", re.M):
        if police.norm(adv) not in n:
            manque.append(f"match contre {adv} absent")
    m = re.search(r"^Exports à faire : (.+)$", plan, re.M)
    lignes = [forme.norm(l[1]) for cols, ls in forme.tableaux(text) if cols[:2] == ["priorite", "categorie"] for l in ls if len(l) > 1]
    if m and m.group(1).strip() != "aucun" and "export" not in lignes and f"### {forme_commune.EXPORTS}" not in text:
        manque.append("le plan demande des exports, aucune ligne Export")
    return manque


COMMANDE_JEU = re.compile(r"aujourdhui(?:_\w+)?\.py|passage_quotidien\.py")


def hors_forme(text: str, ops_tour: list[tuple[str, dict]]) -> list[str]:
    """29/12 (« TOUS les que faire doivent être sous la même forme ») : la commande du jeu a tourné et la réponse n'en a pas la forme.
    La liste d'exports seule (première étape d'un passage) a son propre titre."""
    if not any(COMMANDE_JEU.search(str(inp.get("command", ""))) for _, inp in ops_tour) or forme_commune.est_liste_exports(text):
        return []
    return forme_commune.fautes(text)


def agent_general(ops: list[tuple[str, dict]]) -> bool:
    return any(nom in ("Agent", "Task") and inp.get("subagent_type", "general-purpose") == "general-purpose"
               for nom, inp in ops)


def fautes_de(text: str, ents: list[dict]) -> list[str]:
    n = police.nettoie(text)
    t = tour(ents)
    ops_session, ops_tour = outils(ents), outils(t)
    dem = police.demandes(t)
    conception = bool(dem) and bool(police.CONCEPTION.search(police.norm(dem[-1]))) or conception_modifiee(ops_tour)
    f = []
    if conception_modifiee(ops_session) and not rappel_deja_demande(ents):
        dit = police.norm(textes(ents) + "\n" + text)
        attendu = "/model sonnet" if "opus" in modele(ents) else "/model opus"
        # voie courte : la déclaration « opus avant, sonnet après » faite une fois dans la session suffit
        if attendu not in dit and not (voie_courte(ents) and ("/model opus" in dit or "/model sonnet" in dit)):
            f.append(f"a : fichiers de conception modifiés sans rappel « {attendu} » — dis-le en une ligne "
                     "(« /model opus avant, /model sonnet après le commit »)")
    lance = any(COMMANDE_JEU.search(str(inp.get("command", ""))) for _, inp in ops_tour)  # 29/12 : la commande du jeu lit la base, c'est la source
    if chiffre(text) and not lance and not source(ops_tour):
        f.append("c : tableau chiffré sans requête SQL, fichier lu ou `synthese` dans ce tour")
    f += [f"d : phrase fermée « {p} » — tranche (« fais X »), doute en une demi-ligne après" for p in FERMEES if p in n]
    if (forme.a_plan(text) or forme_commune.est_plan(text)) and reports(text):
        f.append("f : action reportée (" + ", ".join(reports(text)) + ") — horizon = aujourd'hui seulement, "
                 "ce qui n'est pas faisable ce soir n'est pas écrit")
    if any(p in n for p in NE_PEUT_PAS) and not any(p in n for p in ISSUE):
        f.append("g : « je ne peux pas » sans preuve — donne la mesure ou « je ne sais pas encore, je le trouve ainsi : <commande> »")
    if any(p in n for p in ABSENCE) and not requete_base(ops_tour):
        f.append("j : donnée dite absente sans requête sur la base dans ce tour — interroge `bronze.raw_pages` "
                 "(tous les page_type) ou la vue gold avant de demander un export (règle E6)")
    if agent_general(ops_tour) and "introuvable" not in n:
        f.append("h : agent lancé en general-purpose — utilise le type propre de .claude/agents/ "
                 "(ou dis que le type est introuvable)")
    if heredoc_ecrit(ops_tour):
        f.append("i : fichier écrit par heredoc dans le terminal — utilise l'outil Write")
    nd = police.norm(dem[-1]) if dem else ""
    if fait_declare(nd) and not police.CONCEPTION.search(nd) and not registre_ecrit(ops_tour):
        f.append("k : l'utilisateur dit avoir fait quelque chose — inscris-le dans `outputs/<jeu>/fait-<jour>.md` "
                 "(heure, quoi, « déclaré par l'utilisateur ») avant tout résumé")
    if QUE_FAIRE.search(nd) and not police.CONCEPTION.search(nd) and tableau_plan(text) and (manque := hors_forme(text, ops_tour)):
        f.append("q : « que faire » hors de la forme commune à tous les jeux (" + " ; ".join(manque) + ") — cette fois, et seulement pour cette raison, donne la sortie de la commande telle quelle")
    if QUE_FAIRE.search(nd) and tableau_plan(text) and not forme_commune.conforme(text):  # la forme commune nomme déjà chaque catégorie
        manque = categories_manquantes(text, requete_base(ops_tour), forme.jeu_de(text, forme.commandes(ents)))
        if manque:
            f.append("l : catégories absentes du plan (" + ", ".join(manque) + ") — une ligne chacune, ou nommée "
                     "dans le commentaire avec la requête qui prouve qu'elle est vide")
    if (QUE_FAIRE.search(nd) and not police.CONCEPTION.search(nd) and tableau_plan(text)
            and forme.jeu_de(text, forme.commandes(ents)) == "basketvibe"):
        if manque := plan_incomplet(text, ops_tour, plan_du_jour()):
            f.append("m : « que faire » BasketVibe incomplet (" + " ; ".join(manque) + ") — rends le plan entier")
    if correction_poussee(ops_tour) and (manque := police.tableau_decisions(text)):
        f.append(f"n : correction envoyée sans le tableau des décisions ({manque}) — skill `retro-session` : règle générale, règle gênée, contrôle, "
                 f"vrai plan refait, puis {police.COLONNES_DECISIONS}")
    # 29/12, « arrête de me dire tu as déplacé » : la réponse ne finit pas en demandant si une action a été faite
    fin = text.strip().rsplit("\n\n", 1)[-1]
    if REDEMANDE.search(fin):
        f.append("o : la réponse finit en demandant si une action est faite — donne l'action et arrête-toi, la base ou la déclaration le dira")
    if dem and (ordre := ordre_code(dem[-1])) and not code_change(ordre, ops_tour) and not empechement(text):
        f.append(f"p : il a dit « {ordre} » et rien n'est codé — c'est son accord : prends la solution la plus simple, code, teste, pousse maintenant, sans "
                 "question ni document à approuver ; sinon une ligne « Déjà codé : <preuve> » ou « Bloqué : <cause> »")
    if conception:
        nb = lignes_hors_tableau(text)
        if nb > SEUIL_LIGNES:
            f.append(f"e : réponse de conception de {nb} lignes (max {SEUIL_LIGNES}) — une phrase de résultat, 5 lignes")
        brut = police.CITATION.sub(" ", police.CODE.sub(" ", text))
        ids = sorted({m.group(0) for m in IDENTIFIANT.finditer(brut)} | {m.group(0) for m in REGLE_N.finditer(n)})
        if ids:
            f.append("e : identifiants internes (" + ", ".join(ids[:5]) + ") — dis ce qu'ils veulent dire en mots")
    if lance and forme_commune.conforme(text):
        f = [x for x in f if not x.startswith(FORME_SEULE)]
    return f


def main() -> int:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    data = json.load(sys.stdin)
    if data.get("stop_hook_active") or data.get("hook_event_name", "Stop") != "Stop":
        return 0
    ents = forme.entrees(data.get("transcript_path", ""))
    text = data.get("last_assistant_message") or police.last_text(ents)
    fautes = fautes_de(text, ents)
    if fautes:
        print(json.dumps({"decision": "block", "reason": "Contrôle de sortie : " + " ; ".join(fautes)
                          + ". Corrige seulement ces points : ne relance ni le dossier ni l'agent police." + forme.DEJA_AFFICHEE},
                         ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

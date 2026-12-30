"""Test du hook pipelines/controle.py : un cas valide et un cas fautif par contrôle (a, c à j ; b retiré en S1).

Lancer : python pipelines/test_controle.py   (code 1 si un cas se trompe)
"""

import sys

sys.path.insert(0, str(__file__.rsplit("pipelines", 1)[0] + "pipelines"))
import amical_auto  # noqa: E402
import controle  # noqa: E402
import forme_commune  # noqa: E402


def demande(t):
    return {"type": "user", "message": {"content": t}}


def outil(nom, inp, model="claude-sonnet"):
    return {"type": "assistant", "message": {"model": model, "content": [{"type": "tool_use", "name": nom, "input": inp}]}}


def dit(t, model="claude-sonnet"):
    return {"type": "assistant", "message": {"model": model, "content": [{"type": "text", "text": t}]}}


PLAN = """| Priorité | Catégorie | Action |
|---|---|---|
| 🟩 SUIVI | Export | Exporter la page du match. |
"""
PLAN_REPORT = """| Priorité | Catégorie | Action |
|---|---|---|
| 🟧 IMPORTANT | Export | Exporter la page du match demain matin. |
"""
PLAN_DEMAIN = """| Priorité | Catégorie | Action |
|---|---|---|
| 🟥 URGENT | Composition | Saisir ce soir la composition du match de demain 13:00. |
"""
CHIFFRE = """| Joueur | Points |
|---|---|
| Baron | 18 |
"""
LIGNES = {"composition": "🟥 URGENT | Composition | Saisir l'amical du jour.",
          "tactique": "🟥 URGENT | Tactique | Saisir la ligue.",
          "entrainement": "🟧 IMPORTANT | Entraînement | Garder les réglages.",
          "transferts": "🟧 IMPORTANT | Transferts | Enchérir sur Baron.",
          "finances": "🟩 SUIVI | Finances | Billets à 12.",
          "analyse": "🟩 SUIVI | Analyse | Lire la défaite."}


def plan_bv(sans=(), commentaire=""):
    corps = "\n".join(f"| {l} |" for c, l in LIGNES.items() if c not in sans)
    return f"BasketVibe\n\n| Priorité | Catégorie | Action |\n|---|---|---|\n{corps}\n\n{commentaire}\n"




def commun(jeu="BasketVibe", sans="", exports=(("Page Personnel", "169 h", "aujourd'hui"),)):
    """Le « que faire » tel que la commande l'écrit (forme commune, 29/12)."""
    import datetime as dt
    faire = [("🟥 URGENT", "Composition", "Saisir la fiche Bologna Ravens."), ("🟥 URGENT", "Tactique", "Saisir la fiche Wrzos Zmigrod.")]
    return forme_commune.rendre({"jeu": jeu, "maintenant": dt.datetime(2026, 12, 29, 14, 3), "exports": exports,
                                 "faire": [f for f in faire if not sans or sans not in f[2]]})


PLAN_COMPLET = commun()
PLAN_PRESQUE = plan_bv(("transferts",), "Transferts : aucune enchère en cours (gold.bv_agenda).")
PLAN_SANS_COMPO = plan_bv(("composition",), "Composition : aucun match aujourd'hui (gold.bv_agenda).")
BV_SQL = outil("Bash", {"command": "python -I pipelines/sql.py \"select * from gold.bv_agenda\""})
SQL = outil("mcp__supabase__execute_sql", {"query": "select 1"})
LANCE = outil("Bash", {"command": "python -I pipelines/aujourdhui.py basketvibe"})
LANCE_HW = outil("Bash", {"command": "python -I pipelines/aujourdhui_hardwood.py"})
SKILL = outil("Skill", {"skill": "deja-fait"})
EDIT_SQL = outil("Edit", {"file_path": "/x/assistant-jeux/sql/gold/070_vue.sql"})
EDIT_OUT = outil("Write", {"file_path": "/x/assistant-jeux/outputs/basketvibe/fait-2026-11-02.md"})
LONG = "\n".join(f"ligne {i}" for i in range(20))

CAS = [
    # a : modèle
    ("a conception sans rappel", "Fait.", [demande("ajoute la vue"), EDIT_SQL], False),
    ("a conception avec rappel opus", "Fait. /model sonnet après le commit.",
     [demande("ajoute la vue"), dit("/model opus avant", "claude-sonnet"), EDIT_SQL], True),
    ("a session opus sans retour sonnet", "Fait.", [demande("ajoute la vue"), outil("Edit", {"file_path": "pipelines/x.py"}, "claude-opus")], False),
    ("a session opus avec retour sonnet", "Fait, /model sonnet après le commit.",
     [demande("ajoute la vue"), outil("Edit", {"file_path": "pipelines/x.py"}, "claude-opus")], True),
    ("a voie courte, rappel déclaré une fois", "Fait.",
     [demande("ce plan approuvé tient lieu de conception"), dit("/model opus avant", "claude-sonnet"),
      outil("Edit", {"file_path": "pipelines/x.py"}, "claude-opus")], True),
    ("a voie courte sans aucun rappel", "Fait.",
     [demande("ce plan approuvé tient lieu de conception"), outil("Edit", {"file_path": "pipelines/x.py"}, "claude-opus")], False),
    ("a fichier hors conception", "Noté.", [demande("j'ai fait l'export"), EDIT_OUT], True),
    # b : retiré en S1 (deja-fait chargé avant le plan, plus de blocage après)
    ("b plan sans deja-fait ne bloque plus", PLAN, [demande("la suite"), SQL], True),
    ("b plan avec deja-fait", PLAN, [demande("la suite"), SKILL, SQL], True),
    # c : preuve
    ("c tableau chiffré sans source", CHIFFRE, [demande("stats")], False),
    ("c tableau chiffré avec SQL", CHIFFRE, [demande("stats"), SQL], True),
    ("c tableau chiffré avec synthese", CHIFFRE, [demande("stats"), outil("Agent", {"subagent_type": "synthese"})], True),
    # d : phrases fermées
    ("d veux-tu que", "Veux-tu que je lance la vue ?", [demande("stats")], False),
    ("d peut-être", "Il faut peut-être vendre Baron.", [demande("stats")], False),
    ("d citée entre guillemets", "Interdit désormais : « veux-tu que ».", [demande("stats")], True),
    ("d décision tranchée", "Vends Baron aujourd'hui.", [demande("stats")], True),
    # e : concision et identifiants
    ("e conception trop longue", LONG, [demande("conçois le hook")], False),
    ("e conception courte", "Hook ajouté, 12 tests passent.", [demande("conçois le hook")], True),
    ("e identifiant interne", "Fait, comme le demande R-1 et la règle 75.", [demande("conçois le hook")], False),
    ("e longue hors conception", LONG, [demande("raconte le match")], True),
    # f : horizon
    ("f action reportée", PLAN_REPORT, [demande("la suite"), SKILL, SQL], False),
    ("f composition d'un match de demain", PLAN_DEMAIN, [demande("la suite"), SKILL, SQL], True),
    ("f bloc Si hors colonne Action", PLAN + "\n**Si** :\n- titre acquis : faire tourner les jeunes plus tard.\n",
     [demande("la suite"), SQL], True),
    ("f tableau Si | Action non lu", PLAN + "\n| Si | Action |\n|---|---|\n| titre acquis | jeunes la semaine prochaine |\n",
     [demande("la suite"), SQL], True),
    ("f bloc Plan de saison", "### Plan de saison\nTitre, puis jeunes plus tard.\n\n" + PLAN,
     [demande("la suite"), SQL], True),
    ("f report dans Action après un bloc Si", "**Si** :\n- titre acquis.\n\n### Ce soir\n" + PLAN_REPORT,
     [demande("la suite"), SQL], False),
    # g : « je ne peux pas »
    ("g je ne peux pas sans preuve", "Je ne peux pas lire la base.", [demande("stats")], False),
    ("g je ne peux pas avec issue", "Je ne peux pas dire, je ne sais pas encore : je le trouve avec dossier.py.", [demande("stats")], True),
    # h : type d'agent
    ("h general-purpose", "Lancé.", [demande("analyse"), outil("Agent", {"subagent_type": "general-purpose"})], False),
    ("h type propre", "Lancé.", [demande("analyse"), outil("Agent", {"subagent_type": "match"})], True),
    ("h type introuvable déclaré", "Le type veille est introuvable, j'utilise general-purpose.",
     [demande("analyse"), outil("Agent", {"subagent_type": "general-purpose"})], True),
    # i : heredoc
    # 17/11 : un appel refusé par garde_heredoc n'a rien écrit ; seul un fichier réellement écrit par heredoc déclenche i
    ("i heredoc refusé par la garde : rien d'écrit", "Fait.", [demande("écris"), outil("Bash", {"command": "cat > a.md <<'EOF'\nx\nEOF"})], True),
    ("i heredoc refusé (PowerShell) : rien d'écrit", "Fait.", [demande("écris"), outil("PowerShell", {"command": "python - <<'EOF'\nopen('a','w')\nEOF"})], True),
    ("i heredoc qui écrit pour de bon (non refusé)", "Fait.", [demande("écris"), outil("Bash", {"command": "ruby - <<'EOF'\nFile.open('a', 'w')\nEOF"})], False),
    # 17/11 : le rappel de modèle (a) ne se demande qu'une fois par session
    ("a rappel déjà demandé dans la session", "Fait.",
     [demande("ajoute la vue"), {"type": "system", "message": {"content": "Contrôle de sortie : a : fichiers de conception modifiés sans rappel « /model opus »"}}, EDIT_SQL], True),
    # 17/11 : l ne s'applique que si la réponse contient un tableau de plan (Priorité | Catégorie | Action)
    ("l tableau sans colonne Action : pas un plan", "| Priorité | Catégorie |\n|---|---|\n| 🟩 SUIVI | Export |\n", [demande("que faire"), BV_SQL, LANCE], True),
    ("i heredoc de lecture", "Fait.", [demande("lis"), outil("Bash", {"command": "python - <<'EOF'\nprint(1)\nEOF"})], True),
    ("j absence sans requête", "La Preview n'est pas en base.", [demande("preview ?")], False),
    ("j absence après requête", "La Preview n'est pas en base.",
     [demande("preview ?"), outil("Bash", {"command": "python -I pipelines/sql.py \"select page_type from bronze.raw_pages\""})], True),
    # k : registre fait
    ("k saisie déclarée sans registre", "Noté, bonne soirée.", [demande("les deux compos sont faites")], False),
    ("k j'ai exporté : la base le voit (30/12)", "Merci.", [demande("j'ai exporté le personnel")], True),
    ("k j'ai fait les exports et j'ai vendu Baron (30/12)", "Merci.", [demande("j'ai fait les exports. j'ai vendu Baron")], False),
    ("k saisie déclarée avec registre", "Noté.", [demande("j'ai saisi l'amical"), EDIT_OUT], True),
    ("k conception qui parle de fait", "Hook ajouté.", [demande("conçois le hook, j'ai fait le plan")], True),
    ("k demande de code « si un point est déjà fait sur main » (19/11)", "Commit poussé.",
     [demande("Si un point est déjà fait sur main, ne le refais pas : dis-le.\n1. Priorité : l'export de la page d'un match. Test.")], True),
    ("k j'ai vendu sans registre (19/11)", "Noté.", [demande("j'ai vendu Baron ce matin")], False),
    ("k enchère déclarée sans registre (19/11)", "Noté.", [demande("l'enchère sur Fontana est faite")], False),
    # l : catégories du « que faire »
    ("l plan incomplet", PLAN, [demande("que faire"), SQL], False),
    ("l plan complet", PLAN_COMPLET, [demande("que faire"), BV_SQL, LANCE], True),
    ("l catégorie vide nommée sans requête", PLAN_PRESQUE, [demande("que faire")], False),
    ("l catégorie vide nommée après requête (jeu sans commande)", PLAN_PRESQUE.replace("BasketVibe", "Derby Manager"), [demande("que faire"), BV_SQL], True),
    ("l BasketVibe sans ligne Composition", PLAN_SANS_COMPO, [demande("que faire"), BV_SQL], False),
    ("l autre jeu, Composition dans le commentaire", PLAN_SANS_COMPO.replace("BasketVibe", "Hardwood"),
     [demande("que faire"), outil("Bash", {"command": "python -I pipelines/sql.py \"select * from gold.hw_agenda\""})], True),
]

# 18/12 (étape 2, G8) : amical_auto faux (défaut) : « Composition (amical du jour) » n'est plus obligatoire ; les autres catégories le restent.
# Les cas de CAS affirment le comportement d'avant (amical_auto vrai), ceux-ci le mode faux.
CAS_REDEMANDE = [  # 29/12 : « arrête de me dire tu as déplacé »
    ("o redemande si fait", "Offre à déplacer.\n\nTu as déplacé l'offre de Rask sur Blake ?", [demande("que faire")], False),
    ("o redemande les exports", "Liste prête.\n\nTu as fait les exports ?", [demande("que faire")], False),
    ("o question de décision", "Deux voies.\n\nTu valides cette conception ?", [demande("que faire")], True),
    ("o action donnée sans question", "Exporte les rosters Islande.", [demande("que faire")], True),
]
CAS_AMICAL_FAUX = [
    ("l amical_auto faux : BasketVibe sans ligne Composition, plus faute", commun(sans="Bologna"), [demande("que faire"), BV_SQL, LANCE], True),
    ("l amical_auto faux : une autre catégorie absente reste une faute", plan_bv(("transferts",), "Composition : aucun amical."),
     [demande("que faire"), BV_SQL], False),
    ("l amical_auto faux : plan complet", PLAN_COMPLET, [demande("que faire"), BV_SQL, LANCE], True),
]

# 29/12 (« Coder ce contrôle ») : la réponse du 29/12 ne reprenait que la ligne des exports.
PLAN_CODE = """# BasketVibe — 29/12 14:03

Matchs d’aujourd’hui et de demain :
- amical 30/12 08:00 Bologna Ravens : fiche x
- ligue 30/12 20:00 Wrzos Zmigrod : fiche y

Exports à faire : la page Personnel

"""
ENTIER = """BasketVibe

| Priorité | Catégorie | Action |
|---|---|---|
| 🟥 URGENT | Composition | Saisir la fiche Bologna Ravens. |
| 🟥 URGENT | Tactique | Saisir la fiche Wrzos Zmigrod. |
| 🟧 IMPORTANT | Entraînement | Vérifier l'écran. |
| 🟧 IMPORTANT | Transferts | Aucun achat : solde projeté négatif. |
| 🟩 SUIVI | Finances | Solde projeté au 15/02 négatif. |
| 🟩 SUIVI | Analyse | Barcelona gagné aux ballons perdus. |
| 🟩 SUIVI | Export | Exporter la page Personnel. |
"""
EXPORTS_SEULS = """BasketVibe

| Priorité | Catégorie | Action |
|---|---|---|
| 🟥 URGENT | Export | Exporter la page Personnel. |
"""
CAS_PLAN_ENTIER = [
    ("m la seule ligne des exports", EXPORTS_SEULS, [demande("que faire"), LANCE], False),
    ("m plan entier", commun(), [demande("que faire"), LANCE, BV_SQL, LANCE], True),
    ("m la demande telle que tapée (faute de frappe)", EXPORTS_SEULS,
     [demande("je le referais; qu'est ce qu'i lfaut faire pour basketvibe la ?"), LANCE], False),
    ("m « fait » après les exports", EXPORTS_SEULS, [demande("fait"), LANCE], False),
    ("m un match de demain oublié", commun(sans="Bologna"),
     [demande("que faire"), LANCE, BV_SQL], False),
    ("m plan pas relancé dans le tour", commun(), [demande("que faire"), BV_SQL], False),
    ("q ancien tableau unique après la commande", ENTIER, [demande("que faire"), LANCE, BV_SQL], False),
    ("q une partie retirée par la session", commun().replace(f"### {forme_commune.FAIRE}", "### Autre"), [demande("que faire"), LANCE, BV_SQL], False),
    ("q un autre jeu : la même règle", commun("Hardwood"), [demande("que faire"), LANCE_HW], True),
    ("q un autre jeu récrit à la main", ENTIER.replace("BasketVibe", "Hardwood"), [demande("fait"), LANCE_HW, BV_SQL], False),
    ("q la liste d'exports seule", "# Exports d'abord — BasketVibe\n\n" + EXPORTS_SEULS.replace("Export |", "Composition |"),
     [demande("autre chose"), LANCE], True),
    ("m export du plan sans la partie Exports", ENTIER.replace("| 🟩 SUIVI | Export | Exporter la page Personnel. |\n", ""),
     [demande("que faire"), LANCE, BV_SQL], False),
    ("m autre demande : pas concernée", EXPORTS_SEULS, [demande("explique la lenteur")], True),
    ("m « fait une rétro » n'est pas « fait »", EXPORTS_SEULS, [demande("fait une retro et corrige"), EDIT_OUT], True),
]

TABLEAU = """Corrigé. /model opus avant, /model sonnet après le commit.

| Décision | Gardée | Contrôle | Preuve dans le vrai plan |
|---|---|---|---|
| Exports en tête du plan | oui | test des exports | plan du jour, première ligne |
"""
SANS_TABLEAU = "Corrigé. /model opus avant, /model sonnet après le commit."
CODE = outil("Edit", {"file_path": "C:\\repo\\pipelines\\aujourdhui_teamsoccer.py"})
REGLE = outil("Edit", {"file_path": "/home/user/assistant-jeux/docs/regles-utilisateur.md"})
PLAN_ECRIT = outil("Write", {"file_path": "/home/user/assistant-jeux/outputs/hardwood/que-faire-2026-12-29.md"})
FUSION = outil("Bash", {"command": "python -I pipelines/fusion_main.py"})
CAS_DECISIONS = [  # 29/12, tous les jeux : une correction envoyée finit par le tableau des décisions
    ("n correction de code envoyée sans tableau", SANS_TABLEAU, [demande("corrige"), CODE, FUSION], False),
    ("n règle envoyée par git push sans tableau", SANS_TABLEAU, [demande("garde ça"), REGLE, outil("Bash", {"command": "git push origin HEAD:main"})], False),
    ("n tableau complet", TABLEAU, [demande("corrige"), CODE, FUSION], True),
    ("n tableau sans preuve", TABLEAU.replace("plan du jour, première ligne", "—"), [demande("corrige"), CODE, FUSION], False),
    ("n plan du jour envoyé, aucun code changé", "Plan envoyé.", [demande("relance hardwood"), PLAN_ECRIT, FUSION], True),
    ("n code changé, pas encore envoyé", SANS_TABLEAU, [demande("corrige"), CODE, outil("Bash", {"command": "python -I pipelines/fusion_main.py --essai"})], True),
    ("n correction d'un tour précédent", "Rien d'autre à dire.", [demande("corrige"), CODE, FUSION, dit(TABLEAU), demande("merci")], True),
]

DOC = outil("Write", {"file_path": "/home/user/assistant-jeux/docs/superpowers/specs/2026-12-29-forme-design.md"})
PROPOSE = "Deux voies possibles, je prends la première.\n\nTu valides cette conception ?"
CAS_ORDRE = [  # 29/12, « dans mes sessions je lui dis tjrs code mais il fait rien » : (nom, réponse, tour, correct)
    ("p « code » : une proposition à valider", PROPOSE, [demande("code")], False),
    ("p « Coder la fiche » : un document de conception", PROPOSE, [demande("Coder la fiche"), DOC], False),
    ("p « code tout ça » : seule la règle est notée", "Noté.", [demande("Tu m'as rien dit pour les recrues, code tout ça"), REGLE], False),
    ("p « oui corrige » : une question", "Quelle page ?", [demande("Oui corrige, et demande l'historique")], False),
    ("p bloqué par l'attente de son accord", "Bloqué : j'attends ton accord sur la conception.", [demande("code")], False),
    ("p « code » suivi de code", SANS_TABLEAU, [demande("code"), CODE], True),
    ("p « corrige » suivi de la fiche corrigée", "Fiche corrigée.", [demande("corrige moi ce passage"), PLAN_ECRIT], True),
    ("p vraie cause dite", "**Bloqué** : la base ne répond pas depuis 14:10, erreur de connexion.", [demande("code")], True),
    ("p déjà codé, avec la preuve", "Déjà codé : poussé à 13:52, le plan du jour le montre.", [demande("ok code")], True),
    ("p une enchère garde son accord", "Bloqué : l'enchère sur Fontana demande ton accord écrit.", [demande("go, code")], True),
    ("p « corrige pas »", "Rien touché.", [demande("corrige pas ça travaille là-bas")], True),
    ("p rapport collé « Corrigé et poussé »", "Lu.", [demande("Corrigé et poussé : la fiche\nCodé : le plan")], True),
    ("p le code comme nom", "Il est poussé.", [demande("et le code il est où ?")], True),
    ("p condition", "Aucune erreur.", [demande("regarde le plan, s'il y a une erreur, corrige-la")], True),
    ("p ordre d'un tour précédent", "De rien.", [demande("code"), CODE, dit(TABLEAU), demande("merci")], True),
]
ORDRES = {"code": "code", "Coder ce contrôle": "code", "vas-y code": "code", "tu dois le coder, c'est la première chose à faire": "code",
          "tu peux corriger ça ?": "corrige", "Corriger ta grossière erreur": "corrige", "donne leur âge, code tout ça": "code",
          "- corrige la fiche": "corrige", "tu as codé quoi ?": "", "c'est codé ?": "", "code couleur bleu pour la coupe": "",
          "pourquoi tu corriges pas": "", "que faire basketvibe": "", "tout le code est nul": "", "ne corrige rien": ""}

if __name__ == "__main__":
    echecs = 0
    for phrase, attendu in ORDRES.items():
        if controle.ordre_code(phrase) != attendu:
            echecs += 1
            print("❌ ordre lu", repr(controle.ordre_code(phrase)), "dans", phrase)
    CAS_TOUS = [(*c, True) for c in CAS] + [(*c, False) for c in CAS_AMICAL_FAUX] + [(*c, False) for c in CAS_PLAN_ENTIER + CAS_DECISIONS + CAS_REDEMANDE + CAS_ORDRE]
    for nom, texte, ents, attendu, amical in CAS_TOUS:
        amical_auto.actif = lambda v=amical: v
        controle.plan_du_jour = lambda p=PLAN_CODE if nom.startswith("m ") else "": p  # les cas des catégories n'ont pas de plan écrit
        fautes = controle.fautes_de(texte, ents)
        ok = (not fautes) == attendu
        echecs += not ok
        print(("✅" if ok else "❌"), nom, "" if ok else f"— {fautes}")
    print(f"{len(CAS_TOUS) - echecs}/{len(CAS_TOUS)}")
    sys.exit(1 if echecs else 0)

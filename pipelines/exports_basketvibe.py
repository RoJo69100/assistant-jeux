"""Les pages BasketVibe à exporter, dites simplement (30/12, utilisateur : « fais quelque chose de très lisible, épuré et simple à lire »).

Une dizaine de moteurs écrivent leurs demandes avec âges, seuils et noms de portes. clair() n'en garde que la page à ouvrir et la raison en
quelques mots ; une phrase inconnue reste lisible (repli : forme_commune.export). liste() réunit les demandes d'une même page.
Test : python -I pipelines/test_exports_basketvibe.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forme_commune as fc  # noqa: E402

AUJ, TARD = fc.AVANT[1], fc.PLUS_TARD
J = r"(\d{2}/\d{2})"


def _jour(jj_mm) -> str:
    j, m = map(int, jj_mm.split("/"))
    return f"{'1er' if j == 1 else j} {fc.MOIS[m - 1]}"


def _ancien(t) -> str:
    m = re.search(rf"capture du {J} (\d{{2}}:\d{{2}})", t)
    return f"dernier export le {_jour(m[1])} à {m[2]}" if m else "jamais exporté" if "jamais exporté" in t else ""


# (motif, page, pourquoi, quand) ; page, pourquoi et quand : texte ou fonction du résultat de recherche ; le premier motif qui convient gagne
REGLES = [
    (r"\bMarché \(toutes les pages\)", "Marché, toutes les pages", "juste avant ton « fait » : les prix bougent vite", AUJ),
    (rf"l'amical contre (.+?) \({J} (\d\d:\d\d)\), après le match", lambda m: f"Amical contre {m[1]}, quand il est fini",
     lambda m: f"il se joue ce matin à {m[3]} : le résultat et le test", AUJ),
    (rf"page du match : l'amical contre (.+?) \({J}|page du match amical contre (.+?) \({J}", lambda m: f"Amical contre {m[1] or m[3]}",
     lambda m: f"joué le {_jour(m[2] or m[4])} : le résultat et le test", AUJ),
    (rf"page du match : le match de (\w+) contre (.+?) \({J}|page du match de (\w+) contre (.+?) \({J}",
     lambda m: f"Match de {m[1] or m[4]} contre {m[2] or m[5]}, tous les onglets", lambda m: f"joué le {_jour(m[3] or m[6])} : le résultat et l'analyse", AUJ),
    (rf"^Page du match contre (.+?) \({J}\) : .*manqu", lambda m: f"Match contre {m[1]} du {_jour(m[2])}, onglet Details", "il manque des quarts-temps",
     lambda m: TARD),
    (rf"preset.*aperçu du match de \w+ contre (.+?) \({J}|aperçu du match (?:de \w+ )?contre (.+?) \({J}.*preset", lambda m: f"Aperçu du match contre {m[1] or m[3]}",
     lambda m: f"il se joue le {_jour(m[2] or m[4])} ; fais d'abord le preset de l'adversaire", AUJ),
    (rf"aperçu du match (?:de \w+ )?contre (.+?) \({J}", lambda m: f"Aperçu du match contre {m[1]}", lambda m: f"il se joue le {_jour(m[2])}", AUJ),
    (rf"aperçu du match de (\w+) du {J}", lambda m: f"Aperçu du match de {m[1]}", lambda m: f"il se joue le {_jour(m[2])}", AUJ),
    (rf"les (\d+) derniers matchs de ligue de (.+?)(?: pas encore en base)?, notre adversaire du {J}",
     lambda m: f"Les {m[1]} derniers matchs de ligue de {m[2]}, onglet Details" if m[1] != "1" else f"Le dernier match de ligue de {m[2]}, onglet Details",
     lambda m: f"notre adversaire du {_jour(m[3])}", AUJ),
    (rf"^Effectif de (.+?) \(.*adversaire du {J}", lambda m: f"Effectif de {m[1]}, onglet statistiques", lambda m: f"notre adversaire du {_jour(m[2])}", AUJ),
    (r"page Académie", "Académie", "le rapport du scout", AUJ),
    (r"page Équipe|^Équipe \(aperçu, joueurs\)", "Équipe (Roster)", "la forme et la fatigue du jour", AUJ),
    (r"page Finances", "Finances", lambda m: "", AUJ),
    (r"page Mes enchères", "Mes enchères", "où en sont tes offres", AUJ),
    (r"page Entraînement", "Entraînement", "les progrès de dimanche", AUJ),
    (r"calendrier \(page Amicaux\)", "Amicaux, la liste", "aucun amical connu pour demain", AUJ),
    (r"offres? du sponsor|sponsor", "Sponsor", "les offres à comparer", AUJ),
    (r"historique global des transferts", "Historique global des transferts", "une fois par jour, pour les prix", TARD),
    (r"les (\d+) matchs de la ligue joués hier", lambda m: f"Les {m[1]} matchs de la ligue d'hier" if m[1] != "1" else "Le match de la ligue d'hier",
     lambda m: "étude du moteur" + (f" ; [la liste]({li[0]})" if (li := re.findall(r"\]\((http[^)]+)\)", m.string)) else ""), TARD),
    (r"Classement de (?:la |l['’]|ma )(.+?)(?: —|$)", lambda m: f"Classement {m[1]}", "", TARD),
    (r"onglet (Équipes|Joueurs|Blessés) de ma ligue", lambda m: f"Ma ligue, onglet {m[1]}", "", TARD),
    (r"^(?:la page )?Personnel\b", "Personnel", "une fois par semaine", TARD),
    (r"^Match de ligue : (?:box|aperçu)", None, None, None),  # la même demande est dite ailleurs, avec le nom du match
]


def clair(texte, prio="🟧"):
    """(page, pourquoi, quand) ; None : demande déjà dite ailleurs."""
    t = re.sub(r"^\s*(?:🟥|🟧|🟩)?\s*(?:exporte(?:r)? )?", "", str(texte)).strip()
    for motif, page, pourquoi, quand in REGLES:
        m = re.search(motif, t)
        if m:
            if page is None:
                return None
            dit = lambda x: x(m) if callable(x) else x  # noqa: E731
            return dit(page), dit(pourquoi) or _ancien(t), dit(quand)
    ecran, raison, quand = fc.export(prio, t)
    return ecran, _ancien(raison) or re.sub(r"\s*—?\s*(?:export|données) de [\d,.]+ h\b", "", raison), quand


def liste(lignes) -> list:
    """[(page, pourquoi, quand)] depuis [(priorité, phrase)] : une ligne par page, ce qui sert au plan d'abord, le Marché en dernier (il se refait
    juste avant le « fait »)."""
    vus = {}
    for prio, texte in lignes:
        x = clair(texte, prio)
        if x is None:
            continue
        ancien = vus.get(x[0])
        if ancien is None or (ancien[2] == TARD and x[2] != TARD) or len(x[1]) > len(ancien[1]) and ancien[2] == x[2]:
            vus[x[0]] = x
    return sorted(vus.values(), key=lambda x: (x[2] == TARD, x[0].startswith("Marché")))

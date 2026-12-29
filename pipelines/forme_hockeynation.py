"""Le que-faire Hockey Nation rangé dans la forme commune à tous les jeux (29/12, « TOUS les que faire doivent être sous la même forme »).

aujourdhui_hockeynation.que_faire_du_jour calcule et écrit ses blocs ; ce fichier les range dans les sept parties de forme_commune.
Une ligne ou un titre inconnu part dans les notes : rien ne disparaît. Test : python -I pipelines/test_forme_hockeynation.py
"""
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forme_commune as fc  # noqa: E402

# titre « ### … » du jeu -> partie commune ; le premier qui convient gagne, sinon « À faire »
PARTIES = ((r"offres? refus|coachs?\b|agents? libres|prolongation|recruteurs?|échanges demandés|cible", fc.DECIDER),
           (r"\bsur \d+ jours|derniers matchs", fc.MATCHS), (r"trio|paire|mesur|jug", fc.ETUDE))


def blocs(texte: str) -> list:
    """[(niveau, titre, lignes)] : le texte découpé à ses titres ## et ###."""
    res = [(0, "", [])]
    for l in texte.splitlines():
        m = re.match(r"^(##+) (.+)$", l)
        if m:
            res.append((len(m.group(1)), m.group(2).strip(), []))
        else:
            res[-1][2].append(l)
    return res


def _propre(lignes) -> list:
    """Sans vide au début ni à la fin."""
    t = "\n".join(lignes).strip("\n")
    return t.split("\n") if t else []


def _urgence(titre, maintenant) -> str:
    """🟥 si l'heure limite du titre (« — avant 30/12 00:15 » ou « — avant 18:45 ») tombe dans les 24 h."""
    m = re.search(r"avant (?:(\d{2})/(\d{2}) )?(\d{2}):(\d{2})", titre)
    if not m:
        return "🟧 IMPORTANT"
    j, mo, h, mi = m.groups()
    d = maintenant.replace(hour=int(h), minute=int(mi), second=0, microsecond=0)
    if j:
        d = d.replace(day=1, month=int(mo)) + dt.timedelta(days=int(j) - 1)
        if d < maintenant - dt.timedelta(days=60):  # janvier vu de décembre
            d = d.replace(year=d.year + 1)
    return "🟥 URGENT" if d - maintenant <= dt.timedelta(hours=24) else "🟧 IMPORTANT"


def ranger(texte: str, maintenant) -> dict:
    p = {"jeu": "Hockey Nation", "maintenant": maintenant, "qui": None, "alertes": [], "exports": [], "faire": [], "decider": [], "matchs": [],
         "demain": [], "etude": [], "rien": [], "notes": [], "details": {}}
    detail = lambda partie, titre, lignes: p["details"].setdefault(partie, []).extend([f"### {titre}", "", *lignes, ""])  # noqa: E731

    def libre(lignes):
        """Lignes hors titre : une par sujet, reconnue à son premier mot."""
        for l in lignes:
            s = l.strip()
            if not s or s == "---" or s.startswith("# Que faire") or s == "Exports à faire : aucun" or s.startswith("Décisions : à toi de dire oui"):
                continue
            if s.startswith("Jour de saison"):
                p["qui"] = s.rstrip(".")
            elif s.startswith(("🟥", "⚠")):
                p["alertes"].append(s)
            elif s.startswith("- "):
                cat = "Finances" if "plafond salarial" in s else "Entraînement" if s.lower().startswith("- coach") else "Transferts"
                (p["rien"] if re.search(r"\baucun(?:e)? (?:meilleur|renfort)", s) else p["decider"]).append((cat, s[2:]))
            elif s.startswith("En trop en PRO"):
                p["decider"].append(("Composition", s))
            elif s.startswith("Matchs : "):
                p["matchs"].append(s[9:])
            elif s.startswith("News : "):
                p["matchs"].append(s)
            elif s.startswith("Finances : "):
                (p["rien"] if "rien à faire" in s else p["faire"]).append(
                    ("Finances", s[11:].replace(" — rien à faire", "")) if "rien à faire" in s else ("🟥 URGENT", "Finances", s[11:]))
            elif s.startswith("Prochain match : "):
                for m in s[17:].split(" ; "):
                    q = re.search(r"\d{2}/\d{2} \d{2}:\d{2}", m)
                    p["demain"].append((q.group(0) if q else "date inconnue", re.sub(r"\s*\d{2}/\d{2} \d{2}:\d{2}", "", m)))
            elif s.startswith("À exporter pour demain : "):
                p["demain"].append(("exports de demain", s[25:]))
            elif s.startswith("Entraînement ") and "rien à changer" in s:
                p["rien"].append(("Entraînement", s[13:]))
            elif s.startswith("Entraînement "):
                p["faire"].append(("🟩 SUIVI", "Entraînement", s))
            elif s.startswith("En mission, rien à placer"):
                p["rien"].append(("Académie/Draft", "scouts " + s[0].lower() + s[1:]))
            elif s.startswith("Scouts"):
                p["faire"].append(("🟧 IMPORTANT", "Académie/Draft", s))
            elif s == "Rien à saisir.":
                pass
            else:
                p["notes"].append(s)

    saisie = False
    for niveau, titre, lignes in blocs(texte):
        lignes = _propre(lignes)
        if niveau == 2 and titre == "Exports à faire":
            tableau = [re.split(r"\s*\|\s*", l.strip().strip("|").strip()) for l in lignes if l.startswith("|") and not re.match(r"^\|[-| ]+\|$", l)]
            p["exports"] = [(c[0], c[1] + (f" (dernier relevé {c[3]})" if len(c) > 3 and c[3] != "—" else ""), c[2]) for c in tableau[1:]]
            libre([l for l in lignes if not l.startswith("|")])
        elif niveau <= 2:
            saisie = niveau == 2 and titre.startswith("À saisir")
            libre(lignes)
        else:
            coupe = next((i for i, l in enumerate(lignes) if l.strip() == "---"), None)  # les lignes d'après le trait ne sont pas du bloc
            suite = lignes[coupe:] if coupe is not None else []
            lignes = _propre(lignes[:coupe]) if coupe is not None else lignes
            tableaux = [l for l in lignes if l.startswith("|")]
            textes = [l for l in lignes if l.strip() and not l.startswith("|")]
            partie = next((q for motif, q in PARTIES if re.search(motif, titre, re.I)), None)
            if "échange L3/L4" in titre and not any("pas encore saisi" in l for l in lignes):  # saisi : il ne reste qu'à le mesurer
                partie = fc.ETUDE
            if saisie and partie is None:
                # sous un tableau, une ligne reconnue (entraînement conforme, scouts en mission) n'est pas du bloc
                hors = [l for l in textes if re.match(r"(Entraînement \w+ : |Entraînement .*: on attend|En mission, )", l)]
                textes = [l for l in textes if l not in hors]
                premier = textes[0] if textes else ""
                cat = "Entraînement" if titre.startswith(("Entraînement", "Ordre de choix")) else "Académie/Draft" if titre.startswith("Scouts") else "Composition"
                if premier.startswith("Rien à changer"):
                    p["rien"].append((cat, f"{titre} : {premier}"))
                else:
                    n = max(0, len(tableaux) - 2)
                    quoi = premier or (f"{n} ligne{'s' if n > 1 else ''} à recopier, tableau dessous" if n else "voir le détail")
                    p["faire"].append((_urgence(titre, maintenant), cat, re.sub("^(🟥|🟧|🟩) ", "", quoi) + " (Huaraz Lamas)" if "échange L3/L4" in titre else f"{titre} : {quoi}"))
                if tableaux or len(textes) > 1:
                    detail(fc.FAIRE, titre, _propre([l for l in lignes if l not in hors and l != premier]))
                libre(hors + suite)
            else:
                partie = partie or fc.FAIRE
                fin = [l for l in textes if re.match(r"(En trop en PRO|Prochain match|À exporter pour demain|Détail|Finances|Fiche de saison|Matchs|News)\b", l)]
                detail(partie, titre, _propre([l for l in lignes if l not in fin]))
                libre(fin + suite)
    p["faire"].sort(key=lambda l: fc.RANG.get(l[0][:1], 3))
    return p


def rendre(texte: str, maintenant) -> str:
    """Le que-faire dans la forme commune ; un texte sans aucun bloc connu (base muette) revient tel quel."""
    return fc.rendre(ranger(texte, maintenant)) if "## " in texte else texte + "\n"


def exports_seuls(texte: str, maintenant) -> str:
    return fc.rendre_exports(ranger(texte, maintenant))

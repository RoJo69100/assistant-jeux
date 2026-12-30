"""Le que-faire Hockey Nation rangé dans la forme commune à tous les jeux (29/12, « TOUS les que faire doivent être sous la même forme »).

aujourdhui_hockeynation.que_faire_du_jour calcule et écrit ses blocs ; ce fichier les range dans les parties de forme_commune.
30/12 (« épuré et simple à lire ») : explications, offres refusées et chiffres de chaque match vont sous le trait du fichier du jour.
Une ligne ou un titre inconnu reste affiché : rien ne disparaît. Test : python -I pipelines/test_forme_hockeynation.py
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
    m = re.search(r"avant (?:le )?(?:(\d{2})/(\d{2}) )?(\d{2}):(\d{2})", titre)
    if not m:
        return "🟧 IMPORTANT"
    j, mo, h, mi = m.groups()
    d = maintenant.replace(hour=int(h), minute=int(mi), second=0, microsecond=0)
    if j:
        d = d.replace(day=1, month=int(mo)) + dt.timedelta(days=int(j) - 1)
        if d < maintenant - dt.timedelta(days=60):  # janvier vu de décembre
            d = d.replace(year=d.year + 1)
    return "🟥 URGENT" if d - maintenant <= dt.timedelta(hours=24) else "🟧 IMPORTANT"


def matchs_en_bref(tableau) -> list:
    """« Match | Adversaire | Résultat | Tirs | Lecture » réduit à trois colonnes : la raison en quelques mots, les chiffres au détail."""
    cases = [[c.strip() for c in l.strip().strip("|").split("|")] for l in tableau]
    if len(cases) < 3 or cases[0][:3] != ["Match", "Adversaire", "Résultat"] or len(cases[0]) != 5:
        return []
    return ["| Quand | Match | Pourquoi |", "|---|---|---|"] + [
        f"| {q[:5]} | {adv} : {res.lower()} | {lecture.split(' : ')[0]} (tirs {tirs.replace(' ', '')}) |" for q, adv, res, tirs, lecture in cases[2:]]


def cases_en_bref(lignes) -> list:
    """Tableau « Case | Sort | Entre | Gain » : la même explication sur toutes les lignes n'est pas répétée (elle est dans la ligne d'action)."""
    tab = [l for l in lignes if l.startswith("|")]
    cases = [[c.strip() for c in l.strip().strip("|").split("|")] for l in tab]
    if cases and cases[0][:3] == ["Ordre", "Joueur", "Compétence"]:  # ordre de choix : les joueurs sans compétence ouverte, en une ligne
        fin = [c[1] for c in cases if c[0] == "fin de liste"]
        garde = [l for l in lignes if not re.match(r"\| *fin de liste *\|", l)]
        return garde + ["", f"Puis en fin de liste, dans n'importe quel ordre : {', '.join(fin)}."] if fin else lignes
    if len(cases) < 4 or cases[0] != ["Case", "Sort", "Entre", "Gain"] or len({c[-1] for c in cases[2:]}) != 1:
        return lignes
    court = iter(["| " + " | ".join(c[:-1]) + " |" if i != 1 else "|---|---|---|" for i, c in enumerate(cases)])
    return [next(court) if l.startswith("|") else l for l in lignes]


def echanges_en_bref(lignes) -> list:
    """Échanges demandés : le tableau sans la colonne des chances, puis seulement ce qui ferait changer d'avis sur le choix demandé, ceux à ne
    jamais donner et la page qui manque. Le pour, le contre et les listes complètes sont au détail du jour."""
    tab = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lignes if l.startswith("|")]
    if tab and tab[0][-1].startswith("Chances"):
        tab = [["Joueur", "Ils demandent", *c[2:-1]] if i == 0 else c[:-1] for i, c in enumerate(tab)]
    garde = [l for l in lignes if re.match(r"(Pour donner ton |À ne jamais donner |Sans )", l) or re.search(r"\bexporte\b|base non lue|aucun", l, re.I) and not l.startswith("|")]
    return ["| " + " | ".join(c) + " |" if i != 1 else "|" + "---|" * len(c) for i, c in enumerate(tab)] + [
        y for l in dict.fromkeys(garde) if not l.startswith("Comparé en partie") for y in ("", l)]


def _echange(textes, titre, maintenant) -> tuple:
    """L'échange de trios pas encore saisi, en une ligne : quoi, avant quand, les liens."""
    quoi = re.sub(r"^(?:🟥|🟧|🟩) ", "", textes[0])
    quand = " ".join(l for l in textes[1:])
    m = re.match(r"(?:Échange L3/L4 décidé le \S+, pas encore saisi : )?(.+?\.)( .*)?$", quoi)
    corps, liens = (m[1], (m[2] or "").strip()) if m else (quoi, "")
    return _urgence(quand, maintenant), "Composition", f"{titre.split(' : ')[0]} : {corps} {quand} {liens}".strip()


def ranger(texte: str, maintenant) -> dict:
    p = {"jeu": "Hockey Nation", "maintenant": maintenant, "alertes": [], "exports": [], "faire": [], "decider": [], "matchs": [],
         "demain": [], "etude": [], "rien": [], "notes": [], "cache": [], "details": {}}
    detail = lambda partie, titre, lignes: p["details"].setdefault(partie, []).extend([f"**{titre}**", "", *lignes, ""])  # noqa: E731
    cacher = lambda titre, lignes: p["cache"].extend(["", f"### {titre}", "", *lignes])  # noqa: E731

    def libre(lignes):
        """Lignes hors titre : une par sujet, reconnue à son premier mot."""
        for l in lignes:
            s = l.strip()
            if not s or s == "---" or s.startswith("# Que faire") or s == "Exports à faire : aucun" or s.startswith("Décisions : à toi de dire oui"):
                continue
            if s.startswith("Jour de saison"):
                p["cache"].append(s)
            elif s.startswith(("🟥", "⚠")):
                p["alertes"].append(s)
            elif s.startswith("- "):
                cat = "Finances" if "plafond salarial" in s else "Entraînement" if s.lower().startswith("- coach") else "Transferts"
                (p["rien"] if re.search(r"\baucun(?:e)? (?:meilleur|renfort)", s) else p["decider"]).append((cat, s[2:]))
            elif s.startswith("En trop en PRO"):
                p["decider"].append(("Composition", s))
            elif s.startswith("Matchs : "):
                (p["cache"] if s.startswith("Matchs : rien à signaler") else p["matchs"]).append(s[9:])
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
                p["cache"].append(s)
            elif s.startswith("Entraînement ") and "rien à changer" in s:
                p["rien"].append(("Entraînement", s[13:]))
            elif s.startswith("Entraînement "):
                p["rien" if "on attend" in s else "faire"].append(("Entraînement", s[13:]) if "on attend" in s else ("🟩 SUIVI", "Entraînement", s))
            elif s.startswith("En mission, rien à placer"):
                p["rien"].append(("Académie/Draft", "scouts " + s[0].lower() + s[1:]))
            elif s.startswith("Scouts"):
                p["faire"].append(("🟧 IMPORTANT", "Académie/Draft", s))
            elif s.startswith("Tes choix de draft"):
                p["cache"].append(s)
            elif s == "Rien à saisir.":
                pass
            else:
                p["notes"].append(s)

    saisie, refus = False, []
    a_refuse = lambda nom: any(nom == r or nom == r.split()[-1] for r in refus)  # noqa: E731

    def attente(quoi, noms):
        """30/12 : une offre refusée n'est plus « faite », même si la page des offres date d'avant la réponse."""
        reste, partis = [n for n in noms if not a_refuse(n)], [n for n in noms if a_refuse(n)]
        if reste:
            p["demain"].append(("réponses attendues", f"{quoi} {', '.join(reste)}"))
        if partis:
            p["demain"].append((quoi, f"{', '.join(partis)} {'ont' if len(partis) > 1 else 'a'} refusé : je te donne les suivants dès que la page est exportée"))
        return reste, partis

    for niveau, titre, lignes in blocs(texte):
        lignes = _propre(lignes)
        if niveau == 2 and titre == "Exports à faire":
            tableau = [re.split(r"\s*\|\s*", l.strip().strip("|").strip()) for l in lignes if l.startswith("|") and not re.match(r"^\|[-| ]+\|$", l)]
            p["exports"] = [(c[0], c[1], c[2]) for c in tableau[1:]]
            p["cache"] += [f"{c[0]} : dernier relevé {c[3]}" for c in tableau[1:] if len(c) > 3 and c[3] != "—"]
            libre([l for l in lignes if not l.startswith("|")])
        elif niveau <= 2:
            saisie = niveau == 2 and titre.startswith("À saisir")
            libre(lignes)
        elif titre.startswith("Offres refusées"):
            fin = [l for l in lignes if l.strip() and not l.startswith("|")]
            cacher(titre, [l for l in lignes if l not in fin])
            refus += [l.split("|")[1].strip() for l in lignes if l.startswith("|")][2:]
            libre(fin)
        elif titre.startswith("Recruteurs") and any(l.startswith("On garde") for l in lignes):
            p["rien"].append(("Recruteurs", " ".join(l for l in lignes if l.strip())))
        elif titre.startswith("Coachs"):
            tab = [l for l in lignes if l.startswith("|")]
            faites = [l for l in tab[2:] if l.rstrip(" |").endswith("offre faite")]
            if faites:
                cacher(titre, tab)
                attente("coachs", [l.split("|")[2].strip() for l in faites])
            if len(faites) < len(tab) - 2:
                detail(fc.DECIDER, titre, [l for l in tab if l not in faites])
            libre([l for l in lignes if not l.startswith("|")])
        elif titre.startswith("Agents libres") and (tab := [l for l in lignes if l.startswith("|")][2:]) and all(re.match(r"\| *faite *\|", l) for l in tab):
            cacher(titre, lignes)
            if not attente("agents libres", [l.split("|")[2].strip() for l in tab])[1]:  # un refus : la marge « si tout signe » ne vaut plus
                p["demain"] += [("si tout signe", l[16:].strip()) for l in lignes if l.startswith("Si tout signe : ")]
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
                constat = [l for l in textes if l.startswith("Constat de départ")]
                if constat:
                    cacher(titre, constat)
                lignes, textes = [l for l in lignes if l not in constat], [l for l in textes if l not in constat]
                premier = textes[0] if textes else ""
                cat = "Entraînement" if titre.startswith(("Entraînement", "Ordre de choix")) else "Académie/Draft" if titre.startswith("Scouts") else "Composition"
                if "échange L3/L4" in titre and textes:
                    p["faire"].append(_echange(textes, titre, maintenant))
                    libre(hors + suite)
                    continue
                if premier.startswith("Rien à changer") or "je la génère" in premier:  # la fiche s'écrit toute seule : rien à faire pour lui
                    p["rien"].append((cat, f"{titre} : {premier}"))
                else:
                    n = max(0, len(tableaux) - 2)
                    quoi = premier or (f"{n} ligne{'s' if n > 1 else ''} à recopier, tableau dessous" if n else "voir le détail")
                    dit = quoi if quoi.startswith(f"{titre} : ") else f"{titre} : {quoi}"
                    p["faire"].append((_urgence(titre, maintenant), cat, re.sub(r"\b(\d+) case\(s\)", lambda m: f"{m[1]} case{'s' if int(m[1]) > 1 else ''}", dit)))
                if tableaux or len(textes) > 1:
                    detail(fc.FAIRE, titre, cases_en_bref(_propre([l for l in lignes if l not in hors and l != premier])))
                libre(hors + suite)
            else:
                partie = partie or fc.FAIRE
                fin = [l for l in textes if re.match(r"(Tes choix de draft|En trop en PRO|Prochain match|À exporter pour demain|Détail|Finances|Fiche de saison|Matchs|News)\b", l)]
                corps = _propre([l for l in lignes if l not in fin])
                if partie == fc.MATCHS and (court := matchs_en_bref(tableaux)):
                    cacher(titre, corps)
                    corps = court
                elif titre.startswith("Échanges demandés") and tableaux:  # sans tableau : la page à exporter ou la lecture manquée, telle quelle
                    cacher(titre, corps)
                    corps = _propre(echanges_en_bref(corps))
                detail(partie, titre, corps)
                libre(fin + suite)
    p["faire"].sort(key=lambda l: fc.RANG.get(l[0][:1], 3))
    if refus and not any(str(d).startswith("**Coachs") for d in p["details"].get(fc.DECIDER, ())):  # rien de neuf à proposer plus bas
        qui = ", ".join(r.split()[-1] for r in refus)
        p["alertes"] = [re.sub(r"\d+ offre\(s\) refusée\(s\) : nouvelles propositions plus bas, rien n'est pris\.",
                               f"{len(refus)} offre{'s' if len(refus) > 1 else ''} refusée{'s' if len(refus) > 1 else ''} : {qui}.", a) for a in p["alertes"]]
    return p


def rendre(texte: str, maintenant) -> str:
    """Le que-faire dans la forme commune ; un texte sans aucun bloc connu (base muette) revient tel quel."""
    return fc.rendre(ranger(texte, maintenant)) if "## " in texte else texte + "\n"


def fichier(texte: str, maintenant) -> str:
    """Le fichier du jour : ce qui s'affiche, puis le détail sous le trait."""
    if "## " not in texte:
        return texte + "\n"
    reste = fc.details(ranger(texte, maintenant))
    return rendre(texte, maintenant) + (fc.SEPARATION + reste if reste else "")


def exports_seuls(texte: str, maintenant) -> str:
    return fc.rendre_exports(ranger(texte, maintenant))

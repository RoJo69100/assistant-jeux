"""Le que-faire Hockey Nation rangé dans la forme commune à tous les jeux (29/12, « TOUS les que faire doivent être sous la même forme »).

aujourdhui_hockeynation.que_faire_du_jour calcule et écrit ses blocs ; ce fichier les range dans les parties de forme_commune.
30/12 (« très très long ») : une ligne par action. Les tableaux (cases, ordres d'entraînement, scouts, coachs, prolongations, échanges, 7 derniers jours) vont
sous le trait du fichier du jour, ou dans la grande fiche quand rendre() reçoit son lien. Un titre inconnu reste affiché : rien ne disparaît. Test : python -I pipelines/test_forme_hockeynation.py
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


def cellules(lignes) -> list:
    """Tableau Markdown -> [[cellules]] avec son en-tête, sans la ligne de tirets."""
    return [[c.strip() for c in l.strip().strip("|").split("|")] for l in lignes if l.startswith("|") and not re.fullmatch(r"\|[-:| ]+\|", l.strip())]


def huaraz_en_bref(titre, tableau) -> str:
    """« Huaraz Lamas : 3 V, 3 D sur 7 jours » et son tableau (Match, Adversaire, Résultat, Tirs, Lecture) en une phrase : le bilan, puis le dernier match."""
    m, rangs = re.match(r"(.+?) : (\d+) V, (\d+) D sur (\d+) jours$", titre), cellules(tableau)
    if not m or len(rangs) < 2 or len(rangs[0]) != 5:
        return ""
    dit = lambda n, mot: f"{n} {mot}{'s' if int(n) > 1 else ''}"  # noqa: E731
    quand, adv, res, tirs, lecture = rangs[-1]
    cause = lecture.split(" : ")[0].split(" ", 1)[1:]  # « gagné par le gardien » : « victoire 2-0, gagnée par le gardien »
    fin = (f", {'gagnée' if res.startswith('Victoire') else 'perdue'} {cause[0]}" if cause and lecture.startswith(("gagné", "perdu")) else "") + (f" (tirs {tirs.replace(' ', '')})" if tirs != "—" else "")
    return f"{m[1]} : {dit(m[2], 'victoire')}, {dit(m[3], 'défaite')} en {m[4]} jours. Dernier match connu, le {quand[:5]} contre {adv} : {res[:1].lower()}{res[1:]}{fin}"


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


def _jour_dit(titre, maintenant) -> str:
    """« X contre Y, 17:00 — avant 16:00 » -> « aujourd'hui 17:00 » ; « 31/12 17:00 » -> « demain 17:00 » ; plus loin : la date telle quelle."""
    m = re.search(r", (?:(\d{2}/\d{2}) )?(\d{2}:\d{2})(?: —|$)", titre)
    if not m:
        return ""
    demain = f"{maintenant + dt.timedelta(days=1):%d/%m}"
    return ("aujourd'hui" if m[1] in (None, f"{maintenant:%d/%m}") else "demain" if m[1] == demain else m[1]) + f" {m[2]}"


def composition(titre, premier, tableaux, maintenant, ou) -> tuple:
    """(priorité ou None, phrase) d'un match à préparer. None : rien à montrer (match lointain, composition déjà bonne)."""
    page = re.search(r"\[[^\]]*\]\((http[^)]+)\)", premier)
    lien = f" ([la composition]({page[1]}))" if page else ""
    match, quand = re.sub(r", (?:\d{2}/\d{2} )?\d{2}:\d{2}(?: —.*)?$", "", titre), _jour_dit(titre, maintenant)
    proche = quand.startswith(("aujourd'hui", "demain"))
    if premier.startswith("Rien à changer aujourd'hui"):  # recalculée plus tard, ou déjà saisie d'après l'utilisateur
        dit = re.sub(r"^Rien à changer aujourd'hui : | ?Fiche : \[[^\]]*\]\([^)]*\)", "", premier).strip().rstrip(".")
        return None, f"{match}, {quand} : rien à saisir aujourd'hui, {dit}"
    if premier.startswith("Rien à changer"):  # 30/12 : « c'est comme si tu n'avais rien fait pour Huaraz Lamas » : ça se dit
        return None, f"{match}, {quand} : ta composition est déjà la bonne, rien à saisir{lien}"
    if "je la génère" in premier:
        return ("🟩 SUIVI" if proche else None), f"{match}, {quand} : composition pas encore calculée, je te la donne au prochain passage"
    n = re.search(r"(\d+) case\(s\) à changer", premier)
    n = int(n[1]) if n else max(0, len(tableaux) - 2)
    if re.search(r"\b0 case", premier):  # 31/12 (« toutes les choses rien à changer ne sert à rien ») : rien à faire, rien d'affiché
        return None, f"{match}, {quand} : rien à saisir"
    if n:
        return _urgence(titre, maintenant), f"{titre} : {n} case{'s' if n > 1 else ''} à changer" + (f", dans {ou}" if ou == "la fiche" else f" : [la composition]({page[1]})" if page else f", dans {ou}")
    dit = re.sub(r"\s*\[[^\]]*\]\([^)]*\)( · fiche)?", "", premier)
    return _urgence(titre, maintenant), f"{titre} : {dit or 'voir le détail'}{lien}"


def ranger(texte: str, maintenant, lien=None) -> dict:
    """lien : adresse de la grande fiche du jour ; absent, les lignes renvoient au détail."""
    p = {"jeu": "Hockey Nation", "maintenant": maintenant, "alertes": [], "exports": [], "faire": [], "decider": [], "matchs": [],
         "demain": [], "etude": [], "rien": [], "notes": [], "cache": [], "details": {}}
    page = re.search(r"^Détail : \[[^\]]*\]\((http[^)]+)\)", texte, re.M)
    ou = "la fiche" if lien else f"le [détail]({page[1]})" if page else "le détail"
    if lien:
        p["lien"] = lien
    detail = lambda partie, titre, lignes: p["details"].setdefault(partie, []).extend([f"**{titre}**", "", *lignes, ""])  # noqa: E731
    cacher = lambda titre, lignes: p["cache"].extend(["", f"### {titre}", "", *lignes])  # noqa: E731

    def libre(lignes):
        """Lignes hors titre : une par sujet, reconnue à son premier mot."""
        for l in lignes:
            s = l.strip()
            if not s or s == "---" or s.startswith("# Que faire") or s == "Exports à faire : aucun" or s.startswith("Décisions : à toi de dire oui"):
                continue
            if s.startswith(("Jour de saison", "Calendrier du jeu : ", "À exporter pour demain : ", "Tes choix de draft", "Scouts — vide")):
                p["cache"].append(s)
            elif s.startswith(("🟥", "⚠")):
                p["alertes"].append(s)
            elif s.startswith("- Bouge "):
                p["faire"].append(("🟧 IMPORTANT", "Composition", s[2:]))
            elif re.match(r"- .+ reste en (?:PRO|FRM|U21|U17) : ", s):
                p["faire"].append(("🟩 SUIVI", "Composition", s[2:]))
            elif s.startswith("- Contre-offre "):
                p["decider"].append(("Prolongations", s[2:]))
            elif s.startswith("- "):
                cat = "Finances" if "plafond salarial" in s else "Entraînement" if s.lower().startswith("- coach") else "Transferts"
                muet = re.search(r"\baucun(?:e)? (?:meilleur|renfort)|: non regardé, ", s)  # non regardé : la page est déjà dans les exports
                (p["rien"] if muet else p["decider"]).append((cat, s[2:]))
            elif s.startswith("En trop en PRO"):
                p["decider"].append(("Composition", s))
            elif s.startswith("Restent en PRO sans jouer"):
                p["cache"].append(s)
            elif s.startswith("Matchs : "):
                p["cache"].append(s)
            elif s.startswith("Joué : "):
                p["matchs"].append(s[7:])
            elif s.startswith("Match : "):
                p["faire"].append(("🟩 SUIVI", "Composition", s[8:]))
            elif s.startswith(("News : ", "Refus reçus : ")):
                (p["cache"] if s.endswith(("rien depuis hier", "sans effet sur le plan")) else p["matchs"]).append(s)
            elif s.startswith("Finances : "):
                (p["rien"] if "rien à faire" in s else p["faire"]).append(
                    ("Finances", s[11:].replace(" — rien à faire", "")) if "rien à faire" in s else ("🟥 URGENT", "Finances", s[11:]))
            elif s.startswith("Prochain match : "):
                for m in s[17:].split(" ; "):
                    q = re.search(r"\d{2}/\d{2} \d{2}:\d{2}", m)
                    p["demain"].append((q.group(0) if q else "date inconnue", re.sub(r"\s*\d{2}/\d{2} \d{2}:\d{2}", "", m)))
            elif m := re.match(r"Entraînement (\w+) : rien à changer \(relevé du jeu le (\d{2}/\d{2})", s):  # 30/12 : « U17, tu t'es oublié ? »
                p["faire"].append(("🟩 SUIVI", "Entraînement", f"{m[1]} : ordre inchangé, déjà saisi le {m[2]}"))
            elif s.startswith("Entraînement "):
                p["faire"].append(("🟩 SUIVI", "Entraînement", s[13:]))
            elif s.startswith("En mission, rien à placer"):
                p["faire"].append(("🟩 SUIVI", "Scouting", s))  # 01/01 : les scouts restent visibles, même en mission
            elif s.startswith("Scouts"):
                p["faire"].append(("🟧 IMPORTANT", "Scouting", s))
            elif s != "Rien à saisir.":
                p["notes"].append(s)

    def entrainement(titre, lignes, textes):
        eq, n = titre.split(" (")[0], next((t for t in textes if re.match(r"\d+ cases? à changer$", t)), None)
        p["faire"].append(("🟧 IMPORTANT", "Entraînement", f"{eq} : {n or 'à ressaisir en entier'}, dans {ou}"))
        cacher(titre, _propre([l for l in lignes if l != n]))

    def scouts(titre, lignes):
        """Une seule liste : le tableau est au détail (ou dans la fiche), un scout libre a sa cible ici."""
        rangs = [dict(zip(c, x)) for t in [cellules(lignes)] if t for c in t[:1] for x in t[1:]]
        libres = [x for x in rangs if re.match(r"n° \d+", x.get("À placer", ""))]
        if libres:
            p["faire"].append(("🟧 IMPORTANT", "Scouting", " ; ".join(f"{'Place ' if i == 0 else ''}{x['Scout']} sur {x['À placer']}" + (f" ({x['Poste']})" if x.get("Poste") else "")
                                                                             for i, x in enumerate(libres))))
        if rangs:
            cacher(titre, [l for l in lignes if l.startswith("|") or not l.startswith("En mission")])
        else:
            libre(lignes)

    saisie, refus = False, []
    a_refuse = lambda nom: any(nom == r or nom == r.split()[-1] for r in refus)  # noqa: E731

    def coachs(titre, lignes):
        cacher(titre, [l for l in lignes if l.startswith("|")])
        attend = []
        for x in (dict(zip(t[0], c)) for t in [cellules(lignes)] if t for c in t[1:]):
            if not str(x.get("État")).startswith("offre faite"):
                p["decider"].append(("Coachs", f"{x.get('Poste')} : prends {x.get('Prendre')} ({x.get('Âge')} ans) à la place de {x.get('À la place de')}, gain {x.get('Gain')}"
                                     + "".join(f", {m}" for m in str(x.get('État')).split(" · ")[1:])))
            elif not a_refuse(x.get("Prendre", "")):  # 30/12 : un refus est dit avec les News, et la page à exporter
                attend.append(x["Prendre"])
        if attend:
            p["demain"].append(("réponses attendues", f"coachs {', '.join(attend)}"))
        libre([l for l in lignes if not l.startswith("|")])

    def agents(titre, lignes):
        cacher(titre, lignes)
        rangs = [c for t in [cellules(lignes)] for c in t[1:] if len(c) == 3]
        for etat, joueur, montant in rangs:
            if etat == "à offrir":
                p["decider"].append(("Transferts", f"Fais une offre à {joueur} : {montant}"))
        attend = [c[1] for c in rangs if c[0] == "faite" and not a_refuse(c[1])]
        if attend:
            p["demain"].append(("réponses attendues", f"agents libres {', '.join(attend)}"))
        if rangs and all(c[0] == "faite" for c in rangs) and len(attend) == len(rangs):  # un refus : la marge « si tout signe » ne vaut plus
            p["demain"] += [("si tout signe", l[16:].strip()) for l in lignes if l.startswith("Si tout signe : ")]

    def trios(titre, lignes, textes):
        """30/12 (utilisateur : « rien compris pour l'analyse L3/L4 ») : annulé ou déjà jugé, rien ici ; en cours, une phrase sans code."""
        if any("pas encore saisi" in l for l in textes):
            p["faire"].append(_echange([l for l in textes if not l.startswith("Constat de départ")], titre, maintenant))
        else:
            for l in textes:
                if m := re.match(r"Échange L3/L4 décidé le (\S+?),? .*?(\d+ matchs? (?:sur \d+|joués))", l):
                    p["etude"].append(f"{titre.split(' : ')[0]} : les joueurs de la 3e et de la 4e ligne ont échangé leur place le {m[1]} ; {m[2]}"
                                      + (" joués avant de dire si c'est mieux" if " sur " in m[2] else ""))
                elif l.startswith("**Verdict"):
                    p["etude"].append(f"{titre.split(' : ')[0]}, 3e et 4e lignes échangées : {l.replace('**', '').replace('Verdict : ', '')}")
        cacher(titre, lignes)

    for niveau, titre, lignes in blocs(texte):
        lignes = _propre(lignes)
        coupe = next((i for i, l in enumerate(lignes) if l.strip() == "---"), None) if niveau > 2 else None  # les lignes d'après le trait ne sont pas du bloc
        suite = lignes[coupe:] if coupe is not None else []
        lignes = _propre(lignes[:coupe]) if coupe is not None else lignes
        if niveau > 2:  # sous un tableau, une ligne reconnue n'est pas du bloc
            hors = [l for l in lignes if re.match(r"(Entraînement \w+ : |Entraînement .*: on attend|En mission, |Tes choix de draft|En trop en PRO|Restent en PRO|Prochain match|À exporter pour demain|"
                                                  r"Détail|Finances|Fiche de saison|Matchs|News|Joué|Match|Refus reçus)\b", l)]
            lignes, suite = _propre([l for l in lignes if l not in hors]), hors + suite
        tableaux, textes = [l for l in lignes if l.startswith("|")], [l for l in lignes if l.strip() and not l.startswith("|")]
        if niveau == 2 and titre == "Exports à faire":
            tableau = cellules(lignes)
            p["exports"] = [(c[0], c[1], c[2]) for c in tableau[1:]]
            p["cache"] += [f"{c[0]} : dernier relevé {c[3]}" for c in tableau[1:] if len(c) > 3 and c[3] != "—"]
            libre(textes)
        elif niveau <= 2:
            saisie = niveau == 2 and titre.startswith("À saisir")
            libre(lignes)
        elif titre.startswith("Offres refusées"):
            cacher(titre, tableaux)
            refus += [c[0] for c in cellules(lignes)[1:]]
            libre(textes)
        elif titre.startswith("Recruteurs"):
            if any(l.startswith("On garde") for l in textes):
                p["rien"].append(("Recruteurs", " ".join(textes)))
            else:
                cacher(titre, lignes)
                p["decider"] += [("Recruteurs", f"{t}" + (f" Qui garder, qui prendre : dans {ou}." if tableaux else "")) for t in textes[:1]]
        elif titre.startswith("Coachs"):
            coachs(titre, lignes)
        elif titre.startswith("Agents libres"):
            agents(titre, lignes)
        elif titre.startswith("Prolongations"):  # 30/12 (utilisateur : « tu n'as pas besoin de me donner les chiffres ») : seule une contre-offre reçue a sa ligne
            cacher(titre, lignes)
        elif titre.startswith("Échanges demandés"):  # 30/12 : une ligne par joueur, tableaux et raisons au détail
            p["decider"] += [("Transferts", l.removeprefix("- ")) for l in textes if l.startswith("- ") or "pas calculé à ce passage" in l]
            if reste := [l for l in lignes if not l.startswith("- ")]:
                cacher(titre, _propre(reste))
        elif "échange L3/L4" in titre:
            trios(titre, lignes, textes)
        elif re.search(r"\bsur \d+ jours", titre) and (dit := huaraz_en_bref(titre, tableaux)):
            p["matchs"].insert(0, dit)
            cacher(titre, lignes)
        elif saisie and titre.startswith(("Entraînement", "Ordre de choix")):
            entrainement(titre, lignes, textes)
        elif saisie and titre.startswith("Scouts"):
            scouts(titre, lignes)
        elif saisie and re.search(r" contre |^(?:PRO|Huaraz Lamas|Islande)\b", titre):
            prio, dit = composition(titre, textes[0] if textes else "", tableaux, maintenant, ou)
            if prio:
                p["faire"].append((prio, "Composition", dit))
            else:
                p["rien"].append(("Composition", dit))
            cacher(titre, lignes)
        else:  # bloc inconnu : affiché en entier
            partie = next((q for motif, q in PARTIES if re.search(motif, titre, re.I)), None) or fc.FAIRE
            detail(partie, titre, lignes)
        libre(suite)
    p["faire"].sort(key=lambda l: fc.RANG.get(l[0][:1], 3))
    return p


def grouper(p) -> dict:
    """Entraînement : une ligne pour les équipes à changer, une pour celles qui ne changent pas, une pour celles sans relevé du jeu."""
    changer, garder, refaire, faire = [], {}, [], []
    for prio, cat, a in p["faire"]:
        if cat == "Entraînement" and (m := re.match(r"Entraînement (\w+) : (\d+ cases?) à changer, dans (.+)$", a)):
            changer.append(m.groups())
        elif cat == "Entraînement" and (m := re.match(r"(\w+) : (ordre inchangé, déjà saisi le .+)$", a)):
            garder.setdefault(m[2], []).append(m[1])
        elif cat == "Entraînement" and (m := re.match(r"Ordre de choix (\w+) : à ressaisir en entier, dans (.+)$", a)):
            refaire.append(m.groups())
        else:
            faire.append((prio, cat, a))
    if changer:
        faire.append(("🟧 IMPORTANT", "Entraînement", f"Cases à changer : {', '.join(f'{n.split()[0]} en {eq}' for eq, n, _ in changer)}, dans {changer[0][2]}"))
    if refaire:
        faire.append(("🟧 IMPORTANT", "Entraînement", f"Ordre de choix à ressaisir en entier en {', '.join(eq for eq, _ in refaire)}, dans {refaire[0][1]}"))
    # 31/12 (utilisateur : « tu fais du bruit pour rien ») : ordre inchangé et « rien à signaler » ne s'affichent plus ; gardés au détail
    cache = list(p["cache"]) + [f"{', '.join(eqs)} : {dit}" for dit, eqs in garder.items()] + [f"{c} : {t}" for c, t in p["rien"]]
    return {**p, "faire": sorted(faire, key=lambda l: fc.RANG.get(l[0][:1], 3)), "rien": [], "sans": fc.CATEGORIES, "cache": cache}


def rendre(texte: str, maintenant, lien=None) -> str:
    """Le que-faire dans la forme commune ; un texte sans aucun bloc connu (base muette) revient tel quel. lien : grande fiche du jour (absent : pas de ligne)."""
    return fc.rendre(grouper(ranger(texte, maintenant, lien))) if "## " in texte else texte + "\n"


def fichier(texte: str, maintenant, lien=None) -> str:
    """Le fichier du jour : ce qui s'affiche, puis le détail sous le trait."""
    if "## " not in texte:
        return texte + "\n"
    reste = fc.details(grouper(ranger(texte, maintenant, lien)))
    return rendre(texte, maintenant, lien) + (fc.SEPARATION + reste if reste else "")


def exports_seuls(texte: str, maintenant, lien=None) -> str:
    return fc.rendre_exports(ranger(texte, maintenant, lien))

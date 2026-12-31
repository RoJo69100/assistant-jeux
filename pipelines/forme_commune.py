"""La forme unique de tous les « que faire ».

30/12 (utilisateur : « le format est dégueulasse, pas lisible ; fais quelque chose de très lisible, épuré et simple à lire ») : un titre court,
des tableaux à deux colonnes, une partie seulement si elle a quelque chose à dire, toujours dans le même ordre. Remplace les sept parties
« vides comprises » du 29/12. Ce qui n'appelle aucune action tient en une ligne ; son explication va sous le trait du fichier (details()).
Chaque jeu calcule, ce fichier affiche.

  rendre({...}) -> texte ; rendre_exports({...}) -> la liste d'exports seule ; details({...}) -> ce qui n'est pas affiché ;
  trier(lignes) -> parties depuis des lignes (priorité, catégorie, action) ; fautes(texte) -> liste.
Test : python -I pipelines/test_forme_commune.py
"""
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heure_paris  # noqa: E402

EXPORTS, FAIRE, DECIDER, MATCHS, DEMAIN, ETUDE = TITRES = (
    "Exports à faire", "À faire", "À décider avec toi", "Derniers matchs", "Ensuite", "Ce que j'apprends")
RIEN = "Rien à signaler"
VIDE = "Rien à saisir aujourd'hui."
ACCORD_DIT = "Rien n'est acheté, vendu ou échangé sans ton accord."
FIN_EXPORTS = "Écris « fait » quand c'est bon : je te donne le plan."
LOGOS = {"BasketVibe": "🏀", "Hockey Nation": "🏒", "Hardwood": "🎓", "Six Zero League": "🤾", "Team Soccer": "⚽", "Tennis Web Manager": "🎾", "FMP": "🥅",
         "Derby Manager": "⚽"}
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")
CATEGORIES = ("Composition", "Tactique", "Entraînement", "Transferts", "Finances", "Analyse")
RANG = {"🟥": 0, "🟧": 1, "🟩": 2}
ACCORD = re.compile(r"avec ton accord|si tu es d['’]accord|c['’]est toi qui (?:achètes|décides)|à toi de dire oui|garder ou non|vendre ou non|pas encore décidable", re.I)
ACCORD_REPETE = re.compile(r"\s*(?:;|—|,|\()?\s*(?:enchère )?seulement avec ton accord(?: écrit)?\)?", re.I)  # dit une fois sous le tableau
SANS_ACTION = re.compile(r"(?:^|: |— )(?:rien\b|aucune? )|\brien d['’]obligatoire\b|: garde (?:ta|la) |\baucun changement\b", re.I)
AVANT = {0: "**avant de décider**", 1: "aujourd'hui", 2: "quand tu peux"}
PLUS_TARD = AVANT[2]
ETUDE_MAX = 3  # lignes de « Ce que j'apprends » ; la suite est écrite sous le trait du fichier
NOMS = {"Académie/Draft": "Jeunes"}
SANS_HEURE = {*AVANT.values(), "pas urgent", "", "—"}  # une vraie échéance (« 20:00 », « jeudi ») s'affiche, ces mots-là non


def cel(t) -> str:
    return str(t).replace("|", "/").replace("\n", " ").strip()


def date_longue(j) -> str:
    """« mercredi 30 décembre » ; le 1er s'écrit « 1er »."""
    return f"{heure_paris.JOURS[j.weekday()]} {'1er' if j.day == 1 else j.day} {MOIS[j.month - 1]}"


def _maj(t) -> str:
    t = str(t).strip()
    return t[:1].upper() + t[1:]


def export(prio, action) -> tuple:
    """« Exporte Finances — Cows : achat déclaré » -> (Finances — Cows, achat déclaré, aujourd'hui)."""
    t = re.sub(r"^\s*exporte(?:r)?\s+(?=\S)", "", str(action), flags=re.I)
    t = re.sub(r"^(?:le |la |les |l['’])(?=\w)", "", t)
    m = re.match(r"(.+?)(?: : | — (?=export de|jamais|sert|fais|échéance))(.+)$", t, re.S)
    ecran, pourquoi = (m.group(1), m.group(2)) if m else (t, "")
    return _maj(ecran), pourquoi, AVANT[RANG.get(str(prio)[:1], 2)]


def trier(lignes) -> dict:
    """Lignes (priorité, catégorie, action) rangées dans les parties ; aucune ne se perd."""
    p = {"exports": [], "faire": [], "decider": [], "matchs": [], "rien": []}
    for prio, cat, action in lignes:
        if cat == "Export":
            p["exports"].append(export(prio, action))
        elif ACCORD.search(action) or cat == "Question" and not str(prio).startswith("🟥"):  # 🟥 Question : une attente d'exports
            p["decider"].append((cat, action))
        elif cat == "Analyse":
            p["matchs"].append(action)
        elif str(prio).startswith("🟩") and SANS_ACTION.search(action):
            p["rien"].append((cat, action))
        else:
            p["faire"].append((prio, cat, action))
    p["faire"].sort(key=lambda l: RANG.get(str(l[0])[:1], 3))  # tris stables
    p["exports"].sort(key=lambda e: list(AVANT.values()).index(e[2]))
    return p


def _titre(p) -> str:
    logo = LOGOS.get(p["jeu"], "")
    return f"## {logo + ' ' if logo else ''}{p['jeu']} · {date_longue(p['maintenant'])}"


def _page(ecran, avant, gras=False) -> str:
    """« **Marché**, toutes les pages » ; une vraie échéance suit."""
    heure, (nom, virgule, reste) = str(avant or "").replace("*", "").strip(), cel(ecran).partition(", ")
    return (f"**{nom}**" if gras else nom) + virgule + reste + ("" if avant in SANS_HEURE or heure in SANS_HEURE else f", avant {heure}")


def _exports(lignes) -> list:
    """Ce qui sert au plan dans un tableau à deux colonnes ; ce qui peut attendre, en une ligne dessous."""
    presse = [l for l in lignes or () if l[2] != PLUS_TARD]
    attend = [l for l in lignes or () if l[2] == PLUS_TARD]
    res = []
    if presse:
        raison = any(str(l[1]).strip(" —") for l in presse)
        res += ["| Page | Pourquoi |", "|---|---|"] if raison else ["| Page |", "|---|"]
        res += [f"| {_page(e, a, gras=True)} |" + (f" {cel(r).strip(' —')} |" if raison else "") for e, r, a in presse]
    if attend:
        res += ([""] if presse else []) + ["Quand tu as le temps : " + " ; ".join(
            _page(e, a) + (f" ({cel(r)})" if str(r).strip(" —") else "") for e, r, a in attend) + "."]
    return res


def _sujets(lignes, titre) -> list:
    """Tableau à deux colonnes : le sujet, puis la phrase. Un carré sur chaque ligne (30/12 : « pourquoi il y a des carrés rouges et plus de
    carrés ? ») : 🟥 à faire aujourd'hui, 🟧 à faire ou à décider, 🟩 quand tu peux."""
    return [f"| Sujet | {titre} |", "|---|---|"] + [
        f"| {str(prio)[:1] if str(prio)[:1] in RANG else '🟧'} **{NOMS.get(c, c)}** | {cel(_maj(a))} |" for prio, c, a in lignes]


def _ensuite(lignes) -> list:
    """Une ligne par jour : « **lundi 28/12** : 13:00 J7 contre Bravo HC ; 21:00 J8 contre Charlie »."""
    jours = {}
    for quand, quoi in lignes or ():
        m = re.fullmatch(r"((?:[a-zé]+ )?\d{2}/\d{2}),? ?(.*)", str(quand).strip())
        jour, heure = (m[1], m[2]) if m else (str(quand), "")
        jours.setdefault(jour, []).append(f"{heure + ' ' if re.match(r'[0-9]', heure) else ''}{quoi}".strip())
    return [f"- **{j}** : {' ; '.join(q)}" for j, q in jours.items()]


def _liens(texte) -> str:
    """Un chemin de fichier n'est jamais montré : « fiche [outputs/…/x.md](url) » devient « [fiche](url) »."""
    nom = lambda m: f"{m[1] or ''}[{'fiche' if 'briefs/' in m[2] or 'fiche' in m[2] else 'détail'}]({m[3]})"  # noqa: E731
    texte = re.sub(r"(?:\b(la )?(?:fiche|détail)(?: :)? )?\[((?:outputs|docs)/[^\]]+)\]\((http[^)]+)\)", nom, texte, flags=re.I)
    return re.sub(r"(?<![(\[\"'=])\bhttps?://[^\s)|]+[^\s)|.,;:]", lambda m: f"[ouvrir]({m[0]})", texte)


def _pied(notes) -> list:
    """Les notes tout en bas : les liens sur une seule ligne, le reste une ligne chacun."""
    liens, autres = [], []
    for n in (str(x) for x in notes if x):
        m = re.fullmatch(r"([^:\[(]+?)(?: \([^)]*\))? : \[[^\]]*\]\((http[^)]+)\)(?: \(option --detail\))?", n)
        liens.append(f"[{m[1]}]({m[2]})") if m else autres.append(n)
    return ["  \n".join(autres + ([" · ".join(liens)] if liens else [])), ""] if autres or liens else []


def _sans_accord(t) -> str:
    return ACCORD_REPETE.sub("", str(t)).strip()


def _muettes(p) -> list:
    vus = " ".join(str(x) for l in (p.get("faire") or []) + [(None, *d) for d in (p.get("decider") or []) + (p.get("rien") or [])] for x in l[1:2])
    return [c for c in CATEGORIES if c not in vus and c not in (p.get("sans") or ()) and not (c == "Analyse" and p.get("matchs"))]


def rendre(p: dict) -> str:
    """p : jeu, maintenant (heure de Paris) ; alertes, exports [(écran, pourquoi, avant)], faire [(priorité, catégorie, action)], lien,
    decider [(catégorie, proposition)], matchs [texte], demain [(quand, rendez-vous)], etude [texte], rien [(catégorie, texte)],
    details {titre: [lignes]} (tableaux d'un jeu, sous la partie), notes [texte] (une ligne chacune, tout en bas),
    cache [texte] (jamais affiché : details()), sans [catégorie] (ce qui n'existe pas dans ce jeu : jamais nommé)."""
    puce = lambda t: "- " + _maj(re.sub(r"^-\s*", "", str(t)))  # noqa: E731
    decider = [(None, c, _sans_accord(t)) for c, t in p.get("decider") or ()]
    parties = {EXPORTS: _exports(p.get("exports")),
               FAIRE: _sujets(p["faire"], "Action") if p.get("faire") else [],
               DECIDER: _sujets(decider, "Ma proposition") if decider else [],
               MATCHS: [puce(t) for t in p.get("matchs") or ()],
               DEMAIN: _ensuite(p.get("demain")),
               ETUDE: [puce(t) for t in (p.get("etude") or [])[:ETUDE_MAX]]}
    suite = {t: list((p.get("details") or {}).get(t) or ()) for t in TITRES}
    if not parties[FAIRE] and not suite[FAIRE]:
        parties[FAIRE] = [VIDE]
    res = [_titre(p), ""]
    for a in p.get("alertes") or ():
        res += [str(a), ""]
    for t in TITRES:
        if not parties[t] and not suite[t]:
            continue
        res += [f"### {t}", ""] + parties[t] + ([""] if parties[t] else [])
        res += suite[t] + ([""] if suite[t] and suite[t][-1] else [])
        if t == FAIRE and p.get("lien"):
            lien = p["lien"] if "](" in p["lien"] else f"[ouvrir la fiche]({p['lien']})"
            res += [f"Fiche à recopier, cases à changer en rouge : {lien}", ""]
        if t == DECIDER:
            res += [ACCORD_DIT, ""]
    rien = list(dict.fromkeys([c for c, _ in p.get("rien") or ()] + _muettes(p)))
    faits = {c for _, c, _ in p.get("faire") or ()} | {c for c, _ in p.get("decider") or ()}
    rien = [NOMS.get(c, c) for c in rien if c not in faits]
    if rien:
        res += [f"{RIEN} : {', '.join(x.lower() for x in rien)}.", ""]
    return _liens("\n".join(res + _pied(p.get("notes") or ()))).rstrip() + "\n"


def details(p: dict) -> str:
    """Ce que rendre() n'affiche pas : pourquoi il n'y a rien à changer, et les explications. Écrit sous le trait du fichier du jour."""
    res = [f"- {c} : {t}" for c, t in p.get("rien") or ()]
    res += [f"- {c} : la commande n'a rien signalé." for c in _muettes(p)]
    res += [f"- Étude : {t}" for t in (p.get("etude") or [])[ETUDE_MAX:]]
    if p.get("cache"):
        res += ([""] if res else []) + [str(x) for x in p["cache"]]
    return "\n".join(["## Détail", "", *res]) + "\n" if res else ""


def rendre_exports(p: dict, suite=FIN_EXPORTS) -> str:
    """Première étape d'un passage : le titre, le nombre de pages, le tableau, rien d'autre."""
    n = len([l for l in p.get("exports") or () if l[2] != PLUS_TARD])
    compte = [f"**{n} page{'s' if n > 1 else ''} à exporter**", ""] if n else []
    return "\n".join([_titre(p), "", *compte, *_exports(p.get("exports")), *([""] if p.get("exports") else []), suite]) + "\n"


SEPARATION = "\n<!-- détail -->\n"


def ecrire(chemin, tete: str, detail=None) -> None:
    """Écrit que-faire-<jour>.md : la forme commune d'abord, le détail du jeu dessous. Sans `detail`, celui déjà écrit est gardé."""
    f = Path(chemin)
    if detail is None and f.exists():
        detail = f.read_text(encoding="utf-8").partition(SEPARATION)[2]
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(tete.rstrip() + "\n" + (SEPARATION + detail if detail else ""), encoding="utf-8")


TITRE = re.compile(r"^## (?:\S+ )?.+ · (?:" + "|".join(heure_paris.JOURS) + r") (?:1er|\d{1,2}) (?:" + "|".join(MOIS) + r")$", re.M)


def est_plan(texte: str) -> bool:
    """Un plan du jour (et pas la liste d'exports seule)."""
    return bool(TITRE.search(str(texte))) and "\n### " in str(texte)


def est_liste_exports(texte: str) -> bool:
    """La liste d'exports seule, première étape d'un passage."""
    return bool(TITRE.search(str(texte))) and "### " not in str(texte) and ("à exporter**" in str(texte) or "« fait »" in str(texte))


def conforme(texte: str) -> bool:
    return not fautes(texte)


def fautes(texte: str) -> list:
    """Ce qui manque à la forme commune : le titre, la partie « À faire », une partie inconnue ou l'ordre."""
    t = str(texte).split(SEPARATION.strip())[0].replace("’", "'")
    f = [] if TITRE.search(t) else ["titre « ## <jeu> · <jour> »"]
    vus = re.findall(r"^### (.+)$", t, re.M)
    f += [] if FAIRE in vus else [f"partie « {FAIRE} »"]
    f += [f"partie inconnue « {x} »" for x in vus if x not in TITRES]
    rangs = [TITRES.index(x) for x in vus if x in TITRES]
    return f + (["parties dans le désordre"] if rangs != sorted(set(rangs)) else [])


# ---- BasketVibe : le plan court écrit par plan_court.construire, rangé dans les sept parties ----------------------------------

def _bloc(court, titre) -> list:
    m = re.search(rf"^{re.escape(titre)}[^\n]*\n((?:(?:- |  )[^\n]*\n?)+)", court, re.M)
    return m.group(1).rstrip("\n").split("\n") if m else []


def test_amical(ligne) -> str:
    """« … E2 A 3/12, B 1/12 … → test E2 niveau A » : le test du prochain amical dit en clair, avec ses matchs déjà joués."""
    m = re.search(r"→ test (\w+) niveau (\w+)", ligne)
    if not m:
        return ""
    texte = ""
    try:
        import yaml
        lu = yaml.safe_load((Path(__file__).resolve().parent.parent / "docs/attentes/experiences-amicales-basketvibe.yaml").read_text(encoding="utf-8"))
        texte = next((e["niveaux"][m[2]] for e in lu["experiences"] if e["id"] == m[1]), "")
    except Exception:  # noqa: BLE001 — sans le texte, le nom du test suffit
        pass
    n = re.search(rf"\b{m[1]} [^;]*?\b{m[2]} (\d+)/>?(\d+)", ligne)
    return f"Test du prochain amical : {re.sub(r' *[(][^)]*[)]', '', texte) or m[1] + ' ' + m[2]}" + (f" ({n[1]} joués sur {n[2]})." if n else ".")


def basketvibe(court: str, maintenant, faire=None, exports=None, notes=(), lien_page=None, cases=None) -> dict:
    """Les parties lues dans le plan court. `faire` et `exports` (passage quotidien) remplacent ceux du texte. `lien_page(fiche)` : la page
    à cases rouges ; `cases(fiche)` : nombre de cases à changer d'après la dernière page exportée du match (None : pas d'export)."""
    p = {"jeu": "BasketVibe", "maintenant": maintenant, "alertes": [], "exports": [], "faire": [], "decider": [], "matchs": [],
         "demain": [], "etude": [], "rien": [], "notes": [], "cache": []}
    import exports_basketvibe
    j1 = maintenant.date() + dt.timedelta(days=1)
    vide = lambda x: x.strip("- .").lower() in ("aucun", "aucune", "aucuns", "voir le tableau transferts ci-dessous")  # noqa: E731
    matchs = _bloc(court, "Match du jour :")
    for l in matchs:
        if l.startswith("  ") and p["matchs"]:
            p["matchs"][-1] += " ; " + l.strip()
        elif l.startswith("- "):
            p["matchs"].append(l[2:])
    m = re.search(r"^(\d+ officiels depuis [^\n]+)", court, re.M)
    if m:
        p["cache"].append(m.group(1))
    lignes, a_exporter = [], []
    m = re.search(r"^Exports à faire : ([^\n]+)", court, re.M)
    if exports is not None:
        a_exporter = list(exports)
    elif m and not vide(m.group(1)):
        a_exporter = [("🟧", e) for e in m.group(1).split(" ; ")]
    p["exports"] = exports_basketvibe.liste(a_exporter)
    p["cache"] += [f"Page de match manquante : {x[2:]}" for x in _bloc(court, "Pages de match manquantes") if not vide(x)]
    for l in _bloc(court, "Matchs d’aujourd’hui et de demain :"):
        if vide(l):
            continue
        m = re.match(r"- (\w+) (\d{2}/\d{2})(?: (\d{2}:\d{2}))? (.+?) : (.+)$", l)
        if not m:
            lignes.append(("🟧 IMPORTANT", "Composition", l[2:]))
            continue
        genre, jour, heure, adv, reste = m.groups()
        fiche = re.search(r"\[outputs/basketvibe/(briefs/[^\]]+)\]", reste)
        page = lien_page(fiche.group(1)) if lien_page and fiche else None
        pret = reste.startswith("fiche [")
        n = cases(fiche.group(1)) if cases and fiche and pret else None
        if n == 0:  # vérifié sur la page du match exportée, jamais sur parole
            p["rien"].append(("Composition" if genre == "amical" else "Tactique", f"{genre} contre {adv} le {jour} : ta saisie est conforme à la fiche"))
        else:
            lignes.append(("🟥 URGENT" if jour == f"{maintenant:%d/%m}" or (heure or "99") < "12:00" else "🟧 IMPORTANT",
                           "Composition" if genre == "amical" else "Tactique",
                           f"{genre} contre {adv} le {jour}{' à ' + heure if heure else ''} : "
                           + ((f"{n} case{'s' if n > 1 else ''} à changer, " if n else "saisis ") + (page or f"la {reste}") if pret else reste)))
        if jour == f"{j1:%d/%m}":
            p["demain"].append((f"demain {heure or ''}".strip(), f"{genre} contre {adv}, composition à sauvegarder 15 min avant"))
    lignes += [("🟥 URGENT" if l.startswith("- 🟥") else "🟧 IMPORTANT", "Transferts", re.sub(r"^- (?:🟥 ?)?", "", l))
               for l in _bloc(court, "Décisions :") if not vide(l)]
    n_achats = 0
    for prio, nom, poste, age, note, prix, plafond, fin, gain, verdict in re.findall(
            r"^\| (🟥|🟧|🟩)[^|]*\| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$", court, re.M):
        if prio != "🟩":
            n_achats += 1
            p["decider"].append(("Transferts", f"{nom} ({poste}, {age} ans, {note}) : prix {prix}, maximum {plafond}, fin {fin}, gain {gain} — {verdict}"))
    for tete, cat in (("Transferts : ", "Transferts"), ("ventes : ", "Transferts"), ("Finances : ", "Finances"), ("Sponsor : ", "Finances"),
                      ("Entraînement : ", "Entraînement"), ("Académie : ", "Académie/Draft")):
        for t in re.findall(rf"^{re.escape(tete)}([^\n]+)", court, re.M):
            t = ("ventes : " + t) if tete == "ventes : " else t
            if ACCORD.search(t):
                p["decider"].append((cat, t))
            elif re.search(r"\baucune?\b|^rien|\brien\b", t, re.I) or (cat == "Transferts" and n_achats):
                p["rien"].append((cat, t))
            else:
                lignes.append(("🟧 IMPORTANT", cat, t))
    for me in re.findall(r"^Match Engine : ([^\n]+)", court, re.M):
        p["cache"].append(f"Match Engine : {me}")
        if test := test_amical(me):
            p["etude"].append(test)
    p["etude"] += re.findall(r"^(Appris : [^\n]+)", court, re.M)
    p["alertes"] = [l for l in re.findall(r"^🟥 [^\n]+", court, re.M)]
    p["cache"] += re.findall(r"^À exporter pour le plan de demain : [^\n]+", court, re.M)
    m = re.search(r"^Prochain match : (.+)$", court, re.M)
    if m and not any(nom in m.group(1) for nom in (x[1].split(" contre ")[-1].split(",")[0] for x in p["demain"])):
        p["demain"].append(("prochain match", m.group(1)))
    p["notes"] = re.findall(r"^(?:Détail|Calendrier) : [^\n]+", court, re.M) + list(notes)
    if faire is not None:
        lignes, p["decider"] = list(faire), []  # le passage a déjà ses lignes : fiches, transferts et domaines
        p["rien"] = [r for r in p["rien"] if r[0] not in {c for _, c, _ in lignes}]
    t = trier(lignes)
    p["faire"] = t["faire"]
    p["decider"] += t["decider"]
    p["rien"] += t["rien"]
    return p

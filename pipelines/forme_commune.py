"""La forme unique de tous les « que faire » (29/12, utilisateur : « corrige que TOUS les que faire doivent être sous la même forme »).

Sept parties, toujours les mêmes, toujours dans cet ordre, vides comprises. Chaque jeu calcule, ce fichier affiche.
Remplace pour tous les jeux « un seul tableau » (28/12) : les exports ont le leur, validé le 29/12 (« BRAVO, ça me plaît bien mieux »).

  rendre({...}) -> texte ; trier(lignes) -> parties depuis des lignes (priorité, catégorie, action) ; fautes(texte) -> liste.
Test : python -I pipelines/test_forme_commune.py
"""
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heure_paris  # noqa: E402

EXPORTS, FAIRE, DECIDER, MATCHS, DEMAIN, ETUDE, RIEN = TITRES = (
    "📤 Exports à faire", "✅ À faire aujourd'hui", "🤝 À décider avec toi", "📊 Derniers matchs", "🗓️ Demain et après",
    "🧠 Ce que j'apprends", "👍 Rien à changer")
VIDES = {EXPORTS: "Aucun.", FAIRE: "Rien à saisir aujourd'hui.", DECIDER: "Rien à décider.", MATCHS: "Aucun match à lire.",
         DEMAIN: "Aucun rendez-vous connu.", ETUDE: "Rien de neuf mesuré.", RIEN: "Tout est dans les parties du dessus."}
CATEGORIES = ("Composition", "Tactique", "Entraînement", "Transferts", "Finances", "Analyse")
RANG = {"🟥": 0, "🟧": 1, "🟩": 2}
ACCORD = re.compile(r"avec ton accord|si tu es d['’]accord|c['’]est toi qui (?:achètes|décides)|à toi de dire oui|garder ou non|vendre ou non|pas encore décidable", re.I)
SANS_ACTION = re.compile(r"(?:^|: |— )(?:rien\b|aucune? )|\brien d['’]obligatoire\b|: garde (?:ta|la) |\baucun changement\b", re.I)
AVANT = {0: "**avant de décider**", 1: "aujourd'hui", 2: "quand tu peux"}


def cel(t) -> str:
    return str(t).replace("|", "/").replace("\n", " ").strip()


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


def _titre(p, quoi="Que faire") -> str:
    q = p["maintenant"]
    return f"# {quoi} — {p['jeu']} — {heure_paris.JOURS[q.weekday()]} {q:%d/%m/%Y, %H:%M}"


def _exports(lignes) -> list:
    if not lignes:
        return [VIDES[EXPORTS]]
    return ["| Écran | Pourquoi | Avant |", "|---|---|---|"] + ["| " + " | ".join(cel(x) or "—" for x in l) + " |" for l in lignes]


def rendre(p: dict) -> str:
    """p : jeu, maintenant (heure de Paris) ; qui, alertes, exports [(écran, pourquoi, avant)], faire [(priorité, catégorie, action)],
    lien, decider [(catégorie, proposition)], matchs [texte], demain [(heure, rendez-vous)], etude [texte], rien [(catégorie, texte)],
    details {titre: [lignes]} (tableaux d'un jeu, sous la partie), notes [texte]."""
    puce = lambda t: "- " + re.sub(r"^-\s*", "", str(t)).strip()  # noqa: E731
    parties = {EXPORTS: _exports(p.get("exports")),
               FAIRE: (["| Priorité | Catégorie | Action |", "|---|---|---|"]
                       + [f"| {a} | {b} | {cel(c)} |" for a, b, c in p["faire"]]) if p.get("faire") else [VIDES[FAIRE]],
               DECIDER: [f"- **{c}** : {_maj(t)}" for c, t in p.get("decider") or ()],
               MATCHS: [puce(t) for t in p.get("matchs") or ()],
               DEMAIN: [f"- **{h}** : {t}" for h, t in p.get("demain") or ()],
               ETUDE: [puce(t) for t in p.get("etude") or ()],
               RIEN: [f"- **{c}** : {t}" for c, t in p.get("rien") or ()]}
    vus = " ".join(str(x) for l in (p.get("faire") or []) + [(None, *d) for d in (p.get("decider") or []) + (p.get("rien") or [])] for x in l[1:2])
    muettes = [c for c in CATEGORIES if c not in vus and not (c == "Analyse" and p.get("matchs"))]
    if muettes:
        parties[RIEN].append(f"- **{', '.join(muettes)}** : la commande n'a rien signalé.")
    if p.get("lien"):
        parties[FAIRE] += ["", f"Fiche à recopier, cases à changer en rouge : {p['lien']}"]
    res = [_titre(p)] + ([f"_{p['qui'].strip('()')}_"] if p.get("qui") else []) + [""]
    for a in p.get("alertes") or ():
        res += [str(a), ""]
    for t in TITRES:
        res += [f"## {t}", ""] + (parties[t] or [VIDES[t]]) + [""]
        if (p.get("details") or {}).get(t) and res[-2] == VIDES[t]:
            del res[-2:]  # « rien » ne se dit pas au-dessus de tableaux
        for ligne in (p.get("details") or {}).get(t, ()):
            res.append(ligne)
        if (p.get("details") or {}).get(t) and res[-1]:
            res.append("")
    if p.get("notes"):
        res += ["---", ""] + [str(n) for n in p["notes"] if n]
    return "\n".join(res).rstrip() + "\n"


def rendre_exports(p: dict, suite="Réponds « fait » : le plan sort ensuite.", marque="") -> str:
    """Première étape d'un passage : le même titre et le même tableau, seuls."""
    fin = suite
    tete = [_titre(p, "Exports d'abord")] + ([marque] if marque else []) + [""]
    return "\n".join(tete + [f"## {EXPORTS}", ""] + _exports(p.get("exports")) + ["", fin]) + "\n"


SEPARATION = "\n<!-- détail -->\n"


def ecrire(chemin, tete: str, detail=None) -> None:
    """Écrit que-faire-<jour>.md : la forme commune d'abord, le détail du jeu dessous. Sans `detail`, celui déjà écrit est gardé."""
    f = Path(chemin)
    if detail is None and f.exists():
        detail = f.read_text(encoding="utf-8").partition(SEPARATION)[2]
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(tete.rstrip() + "\n" + (SEPARATION + detail if detail else ""), encoding="utf-8")


def conforme(texte: str) -> bool:
    return not fautes(texte)


def fautes(texte: str) -> list:
    """Ce qui manque à la forme commune : titre, parties absentes ou dans le désordre."""
    t = str(texte).replace("’", "'")
    f = [] if re.search(r"^# Que faire — .+ — \w+ \d{2}/\d{2}/\d{4}", t, re.M) else ["titre « # Que faire — <jeu> — <jour> »"]
    places = [t.find(f"## {x}") for x in TITRES]
    f += [f"partie « {x} »" for x, i in zip(TITRES, places) if i < 0]
    vues = [i for i in places if i >= 0]
    return f + (["parties dans le désordre"] if vues != sorted(vues) else [])


# ---- BasketVibe : le plan court écrit par plan_court.construire, rangé dans les sept parties ----------------------------------

def _bloc(court, titre) -> list:
    m = re.search(rf"^{re.escape(titre)}[^\n]*\n((?:(?:- |  )[^\n]*\n?)+)", court, re.M)
    return m.group(1).rstrip("\n").split("\n") if m else []


def basketvibe(court: str, maintenant, faire=None, exports=None, notes=(), lien_page=None, cases=None) -> dict:
    """Les parties lues dans le plan court. `faire` et `exports` (passage quotidien) remplacent ceux du texte. `lien_page(fiche)` : la page
    à cases rouges ; `cases(fiche)` : nombre de cases à changer d'après la dernière page exportée du match (None : pas d'export)."""
    p = {"jeu": "BasketVibe", "maintenant": maintenant, "alertes": [], "exports": [], "faire": [], "decider": [], "matchs": [],
         "demain": [], "etude": [], "rien": [], "notes": []}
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
        p["matchs"].append(m.group(1))
    lignes = []
    m = re.search(r"^Exports à faire : ([^\n]+)", court, re.M)
    if exports is not None:
        p["exports"] = [export(a, b) for a, b in exports]
    elif m and not vide(m.group(1)):
        p["exports"] = [export("🟧", e) for e in m.group(1).split(" ; ")]
    p["exports"] += [export("🟩", f"page du match {x[2:]}") for x in _bloc(court, "Pages de match manquantes") if not vide(x)]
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
            p["demain"].append((f"{jour} {heure or 'heure inconnue'}", f"{genre} contre {adv}, composition à sauvegarder 15 min avant"))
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
    p["etude"] += [_maj(x) for t in re.findall(r"^Match Engine : ([^\n]+)", court, re.M) for x in re.split(r" · | → (?=test )", t)] + re.findall(r"^(Appris : [^\n]+)", court, re.M)
    p["alertes"] = [l for l in re.findall(r"^🟥 [^\n]+", court, re.M)]
    p["notes"] = [l for l in re.findall(r"^(?:Prochain match|À exporter pour le plan de demain|Détail|Calendrier) : [^\n]+", court, re.M)] + list(notes)
    if faire is not None:
        lignes, p["decider"] = list(faire), []  # le passage a déjà ses lignes : fiches, transferts et domaines
        p["rien"] = [r for r in p["rien"] if r[0] not in {c for _, c, _ in lignes}]
    t = trier(lignes)
    p["faire"] = t["faire"]
    p["decider"] += t["decider"]
    p["rien"] += t["rien"]
    return p

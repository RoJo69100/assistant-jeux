#!/usr/bin/env python
"""Hardwood, page Player Development (30/12, utilisateur : « on a jamais parler du player development nouvelle chose a faire j'ai fait
les exports pour voir ce qu'on fait et voir l'evolution des joueurs aussi »).

1. Le réglage à mettre, joueur par joueur (option « Additional Training »), d'après les règles du dépôt :
   - on travaille une compétence clé du poste (carte entrainement.md var. 1 ; hardwood-regles 04 : PG = IQ, passe, dribble, vitesse ;
     SG = tir extérieur, vitesse ; SF = tir extérieur, défense, vitesse ; PF et C = tir intérieur, rebond) ;
   - 13 sur 20 est « acceptable » (Aide docs) : au-dessus, on passe à la compétence suivante du poste ;
   - aucune option pour la vitesse ni le rebond ; l'IQ grandit peu (v-joueurs-entrainement.md § 1 et 4) : passe et dribble d'abord ;
   - l'effet est faible (même source) : un réglage qui travaille déjà une compétence clé sous 13 est gardé.
2. L'évolution entre deux mises à jour du coaching (jeudi et dimanche matin, heure du Pacifique) et depuis le début de la saison.
   Valeurs affichées à ±20 % : une baisse affichée n'est pas forcément une vraie baisse.

Le manuel parle aussi d'un focus principal et d'un focus secondaire ; un joueur dit qu'ils n'existent pas dans le jeu (v-joueurs § 4).
Si la page les montre, le plan le dit et ne conseille rien dessus.
"""
import datetime as dt
import html as htmllib
import re
from zoneinfo import ZoneInfo

PACIFIQUE = ZoneInfo("America/Los_Angeles")
JOURS_COACHING = (3, 6)      # jeudi, dimanche
FIN_DU_MATIN = 12            # « matin » sans heure publiée : la mise à jour est sûre à midi, heure du Pacifique
ACCEPTABLE = 13              # Aide docs : note acceptable d'une compétence clé

# compétence -> colonne de la page (sql/silver/041_hw_profiles_refs.sql) ; la flèche est dans la colonne suivante
COLONNES = {"ins": 5, "os": 7, "rng": 9, "fin": 11, "reb": 13, "idef": 15, "pdef": 17, "iq": 19, "pass": 21, "hnd": 23, "drv": 25,
            "str": 27, "spd": 29, "sta": 31}
SI = 33
NOMS = {"ins": "tir intérieur", "os": "tir extérieur", "rng": "portée", "fin": "finition", "reb": "rebond", "idef": "défense intérieure",
        "pdef": "défense extérieure", "iq": "IQ", "pass": "passe", "hnd": "dribble", "drv": "pénétration", "str": "force",
        "spd": "vitesse", "sta": "endurance"}
OPTIONS = {"Post Moves": r"\bpost\b", "Foul Shooting": r"\b(?:foul|free)\b", "Shooting": r"shoot", "Ball Handling & Passing": r"handling|passing",
           "Video / Film Work": r"film|video", "Defense": r"defen[cs]e", "Fitness": r"fitness|conditioning",
           "Strength Training": r"strength"}
VIDE = re.compile(r"^(?:-+|none|no .*|select.*|)$", re.I)
# poste -> [(option, compétences, libellé, clé du poste)] dans l'ordre de préférence
CIBLES = {"PG": [("Ball Handling & Passing", ("pass", "hnd"), "passe/dribble", True), ("Video / Film Work", ("iq",), "IQ", True)],
          "SG": [("Shooting", ("os",), "tir extérieur", True), ("Defense", ("pdef",), "défense extérieure", False)],
          "SF": [("Shooting", ("os",), "tir extérieur", True), ("Defense", ("idef", "pdef"), "défense", True)],
          "PF": [("Post Moves", ("ins",), "tir intérieur", True), ("Defense", ("idef",), "défense intérieure", False)]}
CIBLES["C"] = CIBLES["PF"]

_OU = (r"from bronze.raw_pages r cross join silver.hw_own o where r.game = 'hardwood' and r.source = 'dom' and "
       r"r.page_type = 'development_id' and r.page_url ~ ('/development/' || o.team_id || '([/?#]|$)') and "
       r"coalesce(r.payload->>'title', '') !~* '^(Just a moment|Un instant)'")
# une copie par « jour de coaching » : il commence à 21 h à Paris, soit midi heure du Pacifique
SQL_EXPORTS = ("select distinct on (jour) jour, captured_at, rangs from (select ((r.captured_at at time zone 'Europe/Paris') - "
               "interval '21 hours')::date as jour, r.captured_at, r.payload->'tables'->0->'rows' as rangs " + _OU +
               ") p order by jour desc, captured_at desc limit 40")
SQL_REGLAGES = ("select r.captured_at, r.payload->'fields' as champs, left(r.payload->>'html', 800000) as code " + _OU +
                " order by r.captured_at desc limit 1")


def instant(v) -> dt.datetime:
    d = v if isinstance(v, dt.datetime) else dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def dernier_coaching(maintenant) -> dt.datetime:
    """Dernière mise à jour du coaching sûrement passée (jeudi ou dimanche, midi heure du Pacifique)."""
    p = instant(maintenant).astimezone(PACIFIQUE)
    for recul in range(8):
        j = p.date() - dt.timedelta(days=recul)
        s = dt.datetime.combine(j, dt.time(FIN_DU_MATIN), PACIFIQUE)
        if j.weekday() in JOURS_COACHING and s <= p:
            return s
    raise AssertionError("un jeudi ou un dimanche existe dans les 8 derniers jours")


def prochain_coaching(maintenant) -> dt.datetime:
    """Minuit (Pacifique) du prochain jeudi ou dimanche : un réglage saisi avant cette heure compte à coup sûr."""
    p = instant(maintenant).astimezone(PACIFIQUE)
    for avance in range(1, 9):
        j = p.date() + dt.timedelta(days=avance)
        if j.weekday() in JOURS_COACHING:
            return dt.datetime.combine(j, dt.time(0), PACIFIQUE)
    raise AssertionError("un jeudi ou un dimanche existe dans les 8 prochains jours")


# ---------------------------------------------------------------------------
# Lecture de la page
# ---------------------------------------------------------------------------
def simple(texte) -> str:
    return re.sub(r"\s+", " ", str(texte or "")).strip()


def nombre(cellule):
    m = re.fullmatch(r"\s*(\d+)\s*", str(cellule))
    return int(m[1]) if m else None


def joueurs(rangs) -> dict:
    """{nom: {classe, poste, si, notes {compétence: valeur}, hausses [compétences ↑], reste [cellules après le SI]}}."""
    res = {}
    for r in rangs or ():
        if len(r) <= SI + 1 or nombre(r[SI]) is None:
            continue
        notes = {c: nombre(r[i]) for c, i in COLONNES.items()}
        if None in notes.values():
            continue
        nom = re.sub(r"\s*\+\s?\d+$", "", simple(r[2]))
        res[nom] = {"classe": simple(r[0]), "poste": simple(r[1]).upper(), "si": nombre(r[SI]), "notes": notes,
                    "hausses": [c for c, i in COLONNES.items() if "↑" in str(r[i + 1])], "reste": [simple(c) for c in r[SI + 2:]]}
    return res


def option(texte):
    """« Shooting » → « Shooting » ; « Free Throw Shooting » → « Foul Shooting » ; « None » → "" ; autre chose → None."""
    t = simple(htmllib.unescape(str(texte or "")))
    if VIDE.match(t):
        return ""
    return next((nom for nom, motif in OPTIONS.items() if re.search(motif, t, re.I)), None) if len(t) <= 40 else None


def _cle(*candidats) -> tuple:
    """(nom du réglage, numéro du joueur ou None) : « additional_training_242667 » -> (« additional training », « 242667 »)."""
    choix = next((c for c in candidats if re.search(r"\d{2,}", c or "")), None) or next((c for c in candidats if c), "")
    m = re.search(r"\d{2,}", choix)
    return re.sub(r"[\d_\-\[\]]+", " ", choix).strip().lower(), m and m[0]


def _menus_html(code) -> list:
    """[(réglage, joueur, texte choisi, menu d'entraînement ?)] des menus du HTML."""
    res, span = [], None
    for m in re.finditer(r'(?is)<span[^>]*\bid="([^"]+)"|<select\b([^>]*)>(.*?)</select>', str(code or "")):
        if m[1]:
            span = m[1]
            continue
        nom = re.search(r'\b(?:name|id)="([^"]+)"', m[2])
        choix = re.findall(r"(?is)<option\b([^>]*)>([^<]*)", m[3])
        pris = next((t for a, t in choix if re.search(r"\bselected\b", a, re.I)), choix[0][1] if choix else "")
        res.append((*_cle(span, nom and nom[1]), simple(pris), len({option(t) for _, t in choix if option(t)}) >= 3))
    return res


def reglages(page, equipe: dict, ids: dict):
    """({nom: (option ou "", texte vu)}, autres réglages par joueur). Dictionnaire vide : la page ne montre pas le réglage."""
    html_ = _menus_html((page or {}).get("code"))
    champs = [(*_cle(f.get("key"), f.get("name")), simple(f.get("text") or f.get("label") or f.get("value")), False)
              for f in (page or {}).get("champs") or ()]
    candidats = {c for c, _, t, offre in html_ + champs if offre or option(t)}
    if len(candidats) > 1:       # plusieurs menus par joueur : l'entraînement additionnel seulement
        candidats = {c for c in candidats if re.search("add|extra", c)}
    cle = next(iter(candidats)) if len(candidats) == 1 else None
    autres = sorted({c for c, pid, *_ in html_ + champs if c and c != cle and pid in ids})
    if cle is not None:
        for menus in (champs, html_):       # le champ dit le choix affiché, le HTML celui du chargement
            lus = [(pid, t) for c, pid, t, _ in menus if c == cle and option(t) is not None]
            par_id = {ids[pid]: (option(t), t) for pid, t in lus if pid in ids}
            if par_id:
                return par_id, autres
            if lus and len(lus) == len(equipe):      # sans numéro de joueur : un menu par ligne, dans l'ordre de la page
                return {nom: (option(t), t) for nom, (_, t) in zip(equipe, lus)}, autres
    vus = {nom: [(option(c), c) for c in j["reste"] if c and option(c)] for nom, j in equipe.items()}
    if any(vus.values()) and all(len(v) <= 1 for v in vus.values()):     # colonne de texte après le SI
        return {nom: v[0] for nom, v in vus.items() if v}, autres
    return {}, autres


# ---------------------------------------------------------------------------
# Réglage conseillé
# ---------------------------------------------------------------------------
def fr(x) -> str:
    return f"{x:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def conseil(j: dict, actuel=None):
    """(option à mettre, pourquoi) ; l'option actuelle si elle travaille déjà une compétence clé sous 13. None : poste inconnu."""
    liste = [(opt, sum(j["notes"][c] for c in comp) / len(comp), nom, cle) for opt, comp, nom, cle in CIBLES.get(j["poste"], ())]
    if not liste:
        return None
    faibles = [x for x in liste if x[1] < ACCEPTABLE]
    garde = next((x for x in faibles if x[0] == actuel and x[3]), None) or (not faibles and next((x for x in liste if x[0] == actuel), None))
    if not garde and not faibles and actuel:
        return actuel, "compétences clés à 13 ou plus"
    cles = [x for x in faibles if x[3]]
    x = garde or (min(cles, key=lambda c: c[1]) if j["poste"] == "SF" and cles else (cles or faibles or [min(liste, key=lambda c: c[1])])[0])
    return x[0], f"{j['poste']} : {x[2]} à {fr(x[1])}"


def tableau_reglages(exports, page, boursiers, ids):
    """(lignes markdown des changements, nombre de joueurs, lisible, autres réglages vus)."""
    equipe = joueurs((exports or [{}])[0].get("rangs"))
    lus, autres = reglages(page, equipe, ids)
    rangs = []
    for nom, j in equipe.items():
        if boursiers and nom not in boursiers:
            continue
        actuel, vu = lus.get(nom, (None, "?"))
        c = conseil(j, actuel)
        if c and c[0] != actuel:
            rangs.append(f"| {nom} | {vu if actuel else ('aucun' if actuel == '' else '?')} | {c[0]} | {c[1]} |")
    tete = ["| Joueur | Réglage actuel | À mettre | Pourquoi |", "|---|---|---|---|"]
    return (tete + rangs if rangs else []), len(rangs), bool(lus), autres


# ---------------------------------------------------------------------------
# Évolution
# ---------------------------------------------------------------------------
def mesures(exports) -> list:
    """[(instant, joueurs)] du plus récent au plus ancien : la dernière copie de chaque mise à jour du coaching, même saison
    (les classes FR, SO… changent toutes ensemble au passage de saison)."""
    par_maj = {}
    for e in exports or ():
        q, equipe = instant(e["captured_at"]), joueurs(e.get("rangs"))
        cle = dernier_coaching(q)
        if equipe and (cle not in par_maj or q > par_maj[cle][0]):
            par_maj[cle] = (q, equipe)
    res = [par_maj[k] for k in sorted(par_maj, reverse=True)]
    if not res:
        return []
    actuel = res[0][1]

    def meme_saison(equipe):
        communs = [n for n in equipe if n in actuel]
        return bool(communs) and 2 * sum(equipe[n]["classe"] == actuel[n]["classe"] for n in communs) > len(communs)

    return [m for m in res if meme_saison(m[1])]


def evolution(exports, boursiers, jour_de) -> tuple:
    """(phrases, tableau markdown). `jour_de` : instant → « 28/12 » (heure de Paris)."""
    m = mesures(exports)
    if not m:
        return ([], []) if not exports else (["Player Development : la page est en base mais je n'y lis pas les joueurs."], [])
    garde = lambda equipe: {n: j for n, j in equipe.items() if not boursiers or n in boursiers}  # noqa: E731
    noms_fr = lambda comps: ", ".join(NOMS[c] for c in comps)  # noqa: E731
    actuel = garde(m[0][1])
    if len(m) == 1:
        fleches = [f"{n} ({noms_fr(j['hausses'])})" for n, j in actuel.items() if j["hausses"]]
        return ["Player Development : première mesure, l'évolution au prochain export."
                + (f" Flèches de la page, en hausse à la dernière mise à jour : {', '.join(fleches)}." if fleches else "")], []
    avant, debut = garde(m[1][1]), garde(m[-1][1])
    j1, j0 = jour_de(m[1][0]), jour_de(m[-1][0])
    montent, stagnent, baissent = [], [], []
    for n, j in actuel.items():
        if n not in avant:
            continue
        ecart = j["si"] - avant[n]["si"]
        plus = sorted((c for c in COLONNES if j["notes"][c] > avant[n]["notes"][c]), key=lambda c: avant[n]["notes"][c] - j["notes"][c])
        if ecart > 0:
            sur = ", ".join(f"{NOMS[c]} +{j['notes'][c] - avant[n]['notes'][c]}" for c in plus[:3])
            depuis = f"{j['si'] - debut[n]['si']:+d}" if n in debut else "—"
            montent.append((ecart, f"| {n} | {j['si']} | +{ecart} | " + (f"{depuis} | " if len(m) > 2 else "") + f"{sur or '—'} |"))
        elif ecart == 0:
            stagnent.append(n)
        else:
            baissent.append(f"{n} ({ecart})")
    phrases = [f"Progression depuis le {j1} : {len(montent)} en hausse, {len(stagnent)} sans changement, {len(baissent)} en baisse affichée."]
    if stagnent:
        phrases.append(f"Sans changement depuis le {j1} : {', '.join(stagnent)}.")
    if baissent:
        phrases.append(f"Baisse affichée : {', '.join(baissent)} ; pas forcément réelle, la page se trompe jusqu'à 20 %.")
    tete = [f"| Joueur | SI | Depuis le {j1} | " + (f"Depuis le {j0} | " if len(m) > 2 else "") + "Sur quoi |",
            "|---|---|---|---|" + ("---|" if len(m) > 2 else "")]
    montent.sort(key=lambda x: -x[0])
    return phrases, (tete + [l for _, l in montent] if montent else [])

#!/usr/bin/env python
"""Hardwood, page Player Development : l'entraînement supplémentaire de l'équipe et la progression des joueurs.

30/12 (utilisateur : « malheureusement il n'y a qu'un additional training qu'on peut faire, actuellement shooting ») : UN réglage pour toute
l'équipe, plus un par joueur.

1. Le réglage (« Additional Training ») : celui qui travaille ce qui manque le plus à ceux qui jouent. Pour chaque joueur, les points qui
   manquent à une compétence clé de son poste pour atteindre 13 (« acceptable », Aide docs), multipliés par ses minutes. Un joueur à son
   plafond (14 × potentiel) ne compte plus. Aucune option ne travaille la vitesse ni le rebond (v-joueurs-entrainement.md § 4).
   Le réglage actuel est gardé tant qu'un autre ne rapporte pas une fois et demie plus : les valeurs affichées se trompent de 20 %.
2. Le réglage actuel : lu sur la page si elle le montre, sinon la dernière déclaration de l'utilisateur (outputs/hardwood/entrainement.json
   ou registre fait-AAAA-MM-JJ.md), la plus récente des deux.
3. La progression entre deux mises à jour du coaching (jeudi et dimanche matin, heure du Pacifique) : elle dit si la compétence travaillée
   monte. Une baisse affichée n'est pas forcément une vraie baisse (±20 %).
"""
import datetime as dt
import html as htmllib
import json
import re
from pathlib import Path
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
EN_FRANCAIS = {"Post Moves": "jeu sous le panier : tir intérieur", "Shooting": "tir extérieur", "Ball Handling & Passing": "passe et dribble",
               "Defense": "défense", "Video / Film Work": "lecture du jeu", "Foul Shooting": "lancers francs", "Fitness": "endurance",
               "Strength Training": "force"}
VIDE = re.compile(r"^(?:-+|none|no .*|select.*|)$", re.I)
# option -> {poste: compétences clés du poste qu'elle travaille} (hardwood-regles 04 ; Foul Shooting, Fitness et Strength : aucune)
EFFETS = {"Shooting": {"SG": ("os",), "SF": ("os",)}, "Post Moves": {"PF": ("ins",), "C": ("ins",)}, "Defense": {"SF": ("idef", "pdef")},
          "Ball Handling & Passing": {"PG": ("pass", "hnd")}, "Video / Film Work": {"PG": ("iq",)}}
LIBELLES = {("pass", "hnd"): "passe et dribble", ("idef", "pdef"): "défense"}
MARGE = 1.5                  # deux notes fausses de 20 % en sens contraire : 1,2 / 0,8
MINUTES_RANG = {1: 32, 2: 10, 3: 4}  # sans Statistics : minutes supposées selon le depth chart (choisi par Claude)
DECLARE = "entrainement.json"  # {"reglage", "le", "source"}

_OU = (r"from bronze.raw_pages r cross join silver.hw_own o where r.game = 'hardwood' and r.source = 'dom' and "
       r"r.page_type = 'development_id' and r.page_url ~ ('/development/' || o.team_id || '([/?#]|$)') and "
       r"coalesce(r.payload->>'title', '') !~* '^(Just a moment|Un instant)'")
# une copie par « jour de coaching » : il commence à 21 h à Paris, soit midi heure du Pacifique
SQL_EXPORTS = ("select distinct on (jour) jour, captured_at, rangs from (select ((r.captured_at at time zone 'Europe/Paris') - "
               "interval '21 hours')::date as jour, r.captured_at, r.payload->'tables'->0->'rows' as rangs " + _OU +
               ") p order by jour desc, captured_at desc limit 40")
SQL_REGLAGES = ("select r.captured_at, r.payload->'fields' as champs, left(r.payload->>'html', 800000) as code, "
                "left(r.payload->>'text', 20000) as texte " + _OU +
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
    """« 13 », « 13 ↑ » ou « 13 (+1) » -> 13 : 7 boursiers sur 13 n'étaient pas lus le 30/12, une case contenait autre chose qu'un nombre."""
    m = re.match(r"\s*(\d+)", str(cellule))
    return int(m[1]) if m else None


def joueurs(rangs) -> dict:
    """{nom: {classe, poste, si, notes {compétence: valeur ou None}, hausses [compétences ↑]}}."""
    res = {}
    for r in rangs or ():
        if len(r) <= SI + 1 or nombre(r[SI]) is None or not simple(r[2]):
            continue
        res[re.sub(r"\s*\+\s?\d+$", "", simple(r[2]))] = {
            "classe": simple(r[0]), "poste": simple(r[1]).upper(), "si": nombre(r[SI]), "notes": {c: nombre(r[i]) for c, i in COLONNES.items()},
            "hausses": [c for c, i in COLONNES.items() if "↑" in str(r[i]) + str(r[i + 1])]}
    return res


def non_lus(rangs, noms) -> list:
    """Boursiers que je n'arrive pas à lire sur la page, avec ce que j'y vois : sert à corriger la lecture au premier vrai export."""
    lus, res = joueurs(rangs), []
    for n in sorted(set(noms) - set(lus)):
        tailles = [len(r) for r in rangs or () if n in " ".join(map(simple, r))]
        res.append(f"{n} ({f'ligne de {tailles[0]} cases' if tailles else 'pas dans le tableau'})")
    return res


def option(texte):
    """« Shooting » → « Shooting » ; « Free Throw Shooting » → « Foul Shooting » ; « None » → "" ; autre chose → None."""
    t = simple(htmllib.unescape(str(texte or "")))
    if VIDE.match(t):
        return ""
    return next((nom for nom, motif in OPTIONS.items() if re.search(motif, t, re.I)), None) if len(t) <= 40 else None


def _seul(options):
    """La seule option d'une liste (doublons compris), ou None."""
    vues = {o for o in options if o is not None}
    return vues.pop() if len(vues) == 1 else None


def reglage_lu(page):
    """Le réglage montré par la page : « Shooting », "" (aucun entraînement choisi), ou None (la page ne le montre pas)."""
    page = page or {}
    champs = [(f"{f.get('key')} {f.get('name')}", option(f.get("text") or f.get("label") or f.get("value"))) for f in page.get("champs") or ()]
    res = _seul(o for nom, o in champs if re.search(r"add|extra|train", nom, re.I))
    if res is None:
        res = _seul(o for _, o in champs if o)
    if res is None:                                     # menu lu dans le HTML : au moins trois options connues
        menus = []
        for m in re.finditer(r"(?is)<select\b[^>]*>(.*?)</select>", str(page.get("code") or "")):
            choix = re.findall(r"(?is)<option\b([^>]*)>([^<]*)", m[1])
            if len({option(t) for _, t in choix if option(t)}) >= 3:
                menus.append(option(next((t for a, t in choix if re.search(r"\bselected\b", a, re.I)), choix[0][1])))
        res = _seul(menus)
    if res is None:
        m = re.search(r"Additional Training\W{1,20}(" + "|".join(map(re.escape, OPTIONS)) + r")\b", str(page.get("texte") or ""), re.I)
        res = m and option(m[1])
    return res


MOTS = ("entraînement", "entrainement", "player development", "additional training")


def reglage_declare(base):
    """(option, date, source) de la dernière déclaration : outputs/hardwood/entrainement.json, puis les registres « fait » plus récents."""
    f, res = Path(base) / DECLARE, None
    if f.exists():
        lu = json.loads(f.read_text(encoding="utf-8"))
        res = (lu["reglage"], dt.date.fromisoformat(lu["le"]), "déclaré par toi")
    for g in sorted(Path(base).glob("fait-????-??-??.md")):
        jour = dt.date.fromisoformat(g.stem[5:])
        for ligne in g.read_text(encoding="utf-8").splitlines():
            m = re.search("|".join(MOTS), ligne, re.I)
            if not m or re.search(r"\bexports?\b|pas encore|à faire", ligne, re.I) or (res and jour < res[1]):
                continue
            vues = [(x.start(), nom) for nom, motif in OPTIONS.items() for x in re.finditer(motif, ligne[m.end():].split("— source")[0], re.I)]
            if vues:                                    # « de Shooting à Defense » : le dernier nommé
                res = (max(vues)[1], jour, "déclaré par toi")
    return res


def actuel(page, declare, jour_de):
    """(option ou None, « lu sur la page du 30/12 » ou « déclaré par toi le 30/12 ») : la source la plus récente."""
    lu, vu = reglage_lu(page), (page or {}).get("captured_at")
    if lu is not None and (not declare or instant(vu).date() >= declare[1]):
        return lu, f"lu sur la page du {jour_de(vu)}"
    if declare:
        return declare[0], f"{declare[2]} le {declare[1]:%d/%m}"
    return None, "la page exportée ne le montre pas"


# ---------------------------------------------------------------------------
# Réglage conseillé : un seul pour l'équipe
# ---------------------------------------------------------------------------
def fr(x) -> str:
    return f"{x:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def abrege(nom: str) -> str:
    prenom, _, famille = nom.partition(" ")
    return f"{prenom[:1]}. {famille}"


def minutes(roster, stats, depth) -> dict:
    """{nom: minutes jouées cette saison} (Statistics) ; sans elles, des minutes supposées d'après la place au depth chart."""
    lus = {simple(s.get("name")): float(s.get("min") or 0) * float(s.get("g") or 0) for s in stats or ()}
    if any(lus.get(abrege(r["name"])) for r in roster):
        return {r["name"]: lus.get(abrege(r["name"]), 0.0) for r in roster}
    rangs = {}
    for c in depth or ():
        if c.get("propose"):
            rangs[c["propose"]] = max(rangs.get(c["propose"], 0), MINUTES_RANG.get(int(c["depth"]), 0))
    return {r["name"]: float(rangs.get(r["name"], 0)) for r in roster}


def besoins(roster, temps) -> list:
    """[(option, besoin, [(joueur, compétence, note)])], le plus utile d'abord ; les joueurs, du plus gros manque au plus petit."""
    res = []
    for opt, postes in EFFETS.items():
        aides = []
        for r in roster:
            comp = postes.get(str(r.get("pos")).upper())
            if not comp or not r.get("scholarship") or any(r.get(c) is None for c in comp):
                continue
            if r.get("pot") and (r.get("si") or 0) >= 14 * r["pot"]:
                continue
            note = sum(float(r[c]) for c in comp) / len(comp)
            poids = temps.get(r["name"], 0) * max(ACCEPTABLE - note, 0)
            if poids:
                aides.append((poids, r["name"], LIBELLES.get(comp) or NOMS[comp[0]], note))
        aides.sort(key=lambda a: (-a[0], a[1]))
        res.append((opt, sum(a[0] for a in aides), [a[1:] for a in aides]))
    return sorted(res, key=lambda x: -x[1])           # tri stable : à égalité, l'ordre d'EFFETS


def qui(aides, n=2) -> str:
    return ", ".join(f"{nom} ({comp} {fr(note)})" for nom, comp, note in aides[:n])


def choisir(option_actuelle, liste):
    """(option à avoir, raison en une phrase). L'option actuelle reste, sauf si une autre rapporte MARGE fois plus."""
    meilleur, utile, aides = liste[0]
    besoin = {o: (u, a) for o, u, a in liste}
    garde, qui_garde = besoin.get(option_actuelle, (0, []))
    if not utile:
        return option_actuelle or None, "les compétences clés de ceux qui jouent sont déjà à 13 ou plus"
    if option_actuelle and (meilleur == option_actuelle or utile < MARGE * garde):
        return option_actuelle, (f"c'est ce qui manque le plus à ceux qui jouent : {qui(qui_garde)}" if meilleur == option_actuelle else
                                 f"il aide {qui(qui_garde)} ; {meilleur} ferait à peine mieux, l'écart est dans l'erreur des notes")
    return meilleur, f"c'est ce qui manque le plus à ceux qui jouent : {qui(aides)}" + (
        "" if garde or not option_actuelle else f" ; {option_actuelle} n'aide aucun d'eux")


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


def travaille(opt) -> tuple:
    """Les compétences qu'une option travaille."""
    autres = {"Foul Shooting": ("os",), "Fitness": ("sta",), "Strength Training": ("str",)}
    return autres.get(opt) or tuple(dict.fromkeys(c for comp in EFFETS.get(opt, {}).values() for c in comp))


def evolution(exports, boursiers, jour_de, opt=None) -> list:
    """Section « Progression des joueurs » (30/12 : « pas compris ton joueur a quoi ca sert cette section ») : elle commence par dire à quoi
    elle sert ; vide tant qu'il n'y a pas deux mesures. `jour_de` : instant → « 28/12 » (heure de Paris) ; `opt` : l'entraînement en place."""
    m = mesures(exports)
    if len(m) < 2:
        return []
    garde = lambda equipe: {n: j for n, j in equipe.items() if not boursiers or n in boursiers}  # noqa: E731
    actuel, avant, debut = garde(m[0][1]), garde(m[1][1]), garde(m[-1][1])
    j1, j0 = jour_de(m[1][0]), jour_de(m[-1][0])
    montent, stagnent, baissent, cible = [], [], [], []

    def plus(n, c):
        x, y = actuel[n]["notes"][c], avant[n]["notes"][c]
        return 0 if x is None or y is None else x - y

    for n, j in actuel.items():
        if n not in avant:
            continue
        ecart = j["si"] - avant[n]["si"]
        gains = sorted((c for c in COLONNES if plus(n, c) > 0), key=lambda c: -plus(n, c))
        cible += [f"+{plus(n, c)} pour {n}" for c in travaille(opt) if plus(n, c) > 0]
        if ecart > 0:
            sur = ", ".join(f"{NOMS[c]} +{plus(n, c)}" for c in gains[:3])
            depuis = f"{j['si'] - debut[n]['si']:+d}" if n in debut else "—"
            montent.append((ecart, f"| {n} | {j['si']} | +{ecart} | " + (f"{depuis} | " if len(m) > 2 else "") + f"{sur or '—'} |"))
        elif ecart == 0:
            stagnent.append(n)
        else:
            baissent.append(f"{n} ({ecart})")
    if not (montent or stagnent or baissent):
        return []
    but = "À quoi ça sert : voir si l'entraînement choisi fait monter la bonne compétence."
    if travaille(opt):
        but += (f" Avec {opt}, on regarde : {', '.join(NOMS[c] for c in travaille(opt))}. Depuis le {j1} : "
                + (", ".join(cible) if cible else "aucune hausse affichée") + ".")
    res = ["## Progression des joueurs", "", but, ""]
    if montent:
        montent.sort(key=lambda x: -x[0])
        res += [f"| Joueur | SI (total des compétences) | Depuis le {j1} | " + (f"Depuis le {j0} | " if len(m) > 2 else "") + "Sur quoi |",
                "|---|---|---|---|" + ("---|" if len(m) > 2 else ""), *[l for _, l in montent], ""]
    if stagnent:
        res += [f"Sans changement depuis le {j1} : {', '.join(stagnent)}.", ""]
    if baissent:
        res += [f"Baisse affichée : {', '.join(baissent)} ; pas forcément réelle, la page se trompe jusqu'à 20 %.", ""]
    return res[:-1]


def section(opt, voulu, pourquoi, source, liste, change) -> str:
    """Section de la fiche : le réglage de l'équipe (case rouge seulement s'il change), puis à qui chaque réglage servirait."""
    res = ["## Entraînement supplémentaire (Player Development)", "", "| Réglage | À avoir | Pourquoi |", "|---|---|---|",
           f"| Additional Training | {voulu or '⬜'}{' 🔁' if change else ''} | {_maj(pourquoi)} |", "",
           f"Un seul réglage pour toute l'équipe. En ce moment : {opt if opt else 'aucun' if opt == '' else 'pas connu'}, {source}."]
    aides = [(o, a) for o, _, a in liste if a]
    if aides:
        res += ["", "| Réglage possible, du plus utile au moins utile | À qui il servirait (note sur 20) |", "|---|---|",
                *[f"| {o} | {qui(a, 5)} |" for o, a in aides]]
    return "\n".join(res)


def _maj(t) -> str:
    return t[:1].upper() + t[1:]

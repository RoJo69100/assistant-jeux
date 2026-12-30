#!/usr/bin/env python
"""Hardwood, recrutement : combien de recrues par saison, lesquelles, et où mettre les points.

30/12 (utilisateur : « est ce que tu as garder le plan de faire en sorte qu'on lisse les recrutements et pas 0 ou 9 ? » ; « il me reste 26
points, ne doit on pas les mettre pour nos futur recrues ? »). Avant, le plan d'étalement n'existait que dans un document écrit à la main
(outputs/hardwood/plan-recrutement.md), 10 points étaient gardés sans raison en pleine saison et 7 points au moins allaient à chaque nom :
26 points ne nommaient donc que deux recrues.

1. Places d'une saison : 13 bourses moins ceux qui restent, d'après leur classe (un redshirt reste un an de plus). Personne ne se vend ni ne
   se coupe dans ce jeu (veille v-recrutement.md § 3) : le seul levier est la durée de séjour des recrues. Chaque place va au type de recrue
   qui repart la saison la moins chargée : JC (2 ans), lycéen (4 ans), lycéen mis en redshirt à l'arrivée (5 ans).
2. Points : +2 par mise à jour, plafond 45, 10 au plus passent en entier au changement de saison (hardwood-recrutement 02). Les 10 se refont
   seuls dans les 5 dernières mises à jour : aucune réserve avant.
3. Cibles : autant que de places (règle du 28/12), au poste de ceux qui partent ; celles déjà suivies d'abord.
"""
import datetime as dt
from collections import Counter, defaultdict

import alertes_hardwood as alertes

BOURSES_MAX = 13
POINTS_MAX, PAR_JOUR, REPORT = 45, 2, 10
COUT_RECRUE = 21     # points par recrue en moyenne (v-recrutement.md, « Méthode des bons joueurs »)
CONTACTS_JUNIOR = 7  # haut de la fourchette « Low » dans la région, 2 à 7 (hardwood-recrutement 02)
CONTACTS_MIN = 2     # bas de la même fourchette : un point seul n'ouvre rien
DOTATION = 135       # points d'une saison entière, dotation du début comprise (même source)
EQUIPES_MAX = 2      # hardwood-recrutement 08 : dans la région, jouable si 2 équipes au plus sont sur la recrue
GRAND_MIN_M = 2.02   # règle utilisateur
REGION_PROCHE = ("Illinois", "Indiana", "Missouri", "Ohio", "West Virginia")   # USA Central, comme gold.hw_recruit_board
HORIZON = 6          # saisons montrées
ECART_NORMAL = 3     # places d'une saison à l'autre : au-delà, le tableau explique pourquoi (choisi par Claude)
GROUPES = ("PG", "SG", "SF", "Grand")
ANNEES = {"FR": 3, "SO": 2, "JR": 1, "SR": 0}           # saisons encore à jouer après celle-ci
SEJOURS = {"lycéen": 3, "lycéen redshirté": 4, "JC": 1}  # saisons après celle de l'arrivée ; à égalité, le premier
NOMS_TYPES = {"lycéen": "du lycée", "lycéen redshirté": "du lycée (redshirt)", "JC": "JC"}
JUNIORS = {"HS JR": ("lycéen", "lycéen redshirté"), "JC FR": ("JC",)}         # classe d'aujourd'hui -> type à l'arrivée dans deux saisons


def groupe(pos: str) -> str:
    return "Grand" if pos in ("PF", "C") else pos


def s(n, mot: str) -> str:
    return f"{n} {mot}{'s' if n > 1 else ''}"


# ---------------------------------------------------------------------------
# Plan par saison
# ---------------------------------------------------------------------------
def annee(d):
    """Saison en cours, nommée par son automne (« December 29th, 2055 » et « January 3rd, 2056 » -> 2055), ou None."""
    j = next((x for r in d["roster"] if (x := alertes.date_jeu(r.get("game_date_txt")))), None)
    return j and (j.year if j.month >= 7 else j.year - 1)


def redshirts(d) -> set:
    return {g["name"] for g in d["gestion"] if g.get("red_shirt") == "oui"}


def saisons_restantes(r, redshirt: bool) -> int:
    mot = str(r.get("class")).split(" ")[-1]
    return ANNEES.get(mot, 3) + (1 if redshirt and mot != "SR" else 0)


def plan_par_saison(d, horizon=HORIZON) -> list:
    """[{rang (1 = la saison prochaine), partent [(nom ou None, groupe ou type, rang d'arrivée)], places, types Counter}]."""
    boursiers, rs = [r for r in d["roster"] if r.get("scholarship")], redshirts(d)
    sorties = defaultdict(list)                         # rang de la dernière saison jouée -> qui
    for r in boursiers:
        sorties[saisons_restantes(r, r["name"] in rs)].append((r["name"], groupe(r["pos"]), 0))
    effectif, res = len(boursiers), []
    for i in range(1, horizon + 1):
        partent = sorties[i - 1]
        places = max(BOURSES_MAX - (effectif - len(partent)), 0)
        types = Counter()
        for _ in range(places):
            t = min(SEJOURS, key=lambda t: len(sorties[i + SEJOURS[t]]))
            types[t] += 1
            sorties[i + SEJOURS[t]].append((None, t, i))
        effectif += places - len(partent)
        res.append({"rang": i, "partent": partent, "places": places, "types": types})
    return res


def besoin_par_poste(d, ligne) -> Counter:
    """Places par groupe de postes : celui de chaque joueur qui part, puis les groupes où il restera le moins de monde."""
    besoin = Counter(g for nom, g, _ in ligne["partent"] if nom)
    partis = {nom for nom, *_ in ligne["partent"]}
    restent = Counter(groupe(r["pos"]) for r in d["roster"] if r.get("scholarship") and r["name"] not in partis)
    while sum(besoin.values()) < ligne["places"]:
        besoin[min(GROUPES, key=lambda g: restent[g] + besoin[g])] += 1
    return besoin


def nom_saison(d, rang: int) -> str:
    a = annee(d)
    return f"{a + rang}" if a else ("saison prochaine" if rang == 1 else f"dans {rang} saisons")


def _partants(d, ligne) -> str:
    noms = [nom for nom, *_ in ligne["partent"] if nom]
    recrues = Counter((t, i) for nom, t, i in ligne["partent"] if not nom)
    noms += [f"{n} recrue{'s' if n > 1 else ''} {NOMS_TYPES[t]} de {nom_saison(d, i)}" for (t, i), n in recrues.items()]
    return ", ".join(noms) or "personne"


def _viser(ligne) -> str:
    """Le type de chaque recrue, avec sa classe d'aujourd'hui, pour les deux saisons où elle se choisit déjà."""
    n, t = ligne["places"], ligne["types"]
    if not n or ligne["rang"] > 2:
        return str(n)
    jc, hs, rs = t["JC"], t["lycéen"] + t["lycéen redshirté"], t["lycéen redshirté"]
    classes = ("JC SO", "HS SR") if ligne["rang"] == 1 else ("JC FR", "HS JR")
    return f"{n} : " + ", ".join(([f"{jc} {classes[0]}"] if jc else []) + (
        [f"{hs} {classes[1]}" + (f" (dont {rs} à mettre en redshirt à l'arrivée)" if rs else "")] if hs else []))


def section_plan(d, plan, bourses=None) -> str:
    """« Plan par saison » : qui part, combien de places, combien viser, et pourquoi les départs suivants s'étalent."""
    res = ["## Recrutement : le plan par saison", "", "| Saison | Qui part juste avant | Places | Recrues à viser |", "|---|---|---|---|"]
    for l in plan:
        pris = l["places"] - bourses if l["rang"] == 1 and bourses is not None and bourses < l["places"] else 0
        res.append(f"| {nom_saison(d, l['rang'])}{' (la prochaine)' if l['rang'] == 1 and annee(d) else ''} | {_partants(d, l)} | {l['places']}"
                   + (f", dont {pris} déjà prise{'s' if pris > 1 else ''}" if pris else "") + f" | {_viser(l)} |")
    return "\n".join([*res, "", lissage(d, plan)])


def lissage(d, plan) -> str:
    """La phrase qui répond à « pas 0 ou 9 »."""
    un, deux, suite = plan[0]["places"], plan[1]["places"], [l["places"] for l in plan[2:]]
    ensuite = f"{min(suite)} à {max(suite)}" if min(suite) != max(suite) else str(suite[0])
    gros = max(plan[:2], key=lambda l: l["places"])
    fois = len(gros["types"])
    melange = (f"on mélange lycéens (4 ou 5 ans chez nous) et JC (2 ans) : les {gros['places']} recrues de {nom_saison(d, gros['rang'])} partiront en {fois} fois, "
               f"et il en faudra ensuite {ensuite} par an.") if fois > 1 else f"il en faudra ensuite {ensuite} par an."
    if abs(deux - un) <= ECART_NORMAL:
        return f"Le but : à peu près le même nombre de recrues chaque année. {melange[:1].upper()}{melange[1:]}"
    finissent = lambda n: "personne ne finit" if not n else f"{n} joueur{'s' if n > 1 else ''} fini{'ssen' if n > 1 else ''}t"  # noqa: E731
    jeunes = decalables(d)
    return (f"Pourquoi {un} puis {deux} : {finissent(un)} cette saison, {finissent(deux)} la suivante, et ce jeu ne permet ni vente ni coupe. "
            f"Pour que ça ne recommence pas, {melange}"
            + (f" Encore possible : cocher Red Shirt pour {' ou '.join(jeunes)} (5 matchs joués au plus) retarde son départ d'un an." if jeunes else ""))


def decalables(d) -> list:
    """Remplaçants JR dont la case Red Shirt est encore libre : partir un an plus tard lisse les départs."""
    libres = {g["name"] for g in d["gestion"] if g.get("red_shirt") == "non"}
    titulaires = {c["propose"] for c in d["depth"] if int(c["depth"]) == 1}
    return [r["name"] for r in d["roster"] if r.get("scholarship") and r.get("class") == "JR" and r["name"] in libres - titulaires][:2]


# ---------------------------------------------------------------------------
# Points
# ---------------------------------------------------------------------------
def reserve(etat) -> int:
    """Points à garder : aucun, sauf dans les dernières mises à jour, où l'on arrive juste aux 10 qui passent en entier."""
    tour, tours = etat.get("tour"), etat.get("tours")
    return max(REPORT - PAR_JOUR * (tours - tour), 0) if tour and tours else 0


def section_points(etat, a_placer: int, attente: str, recrues: int = 0, deja: int = 0, deux_saisons: bool = False) -> str:
    """« Points » : combien il en reste, combien garder et pourquoi. `attente` : pourquoi rien n'est à placer aujourd'hui ; `recrues` à payer,
    `deja` : points déjà mis sur elles, `deux_saisons` : elles signent la saison prochaine, sa dotation compte aussi."""
    points, garde, tour, tours = etat.get("points"), reserve(etat), etat.get("tour"), etat.get("tours")
    res = ["## Recrutement : les points", "", "| Il te reste | À garder | À placer aujourd'hui | Gain par jour |", "|---|---|---|---|",
           f"| {'⬜' if points is None else f'{points} sur {POINTS_MAX}'} | {garde} | {a_placer} | {PAR_JOUR} |", ""]
    if attente:
        res.append(attente)
    elif garde:
        res.append(f"Fin de saison (mise à jour {tour} sur {tours}) : {REPORT} points au plus passent en entier dans la saison suivante, le reste est "
                   "divisé par deux.")
    else:
        res.append(f"Rien à garder : {REPORT} points au plus passent dans la saison suivante, et ils se referont tout seuls dans les {REPORT // PAR_JOUR} "
                   "derniers jours. D'ici là, un point donné tôt compte plus qu'un point donné tard.")
    if recrues and points is not None and tour and tours:
        besoin, reste = recrues * COUT_RECRUE, PAR_JOUR * (tours - tour)
        total = deja + points + reste + (DOTATION if deux_saisons else 0)
        parts = [f"{deja} déjà mis" if deja else "", f"{points} en main", f"{reste} à venir cette saison", f"environ {DOTATION} la saison prochaine" if deux_saisons else ""]
        res += ["", f"Le compte : {s(recrues, 'recrue')} à {COUT_RECRUE} points en moyenne = {besoin} ; {', '.join(p for p in parts if p)} = {total}. "
                    + ("Ça suffit." if total >= besoin else f"Il en manquera {besoin - total} : les dernières recrues auront moins de points.")]
    return "\n".join(res)


def repartir(points: int, choix: list) -> dict:
    """{nom: points d'aujourd'hui} : chaque recrue, dans l'ordre, jusqu'à CONTACTS_JUNIOR au total ; ce qui reste à parts égales."""
    mises, choix = {}, [c for c in choix if not hors_portee(c)]
    for c in choix:
        m = min(max(CONTACTS_JUNIOR - (c.get("contacts") or 0), 0), points)
        if m >= CONTACTS_MIN or (m and c.get("contacts")):
            mises[c["prospect"]] = m
            points -= m
    servis = [c["prospect"] for c in choix if mises.get(c["prospect"]) or c.get("contacts")]
    for i, nom in enumerate(servis):
        part = points // len(servis) + (1 if i < points % len(servis) else 0)
        if part:
            mises[nom] = mises.get(nom, 0) + part
    return mises


# ---------------------------------------------------------------------------
# Cibles d'une saison sans bourse libre : les juniors d'aujourd'hui (HS JR, JC FR)
# ---------------------------------------------------------------------------
def grand(b) -> bool:
    return b.get("pos") in ("PF", "C")


# u 30/12 : « s'il y a déjà quelqu'un en High et qu'il n'est pas de notre région, quasi impossible de faire un High » et « combien de High
# dans ma région, dans une autre ? ». Coût : environ 7 fois « Low » (2 à 7 contacts dans la région, 10 à 15 dehors), observé sur un seul joueur
# (hardwood-recrutement 02).
POINTS_HIGH = {True: (14, 49), False: (70, 105)}


def hors_portee(b) -> bool:
    return b.get("state") not in REGION_PROCHE and (b.get("teams_high") or 0) >= 1


def simulation_high(d) -> list:
    juniors = [b for b in d["board"] if b["class"] in JUNIORS and (b.get("pot") or 0) >= 12]
    res = ["## Recrutement : combien de High par saison", "",
           "Estimation : le coût pour arriver à « High » n'a été observé que sur un joueur. Hors région avec une équipe déjà à « High », je ne propose "
           "pas la recrue (ta règle).", "",
           f"| Où | Points par recrue | Recrues menées à High avec les {DOTATION} points d'une saison | Juniors à potentiel 12 et plus sans équipe à High |",
           "|---|---|---|---|"]
    for region, nom in ((True, "Notre région"), (False, "Ailleurs")):
        bas, haut = POINTS_HIGH[region]
        peu, beaucoup = DOTATION // haut, DOTATION // bas
        libres = sum(1 for b in juniors if (b.get("state") in REGION_PROCHE) == region and not b.get("teams_high"))
        res.append(f"| {nom} | {bas} à {haut} | {peu if peu == beaucoup else f'{peu} à {beaucoup}'} | {libres} |")
    return res


def cibles(d, ligne) -> tuple:
    """(recrues, postes sans nom Counter) : autant que de places, au poste de ceux qui partent, classes selon le plan. Les recrues déjà
    suivies d'abord ; puis USA Central, potentiel 12 et plus (seuil « cible » de gold.hw_recruit_board), niveau d'aujourd'hui."""
    besoin, pris = besoin_par_poste(d, ligne), Counter()
    classes = Counter({c: sum(ligne["types"][t] for t in types) for c, types in JUNIORS.items()})
    juniors = [b for b in d["board"] if b["class"] in JUNIORS]
    choix = sorted((b for b in juniors if b.get("contacts")), key=lambda b: (-b["contacts"], b["prospect"]))[:ligne["places"]]
    for b in choix:
        pris[groupe(b["pos"])] += 1
        classes[b["class"]] -= 1
    libres = [b for b in juniors if not b.get("contacts") and (b.get("stars") or 0) < 4 and (b.get("teams_interested") or 0) <= EQUIPES_MAX
              and not hors_portee(b) and (not grand(b) or float(b.get("height_m") or 0) >= GRAND_MIN_M)]
    # la région d'abord, puis le potentiel, puis le moins d'équipes déjà dessus (u 30/12), puis le niveau
    libres.sort(key=lambda b: (b.get("state") in REGION_PROCHE, (b["pot"] or 0) >= 12, -(b.get("teams_high") or 0),
                               -(b.get("teams_interested") or 0), b["si"] or 0), reverse=True)
    manque = Counter()
    while len(choix) + sum(manque.values()) < ligne["places"]:
        ouverts = [g for g in GROUPES if pris[g] + manque[g] < besoin[g]]
        if not ouverts:                                 # trop de recrues suivies au même poste
            break
        g = max(ouverts, key=lambda g: (besoin[g] / (pris[g] + 1), g == "Grand"))
        du_poste = [b for b in libres if groupe(b["pos"]) == g]
        b = next((b for b in du_poste if classes[b["class"]] > 0), du_poste[0] if du_poste else None)
        if b is None:
            manque[g] = besoin[g] - pris[g]
            continue
        libres.remove(b)
        choix.append(b)
        pris[g] += 1
        classes[b["class"]] -= 1
    return choix, +manque


def fr(x) -> str:
    return "?" if x is None else f"{float(x):.2f}".rstrip("0").rstrip(".").replace(".", ",")


def raison(b) -> str:
    n = b.get("teams_interested")
    return ", ".join(x for x in ("déjà suivie" if b.get("contacts") else "", f"grand de {fr(b.get('height_m'))} m" if grand(b) else "", f"potentiel {b.get('pot')}", f"niveau {b.get('si')}",
                                 f"{b.get('state') or '?'}{' (notre région)' if b.get('state') in REGION_PROCHE else ''}",
                                 "personne d'autre dessus" if n == 0 else f"{s(n, 'équipe')} dessus" if n else "",
                                 "hors région avec une équipe déjà à High : quasi impossible, n'ajoute rien" if hors_portee(b) else "") if x)


def section_cibles(d, ligne, choix, manque, mises, connu=True) -> str:
    """« Les recrues » : une ligne par recrue. `connu` : faux tant que l'export Recruiting du jour manque (points du jour en ⬜)."""
    n = ligne["places"]
    res = [f"## Recrutement : les recrues de {nom_saison(d, ligne['rang'])}", "",
           f"Aucune bourse libre la saison prochaine : les points vont à ceux qui arriveront en {nom_saison(d, ligne['rang'])} ({s(n, 'place')}). "
           "HS JR = avant-dernière année de lycée ; JC FR = première année de junior college.", "",
           "| Recrue | Poste | Classe | Points déjà mis | À ajouter aujourd'hui | Pourquoi |", "|---|---|---|---|---|---|"]
    for b in choix:
        m = mises.get(b["prospect"])
        res.append(f"| {b['prospect']} | {b['pos']} | {b['class']} | {b.get('contacts') or 0} | {f'+{m} 🔁' if m else '0' if connu else '⬜'} | {raison(b)} |")
    if mises and any(b["prospect"] not in mises and not b.get("contacts") for b in choix):
        res += ["", "Celles qui restent à 0 passent avec les prochains points."]
    if manque:
        res += ["", "Il manque encore un nom pour : " + ", ".join(f"{g} ({k})" for g, k in manque.items()) + "."]
    return "\n".join(res)


def prochaine_depense(points, derniere_maj: dt.datetime, seuil: int) -> dt.datetime:
    """Mise à jour où le solde aura de nouveau `seuil` points."""
    return derniere_maj + dt.timedelta(days=max(-(-(seuil - (points or 0)) // PAR_JOUR), 1))

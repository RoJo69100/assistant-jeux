"""Présentation de la fiche FMP demandée le 30/12 au soir : actions, compos avec toute la tactique, joueurs en couleurs,
entraînement (type, %, poste), scouts jour par jour, stade et finances. Tous les tableaux de joueurs suivent l'ordre de la
page Entraînement du jeu. Un club à la fois ; la page les enchaîne, Chomelix puis Ben Ahmed.

Sources : manuel du jeu (guide) pour les poids par poste et les matrices des styles (lus sur ses graphiques, à ±0,1),
pressing, capitaine et tireurs ; pages Composition, Entraînement, joueurs, Académie et économie capturées.
Choisis ici : poste visé, seuils des couleurs, côté privilégié, minutes des remplacements, qui vendre.
Test : pipelines/test_fiche_fmp_vue.py.
"""
import html
import re
import statistics

import fiche_fmp as f
import fiche_fmp_joueur as joueurs
import fiche_html_teamsoccer as commun

PRINCIPALE, U23 = 9054, 11567
NOMS_EQUIPES = {PRINCIPALE: "Cows", U23: "Calf", 10380: "Donkey", 11486: "Filly"}
JEUNES = {U23, 11486}  # équipes U23

# ---------------------------------------------------------------- poste visé et note attendue
SKILLS = ("End", "Vit", "Mar", "Tac", "Tec", "Pas", "Pos", "Cen", "Têt", "Tir", "Tdl")
FAMILLE = dict(End="phy", Vit="phy", Mar="def", Tac="def", Pos="def", Tec="mil", Pas="mil", Cen="mil", Têt="att", Tir="att", Tdl="att")
_POIDS = {"DC": (.7, .8, 1, 1, .5, .6, 1, .2, 1, .2, .3), "DMC": (1, .5, .8, .8, .7, .8, 1, .2, .7, .3, .5),
          "MC": (1, .5, .5, .5, 1, 1, 1, .3, .5, .5, .5), "OMC": (1, .5, .3, .3, 1, 1, .8, .3, .5, .8, .8),
          "FC": (.7, .7, .2, .2, .7, .7, .7, .4, 1, 1, 1), "DL": (.8, .8, .9, .9, .6, .5, .7, .7, .7, .3, .4),
          "DML": (.9, .9, .7, .7, .7, .6, .7, .9, .4, .3, .5), "ML": (.9, 1, .4, .4, .8, .8, .7, 1, .3, .5, .5),
          "OML": (.8, 1, .2, .2, .9, .7, .7, 1, .4, .7, .7)}
_POIDS.update({p[:-1] + "R": v for p, v in list(_POIDS.items()) if p.endswith("L")})
MOTS = {"Exceptionnel": 25, "Excellent": 23, "Très bon": 20.5, "Bon": 18, "Moyen": 15, "Faible": 12, "Bas": 10, "Très Bas": 8}
ECART_CONVERSION = 10  # points de note attendue : au-dessus, un autre poste que les siens vaut la conversion (moins de 19 ans)

# types d'entraînement : numéro du jeu → libellé du bouton
TYPES = {0: "Std", 1: "For", 2: "Déf", 3: "Arr", 4: "Mdf", 5: "Mil", 6: "Men", 7: "Ail", 8: "Tir", 9: "Fin", 10: "Std (G)", 11: "Phy (G)", 12: "Réf (G)"}
TYPE_POSTE = {"DC": 2, "DL": 3, "DR": 3, "DMC": 4, "DML": 4, "DMR": 4, "MC": 5, "ML": 7, "MR": 7, "OML": 7, "OMR": 7, "OMC": 6, "FC": 9}
CODE_POSTE = {v: k for k, v in f.POSTES.items()}


def postes_favoris(pfp: str) -> list:
    """« FCOMRL » → ['FC', 'OMR', 'OML'] : la ou les dernières lettres sont le pied, pas un poste."""
    t, out = pfp or "", []
    if t.startswith("GK"):
        return ["GK"]
    while t:
        m = re.match(r"(FC|OM|DM|D|M)([CRL]*)", t)
        if not m or not m.group(0):
            break
        ligne, cotes, t = m.group(1), m.group(2), t[m.end():]
        if ligne == "FC":
            out.append("FC")
            continue
        if not t:  # fin de chaîne : la ou les dernières lettres donnent le pied
            cotes = cotes[:-2] if cotes.endswith(("RL", "LR")) and len(cotes) > 2 else cotes[:-1]
        out += [ligne + c for c in cotes]
    return out or ["MC"]


def attendue(j: dict, poste: str):
    """Note au poste quand le potentiel sera atteint : familles du rapport, calées sur le potentiel général. None si inconnu."""
    cats = {k: MOTS.get(j.get(c)) for k, c in (("phy", "phy"), ("def", "def"), ("mil", "mil"), ("att", "att"))}
    if j.get("potentiel") is None or None in cats.values() or poste not in _POIDS:
        return round(j["potentiel"] * 10) if j.get("potentiel") is not None else None
    w = _POIDS[poste]
    brut = sum(p * cats[FAMILLE[s]] for p, s in zip(w, SKILLS)) / sum(w)
    return round(10 * (brut + j["potentiel"] - sum(cats.values()) / 4))


def poste_vise(j: dict, age: int, notes: dict, pf_en_cours: str = None, type_actuel: int = None) -> str:
    """Meilleure note attendue parmi ses postes et celui qu'il apprend déjà ; la note actuelle départage."""
    siens = postes_favoris(j.get("poste"))
    if siens == ["GK"]:
        return "GK"
    candidats = siens + ([pf_en_cours] if pf_en_cours and pf_en_cours not in siens else [])
    valeur = lambda p: (attendue(j, p) or 0, notes.get(p, 0))  # noqa: E731
    mieux = max(candidats, key=valeur)
    if age < 19 and j.get("potentiel") is not None:
        autre = max(TYPE_POSTE, key=valeur)
        if (attendue(j, autre) or 0) - (attendue(j, mieux) or 0) >= ECART_CONVERSION:
            return autre
    note_de = lambda p: attendue(j, p) if attendue(j, p) is not None else notes.get(p, 0)  # noqa: E731
    deja = [p for p in candidats if TYPE_POSTE.get(p) == type_actuel and note_de(p) >= note_de(mieux) - 5]
    return max(deja, key=valeur) if deja else mieux


def explosion(j: dict, age: int) -> str:
    """Manuel : l'explosion dure 3 ans à partir de l'âge annoncé par le scout."""
    m = re.search(r"(<?)(\d+)", str(j.get("bloom") or "").partition("(")[2])
    if not m:
        return "?"
    debut = int(m.group(2)) - (1 if m.group(1) else 0)
    if age < debut:
        return f"à venir ({debut} ans)"
    return f"en cours (jusqu'à {debut + 3} ans)" if age < debut + 3 else "passée"


# ---------------------------------------------------------------- couleurs
COULEURS = (("🟣", "future star"), ("🔵", "crack"), ("🟢", "bon"), ("🟡", "moyen"), ("🔴", "rien à faire"))


def palier(valeur, reference: float) -> str:
    """Couleur d'un joueur : note attendue (jeune) ou actuelle comparée à la médiane du onze des Cows."""
    if valeur is None:
        return ""
    ecart = valeur - reference
    return "🟣" if ecart >= 40 else "🔵" if ecart >= 25 else "🟢" if ecart >= 5 else "🟡" if ecart >= -10 else "🔴"


def teinte(mot: str) -> str:
    v = MOTS.get(mot)
    if v is None:
        return "?"
    return ("🟣 " if v >= 25 else "🔵 " if v >= 23 else "🟢 " if v >= 18 else "🟡 " if v >= 15 else "🔴 ") + mot


def note8(x: str) -> str:
    if not x:
        return "?"
    n = int(x[0])
    return ("🟢 " if n >= 7 else "🔴 " if n <= 3 else "") + x


def trier(noms: list, ordre: list) -> list:
    """Ordre de la page Entraînement du jeu ; un nom absent de la page va à la fin."""
    rang = {n: i for i, n in enumerate(ordre)}
    return sorted(noms, key=lambda n: (rang.get(n, len(rang)), n))


def ordre_entrainement(texte: str) -> list:
    """Noms dans l'ordre affiché par la page Entraînement."""
    return [n.strip() for n in re.findall(r"\t\s*([^\t\n\d][^\t\n]*?)(?:U23|U18)?\t\d{4}\t", texte)]


# ---------------------------------------------------------------- composition et tactique
def _place_de(poste: str) -> str:
    """Libellé de banc d'un poste favori."""
    return next((lib for lib, postes in LIGNE_BANC.items() if poste in postes), "MC")


def effectifs(compos: dict, equipes: dict) -> dict:
    """Chaque composition ne garde que les joueurs de l'équipe selon la page Entraînement (plus récente) ;
    un joueur arrivé depuis la capture est ajouté en tribune avec les notes de son ancienne composition."""
    connus = {i["id"]: i for c in compos.values() for i in f._joueurs(c)}
    out = {}
    for equipe, compo in compos.items():
        copie = dict(compo)
        for cle in ("field", "reserves", "tribune"):
            copie[cle] = [p for p in compo.get(cle) or [] if equipes.get(p.get("info", p)["id"], equipe) == equipe]
        presents = {i["id"] for i in f._joueurs(copie)}
        arrives = [i for i, e in equipes.items() if e == equipe and i not in presents and i in connus]
        copie["tribune"] = copie["tribune"] + [{"info": connus[i]} for i in arrives]
        out[equipe] = copie
    return out


def composer(compo: dict, equipe: int, fiches: dict, noms: dict, ages: dict) -> dict:
    """Cows : note au poste et forme. Calf : moitié note actuelle, moitié note attendue (faire jouer les futurs) ;
    un moins de 16 ans d'avenir hors des 17 prend la place de banc la plus faible."""
    copie = dict(compo)
    for cle in ("field", "reserves", "tribune"):
        joueurs_ = []
        for p in compo.get(cle) or []:
            i = dict(p.get("info", p))
            j = fiches.get(noms.get(i["id"]))
            if equipe in JEUNES and j:
                gardien = postes_favoris(j.get("poste")) == ["GK"]
                i["allRatings"] = {k: (v + (attendue(j, k) or v)) / 2 if (k == "GK") == gardien else v
                                   for k, v in (i.get("allRatings") or {}).items()}
            joueurs_.append({"info": i})
        copie[cle] = joueurs_
    c = f.composer(copie)
    reelles = {i["id"]: i for i in f._joueurs(compo)}
    if equipe in JEUNES:
        pris = {l["id"] for l in c["onze"] + c["banc"]}
        jeunes = [i for i in reelles.values() if i["id"] not in pris and ages.get(i["id"], 99) < 16 and not i.get("injuried")
                  and ((fiches.get(noms.get(i["id"])) or {}).get("potentiel") or 0) >= joueurs.A_DEVELOPPER]
        for i in jeunes:
            poste = postes_favoris((fiches[noms[i["id"]]]).get("poste"))[0]
            melange = {x.get("info", x)["id"]: x.get("info", x)["allRatings"] for k in ("field", "reserves", "tribune") for x in copie[k]}
            places = [l for l in c["banc"] if ages.get(l["id"], 0) >= 16 and l["poste"] != "GK"]
            if places:
                min(places, key=lambda l: max(melange[l["id"]].values())).update(id=i["id"], change=True, poste=_place_de(poste))
    par_poste = lambda l: (l["poste"].split()[0] if " " not in l["poste"] else l["poste"].split()[0] + "L")  # noqa: E731
    for l in c["onze"] + c["banc"]:
        i = reelles[l["id"]]
        l["note"] = (i.get("allRatings") or {}).get(par_poste(l), i.get("rating"))
        l["forme"] = i.get("form")
    return c


LIGNE_BANC = {"GK": ("GK",), "DC": ("DC",), "D aile": ("DL", "DR"), "MC": ("MC", "DMC", "OMC"), "M aile": ("ML", "MR", "OML", "OMR"),
              "DM aile": ("DML", "DMR"), "FC": ("FC",)}
VOISINS = {"DC": ("DC", "DMC", "DL", "DR"), "MC": ("MC", "DMC", "OMC", "ML", "MR"), "D aile": ("DL", "DR", "DML", "DMR", "DC"),
           "M aile": ("ML", "MR", "OML", "OMR", "MC"), "FC": ("FC", "OMC")}
MINUTES = (60, 65, 70, 70, 75, 75)
FORME_PLEINE = 19  # Cows : un titulaire à cette forme ou plus ne sort pas sur un nouvel ordre


def remplacements(c: dict, ordres: list, ages: dict, valeur=None, forme_max: float = 99) -> list:
    """[(minute, id sort, id entre, poste, nouveau)] : les ordres saisis encore valables restent ; chaque autre remplaçant de champ
    sort le titulaire de sa zone le moins frais sous `forme_max` (`valeur` : le moins prometteur) ; un moins de 17 ans entre à 60'."""
    onze, banc = {l["id"]: l for l in c["onze"]}, {l["id"]: l for l in c["banc"]}
    out, sortis, entres = [], set(), set()
    for o in ordres or []:
        x = o.get("order") or o.get("info", {}).get("order") or {}
        if x.get("type") == 0 and x.get("idin") in banc and x.get("idout") in onze:
            out.append((x.get("coTime"), x["idout"], x["idin"], onze[x["idout"]]["poste"], False))
            sortis.add(x["idout"])
            entres.add(x["idin"])
    libres = [l for l in c["banc"] if l["id"] not in entres and l["poste"] != "GK"]
    libres.sort(key=lambda l: ages.get(l["id"], 99))
    for l in libres:
        zone = VOISINS.get(l["poste"], LIGNE_BANC.get(l["poste"], (l["poste"],)))
        cibles = [t for t in c["onze"] if t["id"] not in sortis and t["poste"] in zone and ages.get(t["id"], 99) >= 17
                  and float(t["forme"] or 0) < forme_max]
        if not cibles or len(out) >= 6:
            continue
        cible = min(cibles, key=lambda t: (zone.index(t["poste"]) > 2, valeur(t) if valeur else float(t["forme"] or 0)))
        minute = 60 if ages.get(l["id"], 99) < 17 else MINUTES[len(out)]
        out.append((minute, cible["id"], l["id"], cible["poste"], True))
        sortis.add(cible["id"])
    return sorted(out, key=lambda r: r[0])


# matrices du manuel (graphiques « gain par style ») : attaque Vit Tac Tec Pas Pos Cen Têt Tdl ; défense Vit Mar Tac Pos Têt
def _m(**k):
    return k


ZONES = {"DC": "DC", "DMC": "DC", "DL": "DW", "DR": "DW", "DML": "DW", "DMR": "DW", "MC": "MC", "OMC": "MC", "ML": "MW", "MR": "MW",
         "OML": "MW", "OMR": "MW", "FC": "FC"}
_AV = ("MC", "MW", "FC")
ATTAQUE = {
    "Passes en profondeur": {"DC": _m(Tec=.9, Pas=.8, Tdl=.35), "DW": _m(Vit=.2, Tec=.65, Pas=.75, Cen=.2, Tdl=.35), "MC": _m(Tec=.85, Pas=1, Pos=.2),
                             "MW": _m(Vit=.35, Tec=.55, Pas=.85, Cen=.45), "FC": _m(Vit=.2, Tac=.45, Tec=.2, Pas=.2, Pos=.55, Têt=.55)},
    "Passes courtes": {"DC": _m(Tec=.9, Pas=.75, Pos=.45), "DW": _m(Tec=.65, Pas=.75, Pos=.45, Cen=.35), "MC": _m(Tec=.75, Pas=.9, Pos=.45),
                       "MW": _m(Tec=.55, Pas=.85, Pos=.35, Cen=.45), "FC": _m(Vit=.2, Tec=.55, Pas=.55, Pos=.55, Têt=.35)},
    "Passes longues": {"DC": _m(Tec=.55, Pas=.65, Tdl=.9), "DW": _m(Vit=.2, Tec=.35, Pas=.45, Cen=.2, Tdl=.9), "MC": _m(Vit=.2, Tec=.55, Pas=.65, Tdl=.75),
                       "MW": _m(Vit=.2, Tec=.55, Pas=.45, Cen=.2, Tdl=.75), "FC": _m(Vit=.2, Tec=.55, Pas=.35, Pos=.55, Têt=.55)},
    "Contre-Attaques": {z: _m(Vit=.75, Tec=.55, Pas=.55, Pos=.35) for z in ("DC", "DW", "MC", "MW")},
    "Attaque par les ailes": {"DC": _m(Vit=.45, Tec=.35, Pas=.65, Pos=.2, Cen=.55), "DW": _m(Vit=.55, Tec=.35, Pas=.45, Pos=.35, Cen=.55),
                              "MC": _m(Vit=.75, Tec=.45, Pas=.65, Cen=.35), "MW": _m(Vit=.75, Tec=.35, Pas=.45, Cen=.65),
                              "FC": _m(Vit=.55, Tec=.35, Pos=.55, Têt=.75)},
}
ATTAQUE["Contre-Attaques"]["FC"] = _m(Vit=.75, Tec=.35, Pos=.55, Têt=.55)
_D4 = _m(Mar=.55, Tac=.55, Pos=.55, Têt=.55)
DEFENSE = {
    "Passes en profondeur": {"DC": _D4, "DW": _D4, "MC": _m(Mar=.75, Tac=.65, Pos=.75), "MW": _m(Vit=.2, Mar=.75, Tac=.55, Pos=.55),
                             "FC": _m(Mar=.75, Tac=.85, Pos=.55)},
    "Passes courtes": {"DC": _m(Mar=.55, Tac=.35, Pos=.75, Têt=.55), "DW": _m(Vit=.35, Mar=.55, Tac=.85, Pos=.45), "MC": _m(Mar=.75, Tac=.65, Pos=.75),
                       "MW": _m(Vit=.35, Mar=.75, Tac=.55, Pos=.55), "FC": _m(Mar=.75, Tac=.85, Pos=.55)},
    "Passes longues": {"DC": _D4, "DW": _D4, **{z: _m(Vit=.55, Mar=.55, Tac=.55, Pos=.55) for z in _AV}},
    "Contre-Attaques": {"DC": _D4, "DW": _D4, **{z: _m(Vit=.85, Mar=.55, Tac=.75) for z in _AV}},
    "Attaque par les ailes": {"DC": _m(Mar=.55, Tac=.2, Pos=.55, Têt=.85), "DW": _D4, **{z: _m(Vit=.55, Mar=.85, Tac=.75) for z in _AV}},
}
STYLE_CODE = {0: "Varié", 8: "Contre-Attaques"}  # codes vus sur les pages Composition
COTE_CODE = {0: "Équilibré", 6: "Ailes"}
ECART_STYLE = 0.3  # point sur 20 : en dessous, on ne change pas de style


def scores_styles(titulaires: list) -> dict:
    """titulaires = [(poste, capacités ×10)] → {style: moyenne /20 des compétences que le style demande, attaque et défense}."""
    out = {}
    for style in ATTAQUE:
        vals = []
        for poste, cap in titulaires:
            zone = ZONES.get(poste)
            if not zone or not cap:
                continue
            moy = [sum(p * cap[s] for s, p in m[style][zone].items()) / sum(m[style][zone].values()) / 10 for m in (ATTAQUE, DEFENSE)]
            vals.append(sum(moy) / 2)
        out[style] = round(statistics.mean(vals), 1) if vals else 0
    return out


def style_conseille(scores: dict, actuel: str) -> str:
    mieux = max(scores, key=scores.get)
    return mieux if scores[mieux] - scores.get(actuel, scores[mieux] - ECART_STYLE) >= ECART_STYLE else actuel


def cote_conseille(onze: list) -> str:
    """Ailes si les milieux de côté valent au moins ceux de l'axe."""
    moy = lambda postes: statistics.mean([l["note"] for l in onze if l["poste"] in postes] or [0])  # noqa: E731
    return "Ailes" if moy(("ML", "MR", "OML", "OMR")) >= moy(("MC", "DMC", "OMC")) else "Équilibré"


# manuel « Capitaines et tireurs » : poids Tec, Cen, Tir (finition), Tdl ; bonus « coups de pied arrêtés » 4/4 = +82,5 %
TIREURS = (("Corners et coups francs", "ckick", 3, dict(Tec=.44, Cen=.34, Tdl=.22)), ("Coups francs directs", "dkick", 3, dict(Tec=.4, Tir=.4, Tdl=.2)),
           ("Penaltys", "pkick", 5, dict(Tec=.4, Tir=.6)))


def tireurs(onze: list, fiches: dict, noms: dict, poids: dict, n: int) -> list:
    def valeur(i):
        j = fiches.get(noms.get(i)) or {}
        cap = j.get("capacites") or {}
        pha = int((j.get("pha") or "1")[0])
        return sum(p * cap.get(s, 0) for s, p in poids.items()) * (1 + 0.275 * (pha - 1))
    champ = [l["id"] for l in onze if l["poste"] != "GK"]
    return sorted(champ, key=valeur, reverse=True)[:n]


def capitaines(onze: list, fiches: dict, noms: dict) -> list:
    """Manuel : leadership d'abord, puis professionnalisme et personnalité ; inconnu en dernier."""
    n8 = lambda x: int(x[0]) if x else 0  # noqa: E731
    def valeur(i):
        j = fiches.get(noms.get(i)) or {}
        return n8(j.get("lead")), n8(j.get("pro")), n8(j.get("perso"))
    return sorted((l["id"] for l in onze), key=valeur, reverse=True)[:2]


# ---------------------------------------------------------------- page
FONDS = (("c1", "#d9b8ff"), ("c2", "#a9d1ff"), ("c3", "#bfe6bf"), ("c4", "#ffe9a3"), ("c5", "#ff9d9d"))
CSS = ("".join(f"td.{c}{{background:{fond};color:#101418}}" for c, fond in FONDS)
       + "td.chg{outline:2px solid var(--chg-fg);outline-offset:-2px}"
         "nav{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0;position:sticky;top:0;background:var(--bg);padding:8px 0}"
         "nav a{padding:4px 10px;border:1px solid var(--line);border-radius:4px;background:var(--card);color:inherit;text-decoration:none}"
         ".legende{flex-basis:100%;display:flex;flex-wrap:wrap;gap:6px;font-size:.85em}"
         ".legende span{padding:2px 8px;border-radius:4px}"
         + "".join(f".legende .{c}{{background:{fond};color:#101418}}" for c, fond in FONDS)
         + ".legende .chg-ex{outline:2px solid var(--chg-fg);outline-offset:-2px}"
         ".rang{flex-basis:100%;display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:.9em}.rang b{min-width:6.5em}"
         "h1{scroll-margin-top:170px}h2{scroll-margin-top:170px}.tw{overflow-x:auto}td{white-space:nowrap}")
CLASSES = {"🟣": "c1", "🔵": "c2", "🟢": "c3", "🟡": "c4", "🔴": "c5"}


def page(texte: str) -> tuple:
    """Rendu commun, cases colorées (un rond en tête de case donne la couleur) et un onglet par préfixe de titre."""
    brut, n = commun.page(texte, "Fiche FMP", f.DESCRIPTION, css=CSS)
    brut = re.sub(r"<td( class=\"chg\")?>(🟣|🔵|🟢|🟡|🔴) ?",
                  lambda m: f'<td class="{CLASSES[m.group(2)]}{" chg" if m.group(1) else ""}">', brut)
    tete, *parts = brut.split("<h2")
    menus, morceaux, avant = {}, [], tete
    for i, part in enumerate(parts):
        clubs = re.findall(r"<h1>(.*?)</h1>", avant)  # le dernier « # FMP <club> — … » lu avant ce titre
        club = html.unescape(clubs[-1]).removeprefix("FMP ").split(" — ")[0] if clubs else ""
        titre = html.unescape(re.sub(r"<[^>]+>", "", part.split(">", 1)[1].split("</h2>")[0]))
        menus.setdefault(club, {}).setdefault(titre.split(" — ")[0], f"p{i}")
        morceaux.append(f'<h2 id="p{i}"{part}')
        avant += part
    rangs = "".join(f'<div class="rang"><b>{html.escape(club)}</b>'
                    + "".join(f'<a href="#{a}">{html.escape(nom)}</a>' for nom, a in menu.items()) + "</div>"
                    for club, menu in menus.items())
    legende = "".join(f'<span class="{CLASSES[rond]}">{sens}</span>' for rond, sens in COULEURS)
    nav = ("<nav>" + rangs + f'<div class="legende">{legende}<span class="chg-ex">cerclé rouge : à changer</span></div></nav>\n')
    return tete + nav + "".join(morceaux), n


def tableau(titre: str, entetes: tuple, lignes: list) -> list:
    out = [f"## {titre}", "", "| " + " | ".join(entetes) + " |", "|" + "---|" * len(entetes)]
    return out + ["| " + " | ".join(str(x) for x in l) + " |" for l in lignes] + [""]


# ---------------------------------------------------------------- données → fiche
def fiche(d: dict, heure: str) -> str:
    """d = compos {équipe: composition reçue}, train (page Entraînement, données), ordre (noms), fiches {nom: fiche joueur},
    club (données lues de l'équipe première), jour (date ISO), calendrier (lignes), club_nom, equipes (première, U23), releves."""
    principale, u23 = d.get("equipes", (PRINCIPALE, U23))
    club_nom, nom_1 = d.get("club_nom", "Chomelix"), NOMS_EQUIPES[principale]
    fiches, ordre = d["fiches"], d["ordre"]
    entraines = d["train"]["gkList"] + d["train"]["plList"]
    noms = {p["id"]: p["fullName"] for p in entraines}
    ages = {p["id"]: p["age"]["years"] for p in entraines}
    notes = {}
    for compo in d["compos"].values():
        for i in f._joueurs(compo):
            notes[i["id"]] = i.get("allRatings") or {}
            noms.setdefault(i["id"], f"{i.get('name')}. {i.get('lastName')}")
    rang = {n: k for k, n in enumerate(ordre)}
    cle = lambda i: (rang.get(noms.get(i), len(rang)), noms.get(i, ""))  # noqa: E731

    # compositions
    compos = effectifs(d["compos"], {p["id"]: p["teamID"] for p in entraines})
    c = {e: composer(compo, e, fiches, noms, ages) for e, compo in compos.items()}
    reference = statistics.median([l["note"] for l in c[principale]["onze"]])
    dans_17 = {l["id"] for e in c for g in ("onze", "banc") for l in c[e][g]}

    # un passage par joueur, dans l'ordre du jeu : couleur, poste visé, réglages d'entraînement, vente
    infos, train_md, ventes, salaires, changes = {}, [], [], 0, 0
    for p in sorted(entraines, key=lambda p: cle(p["id"])):
        i, age, s = p["id"], p["age"]["years"], p["trainingSetts"]
        j = fiches.get(p["fullName"]) or {"poste": None, "potentiel": None, "age": age}
        pf_cours = f.POSTES.get(s.get("actualTrainingFP")) if s.get("actualTrainingFP") is not None else None
        n = notes.get(i) or {}
        vise = poste_vise(j, age, n, pf_cours, s.get("trainingType"))
        actuelle = n.get(vise, p.get("rating"))
        att = attendue(j, vise)
        att = max(att, actuelle) if att is not None and actuelle is not None else att
        couleur = palier(att if age < 24 and att is not None else actuelle, reference)
        vendre = p["teamID"] in c and i not in dans_17 and age >= 18 and (age >= 30 or couleur == "🔴" or couleur == "🟡" and age >= 21)
        if vendre:
            ventes.append(p["fullName"])
            salaires += j.get("salaire") or 0
        infos[i] = dict(age=age, j=j, vise=vise, couleur=couleur, vendre=vendre, equipe=p["teamID"], note=actuelle, forme=p.get("form"))
        pot = j.get("potentiel")

        # réglages d'entraînement : type, %, poste
        typ = s.get("trainingType")
        neuf_type = typ if vise == "GK" or age >= 29 else TYPE_POSTE[vise]
        neuf_pc = 110 if age < 29 else 100
        principal = postes_favoris(j.get("poste"))[0]
        neuf_pf = vise if vise not in ("GK", principal) and age < 24 and (pot or 0) >= joueurs.A_DEVELOPPER else pf_cours
        lib = lambda x: TYPES.get(x, f"type {x}")  # noqa: E731
        case = lambda neuf, vieux: f"🔁 {neuf} (avant {vieux})" if neuf != vieux else str(neuf)  # noqa: E731
        ligne = (f"{couleur} {p['fullName']}".strip(), case(lib(neuf_type), lib(typ)), case(f"{neuf_pc} %", f"{s.get('percentage')} %"),
                 case(neuf_pf or "aucun", pf_cours or "aucun"), sum((p.get("training") or [])[:11]),
                 f"{actuelle} → {att if att is not None else '?'}", explosion(j, age) if age < 24 else "—", NOMS_EQUIPES.get(p["teamID"], "?"))
        changes += any(x.startswith("🔁") for x in ligne[1:4])
        train_md.append(ligne)

    colore = lambda i, change=False: " ".join(x for x in (infos.get(i, {}).get("couleur"), "🔁" if change else "", noms[i]) if x)  # noqa: E731
    a_faire, compos_md = [], []
    for equipe in (principale, u23):
        nom_eq = NOMS_EQUIPES[equipe]
        if equipe not in c:
            compos_md += [f"## Compos — {nom_eq}", "", f"Composition de {nom_eq} pas reçue : titulaires, forme et tactique inconnus, "
                          "aucune vente proposée dans cette équipe.", ""]
            a_faire.append(("🟧 IMPORTANT", "Export", f"Ouvre la page Composition de {club_nom} {nom_eq}"))
            continue
        compo, comp = compos[equipe], c[equipe]
        actuels_onze = {p.get("info", p)["id"] for p in compo.get("field") or []}
        actuels_banc = {p.get("info", p)["id"] for p in compo.get("reserves") or []}
        lignes, entrants = [], 0
        for groupe, liste, avant in (("Titulaire", comp["onze"], actuels_onze), ("Remplaçant", comp["banc"], actuels_banc)):
            for l in sorted(liste, key=lambda l: cle(l["id"])):
                entrants += l["id"] not in avant
                lignes.append((groupe, l["poste"], colore(l["id"], l["id"] not in avant), l["note"], l["forme"]))
        hors = [(i, x) for i, x in infos.items() if x["equipe"] == equipe and i not in dans_17]
        for i, x in sorted(hors, key=lambda t: (t[1]["vendre"], cle(t[0]))):
            lignes.append(("🔴 À vendre" if x["vendre"] else "Réserve", x["vise"], colore(i), x["note"], x["forme"] or "—"))
        compos_md += tableau(f"Compos — {nom_eq}, effectif", ("Rôle", "Poste", "Joueur", "Note", "Forme"), lignes)

        onze = comp["onze"]
        tac, forme = compo.get("tactics") or {}, statistics.mean(float(l["forme"] or 0) for l in onze)
        style_a = STYLE_CODE.get(tac.get("type"), f"code {tac.get('type')}")
        cote_a = COTE_CODE.get(tac.get("side"), f"code {tac.get('side')}")
        scores = scores_styles([(l["poste"], (fiches.get(noms[l["id"]]) or {}).get("capacites")) for l in onze])
        style, cote = style_conseille(scores, style_a), cote_conseille(onze)
        pres = 40 if forme >= 18 else 0
        ordres = [o.get("info", o) for o in compo.get("corders") or []]
        paliers = ", ".join(f"{o['order']['fpin']} % à {o['order']['coTime']}'" for o in ordres if o.get("order", {}).get("type") == 2)
        rouge = lambda neuf, vieux: f"🔁 {neuf}" if str(neuf) != str(vieux) else str(neuf)  # noqa: E731
        reglages = [("Pressing au coup d'envoi", rouge(f"{pres} %", f"{tac.get('pres')} %"), f"forme moyenne {forme:.1f}".replace(".", ",")),
                    ("Pressing en cours de match", paliers or "aucun", "déjà saisi" if paliers else "—"),
                    ("Style de jeu", rouge(style, style_a),
                     " · ".join(f"{k} {v}".replace(".", ",") for k, v in sorted(scores.items(), key=lambda x: -x[1]))),
                    ("Côté privilégié", rouge(cote, cote_a), "milieux de côté contre milieux axiaux")]
        ro = compo.get("rorders") or {}
        liste = lambda cle_: [ro.get(cle_, {}).get(str(k)) for k in range(len(ro.get(cle_) or {}))]  # noqa: E731
        cap = capitaines(onze, fiches, noms)
        roles = [("Capitaine, puis vice", cap, liste("captn"))] + [(lib, tireurs(onze, fiches, noms, poids, n), liste(k)) for lib, k, n, poids in TIREURS]
        for lib, neuf, vieux in roles:
            reglages.append((lib, rouge(", ".join(noms[i] for i in neuf), ", ".join(noms.get(i, "?") for i in vieux)), "dans cet ordre"))
        compos_md += tableau(f"Compos — {nom_eq}, tactique et tireurs", ("Réglage", "À mettre", "Pourquoi"), reglages)
        promesse = lambda t: attendue(fiches.get(noms.get(t["id"])) or {}, t["poste"]) or t["note"]  # noqa: E731
        rempl = remplacements(comp, ordres, ages, *((promesse,) if equipe in JEUNES else (None, FORME_PLEINE)))
        compos_md += tableau(f"Compos — {nom_eq}, remplacements programmés", ("Minute", "Sort", "Entre", "Poste"),
                             [(f"{m}'", noms[s], ("🔁 " if neuf else "") + noms[e], p) for m, s, e, p, neuf in rempl] or [("—", "—", "—", "—")])
        n_tac = sum(r[1].startswith("🔁") for r in reglages) + sum(r[4] for r in rempl)
        a_faire.append(("🟧 IMPORTANT", "Composition", f"{nom_eq} : {entrants} joueurs à changer dans les 17, onglet Compos"))
        a_faire.append(("🟧 IMPORTANT", "Tactique", f"{nom_eq} : {n_tac} réglages ou remplacements à changer, onglet Compos"))

    # joueurs : talents et mental, sans répéter ce que disent les compos et l'entraînement
    colonnes = ("Joueur", "Âge", "Poste visé", "Potentiel /25", "Phy", "Déf", "Mil", "Att", "Pro", "Leader", "Perso", "Santé", "Scouter")
    joueurs_md = []
    for equipe in (principale, u23):
        lignes = []
        for i, x in infos.items():
            if x["equipe"] != equipe:
                continue
            j, age, pot = x["j"], x["age"], x["j"].get("potentiel")
            scouter = "oui" if age < 24 and joueurs.a_envoyer(dict(j, rapports=j.get("rapports", [])), d["club"].get("scouts") or []) else "non"
            lignes.append((colore(i), age, x["vise"], f"{x['couleur']} {pot}".strip() if pot is not None else "?",
                           *(teinte(j.get(k)) for k in ("phy", "def", "mil", "att")), *(note8(j.get(k)) for k in ("pro", "lead", "perso", "sante")), scouter))
        joueurs_md += tableau(f"Joueurs — {NOMS_EQUIPES[equipe]} ({len(lignes)})", colonnes, lignes)
    joueurs_md += ["Couleurs : " + ", ".join(f"{rond} {sens}" for rond, sens in COULEURS)
                   + f" (note attendue avant 24 ans, actuelle ensuite, comparée à {reference:.0f}, la médiane du onze des Cows). "
                     "La note attendue est mon estimation d'après le rapport du scout.", ""]
    joueurs_md[-2] = joueurs_md[-2].replace("des Cows", f"des {nom_1}")

    # scouts
    scouts = d["club"].get("scouts") or []
    import fiche_fmp_club as fc  # noqa: PLC0415
    pretes = [{"nom": r["nom"], "potentiel": r["note"], "age": r["age"], "poste": r["poste"]}
              for r in d["club"].get("recrues") or [] if r["note"] >= fc.ENGAGER]
    # statut « Disponible d'ici 1 jour » : ne vaut que pour une page Académie du jour
    frais = (d["club"].get("dates") or {}).get("scouts") == d["jour"]
    occupes = tuple(s["name"] for s in scouts if frais and s.get("libre") is False)
    jours, plan = planning(scouts, fiches, {p["fullName"]: p["age"]["years"] for p in entraines}, d["jour"], occupes=occupes, recrues=tuple(pretes))
    aujourdhui = f"{d['jour'][8:10]}/{d['jour'][5:7]}"
    scouts_md = tableau("Scouts — qui envoyer, jour par jour", ("Jour", *(s.split()[-1] for s in jours)),
                        [(jour, *("🔁 " + x if x != "—" and jour == aujourdhui else x for x in ligne)) for jour, ligne in plan]) if jours else []
    if not plan or plan[0][0] != aujourdhui:
        scouts_md = scouts_md[:1] + ["", "Aujourd'hui : tous tes scouts sont déjà partis.", ""] + scouts_md[2:]
    club = d["club"]
    if scouts:
        scouts_md += ["## Scouts — en recruter", "", recrutement(scouts, club.get("scouts_max")), ""]
    else:
        scouts_md = ["## Scouts — liste", "", "Page Académie pas reçue : scouts inconnus.", ""]
    recrues = club.get("recrues")
    if recrues:
        import fiche_fmp_club as fc  # noqa: PLC0415
        section = fc.academie_section(club_nom, recrues)
        section[0] = f"## Scouts — académie, {len(recrues)} jeunes proposés"
        scouts_md += section

    # stade et finances
    argent = []
    if club.get("stade"):
        import fiche_fmp_club as fc  # noqa: PLC0415
        eq = f"{club_nom} {nom_1}"
        parties = (fc.stade(eq, club["stade"], club.get("supporters")), fc.finances(eq, club.get("finances") or {}),
                   fc.structures(eq, club["structures"]) if club.get("structures") else [])
        for lignes, titre in zip(parties, ("stade", "semaine", "infrastructures")):
            argent += [f"## Stade et finances — {titre}"] + lignes[1:] if lignes else []
    argent += tableau("Stade et finances — sur le long terme", ("Sujet", "Action", "Je me trompe si"), long_terme(club, ventes, salaires))

    a_faire.append(("🟧 IMPORTANT", "Entraînement", f"{changes} joueurs à régler (type, %, poste), onglet Entraînement"))
    if jours and plan and plan[0][0] == aujourdhui:
        a_faire.append(("🟧 IMPORTANT", "Académie/Draft", "Scouts du jour : " + (" ; ".join(
            f"{s.split()[-1]} → {x}" for s, x in zip(jours, plan[0][1]) if x != "—") or "aucun libre") ))
    if scouts:
        a_faire.append(("🟩 SUIVI", "Académie/Draft", "Recruter des scouts : ouvre la Page des Scouts depuis Académie"))
    if recrues:
        import fiche_fmp_club as fc  # noqa: PLC0415
        bons = [consigne_recrue(r, jours, plan) for r in pretes]
        a_faire.append(("🟧 IMPORTANT" if bons else "🟩 SUIVI", "Académie/Draft", "Engager : " + ", ".join(bons) if bons
                        else f"Académie : {len(recrues)} jeunes proposés, aucun à engager (sous {fc.ENGAGER}/25)"))
    if ventes:
        a_faire.append(("🟩 SUIVI", "Transferts", f"Proposés à la vente (ton accord d'abord) : {', '.join(ventes)}"))
    kine = f.kine(compos[principale])
    if kine:
        a_faire.append(("🟩 SUIVI", "Entraînement", f"{nom_1}, kiné : " + ", ".join(f"{x} (forme {v})" for x, v in kine)))

    out = [f"# FMP {club_nom} — fiche du {heure}", "", "Cases cerclées de rouge : à changer."
           + (f" Pages lues : {d['releves']}." if d.get("releves") else ""), ""]
    out += tableau("À faire", ("Priorité", "Catégorie", "Action"), a_faire)
    out += compos_md + joueurs_md
    out += tableau("Entraînement — dans l'ordre du jeu", ("Joueur", "Type", "%", "Poste entraîné", "Gain semaine", "Note → attendue", "Explosion", "Équipe"), train_md)
    out += ["Gain semaine : dixièmes de point gagnés au dernier entraînement. 100 % à partir de 29 ans : plus de gain après cet âge "
            "(manuel), 110 % ne ferait que baisser la forme.", ""]
    out += scouts_md + argent + [x.replace("## Calendrier des 7 jours", "## Calendrier — 7 jours") for x in d.get("calendrier", [])]
    return "\n".join(out) + "\n"


DOMAINES = (("psy", "mental (Psy)"), ("mid", "milieu (Mil)"), ("def", "défense (Déf)"), ("att", "attaque (Att)"),
            ("phy", "physique (Phy)"), ("blo", "développement (Blo)"))


def recrutement(scouts: list, maxi: int = None) -> str:
    """Où chercher : les domaines où le moins de scouts dépassent 20."""
    forts = {cle: sum((s.get(cle) or 0) > 20 for s in scouts) for cle, _ in DOMAINES}
    peu = [lib for cle, lib in DOMAINES if forts[cle] == min(forts.values())]
    place = f"{len(scouts)} sur {maxi} possibles" if maxi else f"{len(scouts)} scouts, maximum inconnu"
    if maxi and len(scouts) >= maxi:
        return f"Non : {place}."
    return (f"Oui : {place}. Cherche d'abord un fort en {' et en '.join(peu[:2])} : {min(forts.values())} au-dessus de 20 aujourd'hui. "
            "Ouvre « Aller à la Page des Scouts » et je choisis.")


def long_terme(club: dict, ventes: list, salaires: int) -> list:
    """[(sujet, action, ce qui me donnerait tort)] d'après le stade, la semaine comptable et les chantiers."""
    nb = lambda n: f"{n:,}".replace(",", " ")  # noqa: E731
    places = (((club.get("stade") or {}).get("stadium") or {}).get("stands") or {}).get("tot", 0)
    fans = (club.get("supporters") or {}).get("count", 0)
    fin, sem = club.get("finances") or {}, (club.get("finances") or {}).get("week") or {}
    fixe = sum(sem.get(k, 0) for k in ("spo", "tlv", "mar", "wag", "mai"))
    out = []
    if places and fans:
        plein = fans > places
        out.append(("Stade", f"Agrandir à étudier : {nb(fans)} supporters pour {nb(places)} places" if plein
                    else f"Ne rien agrandir : {nb(places)} places pour {nb(fans)} supporters", "le rapport supporters / places change"))
        if not plein:
            out.append(("Abonnements", "Nouvelle saison : peu d'abonnements (environ −20 % par place) tant que le stade n'est pas plein",
                        "stade plein à chaque match"))
    if sem:
        recette = (fin.get("lastWeek") or {}).get("tic", 0)
        avis = ("rien construire avant un bilan de semaine positif" if fixe < 0
                else f"le club gagne sans compter les matchs, caisse {nb(sem.get('cas', 0))}")
        out.append(("Finances", f"Hors billetterie : {'+' if fixe > 0 else ''}{nb(fixe)} par semaine ; un match à domicile a rapporté "
                    f"{nb(recette)} ; {avis}", "le bilan de la semaine change de signe"))
    infra = club.get("structures") or {}
    noms = {"academy": "Académie", "training": "Entraînement", "medical": "Centre médical", "physio": "Kiné", "marketing": "Merchandising",
            "other": "Nourriture et boissons"}
    chantiers = {k.strip("#").lower(): v for k, v in (infra.get("build") or {}).items()}
    if chantiers:
        out.append(("Infrastructures", "En cours : " + ", ".join(f"{noms.get(k, k)} niveau {v['nextLevel']} dans {v['daysToComplete']} j"
                                                              for k, v in chantiers.items()), "un chantier est annulé"))
    elif fixe > 0 and infra.get("structures"):
        niveaux = {k: v for k, v in infra["structures"].items() if k in noms}
        bas = [noms[k] for k, v in niveaux.items() if v == min(niveaux.values())]
        out.append(("Infrastructures", f"Prochain chantier : {' puis '.join(bas)} (niveau {min(niveaux.values())}, le plus bas)",
                    "la caisse ne couvre pas le coût"))
    if ventes:
        out.append(("Salaires", f"Vendre les {len(ventes)} joueurs « à vendre » : {nb(salaires)} de salaires en moins par semaine",
                    "un de ces joueurs devient nécessaire"))
    return out


def consigne_recrue(r: dict, scouts: list, plan: list) -> str:
    """« Nom (entraînement X 110 %, scout Y le jj/mm) » : engager sans dire quoi faire ensuite ne sert à rien."""
    poste = postes_favoris(r["poste"])[0]
    entrainement = "Réf (G)" if poste == "GK" else TYPES[TYPE_POSTE[poste]]
    scout = next((f"scout {s.split()[-1]} le {jour}" for jour, ligne in plan for s, x in zip(scouts, ligne) if x == r["nom"]),
                 "aucun scout à prévoir")
    return f"{r['nom']} (entraînement {entrainement} 110 %, {scout})"


def choisir_entrainement(pages: list, equipe: int) -> dict:
    """La première page (la plus récente) qui porte les joueurs de ce club ; une page d'un autre club n'est jamais prise."""
    return next(p for p in pages if any(j["teamID"] == equipe for j in p["gkList"] + p["plList"]))


def choisir_ordre(ordres: list, noms: set) -> list:
    """Ordre affiché qui nomme le plus de joueurs du club."""
    return max(ordres, key=lambda o: len(noms & set(o)), default=[])


def planning(scouts: list, fiches: dict, ages: dict, jour: str, jours: int = 6, occupes: tuple = (), recrues: tuple = ()) -> tuple:
    """(noms des scouts utiles, [(jour, [joueur par scout])]) : un joueur par scout et par jour, les meilleurs jeunes d'abord,
    4 rapports au plus ; un scout dont un rapport porte la date du jour a déjà servi."""
    import datetime as dt  # noqa: PLC0415
    suivis = [dict(j, rapports=list(j.get("rapports", []))) for n, j in fiches.items()
              if ages.get(n, 99) < 21 and (j.get("potentiel") or 0) >= joueurs.A_DEVELOPPER]
    faible = lambda j: j.get("pro") is not None and int(j["pro"][0]) <= 3  # noqa: E731
    suivis.sort(key=lambda j: (faible(j), -j["potentiel"], j["nom"]))
    uses = {s for j in fiches.values() for s, le in (j.get("dates") or {}).items() if le == jour}
    attente = [dict(r, rapports=[]) for r in recrues]
    plan = []
    for k in range(jours):
        ligne = {}
        prises = uses | set(occupes) if k == 0 else set()
        for r in attente[:]:  # une recrue à engager passe d'abord : un scout chacune
            nom = next((n for n in joueurs.a_envoyer(r, scouts) if n not in prises and n not in ligne), None)
            if nom:
                ligne[nom] = r["nom"]
                attente.remove(r)
        for s in scouts:
            nom = s["name"]
            if nom in prises or nom in ligne:
                continue
            cible = next((j for j in suivis if nom in joueurs.a_envoyer(j, scouts)), None) or next(
                (j for j in suivis if len(set(j["rapports"])) < joueurs.ASSEZ and nom not in j["rapports"]), None)
            if cible:
                ligne[nom] = cible["nom"]
                cible["rapports"].append(nom)
        date = dt.date.fromisoformat(jour) + dt.timedelta(days=k)
        if ligne:
            plan.append((f"{date:%d/%m}", ligne))
    utiles = [s["name"] for s in scouts if any(s["name"] in l for _, l in plan)]
    return utiles, [(j, [l.get(s, "—") for s in utiles]) for j, l in plan]

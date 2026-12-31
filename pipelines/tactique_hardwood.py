#!/usr/bin/env python
"""Hardwood, écran Game Tactics recopié dans la fiche : « Game Start », puis « Half Time Adjustments ».

30/12 (utilisateur : « tu devrais reproduire les games start half time adjustement avec les parametres et si tu veux les changer tu les changes
dans la fiche » ; « game tactics tout est colle, dur a lire jai besoin de plus de precision ») : un réglage par ligne, avec sa valeur ; la
case à changer porte 🔁 et dit l'ancienne valeur. Une valeur que la page exportée ne donne pas reste ⬜.

Mi-temps : le jeu a cinq ajustements au plus et n'applique que le PREMIER dont la condition est remplie (hardwood-tactique 02). Un
ajustement placé après un autre qui contient déjà sa condition ne s'applique donc jamais : ordre_voulu() le remonte juste avant.
"""
import re

NOMBRE_AJUSTEMENTS = 5
# champ de la page -> clé ; « threshold-1l » porte sa lettre après le numéro
CHAMPS = {"trigger": ("ttype-", ""), "lower_threshold": ("threshold-", "l"), "upper_threshold": ("threshold-", "u"), "pace": ("pace-", ""),
          "emphasis": ("emphasis-", ""), "zone_pct": ("zone-", ""), "pressure_pct": ("pressure-", ""), "extend": ("extended-", ""),
          "sub_mode": ("sub_mode-", "")}
# lu en texte, sans conversion : un ajustement vide ne doit pas faire échouer la lecture des autres
SQL_AJUSTEMENTS = ("select b as block, " + ", ".join(f"max(v) filter (where name = '{avant}' || b || '{apres}') as {cle}" for cle, (avant, apres) in CHAMPS.items()) +
                   " from (select x->>'name' as name, coalesce(x->>'text', x->>'value') as v from silver.hw_pages p cross join silver.hw_own o, "
                   "jsonb_array_elements(p.fields) x where p.page_type = 'game_tactics_id' and p.url_id = o.team_id) f "
                   f"cross join generate_series(1, {NOMBRE_AJUSTEMENTS}) b group by b order by b")

EMPHASIS = {"I": "très intérieur", "i": "intérieur", "~": "équilibré", "o": "extérieur", "O": "très extérieur"}
# réglage -> ce qu'il fait, en quelques mots (hardwood-tactique 02)
EXPLIQUE = {"Pace": "vitesse du jeu, de -5 (lent) à +5 (rapide)", "Inside/Outside Emphasis": "où on tire : I et i dedans, o et O dehors",
            "Zone %": "part de défense en zone", "Pressure %": "part de défense en pressing", "Extend": "défense de -5 (sous le panier) à +5 (loin du panier)",
            "Man % (reste)": "part en individuelle : le reste, calculé par le jeu", "Substitution Mode": "comment les titulaires se reposent"}
MESURES = {"points in the paint": "points marqués dans la raquette", "3-pointers made": "tirs à 3 points réussis", "personal fouls": "fautes",
           "opponent points in the paint": "points de l'adversaire dans la raquette", "opponent 3-pointers made": "tirs à 3 points de l'adversaire"}


def entier(v):
    try:
        return int(str(v).replace("+", "").replace("%", "").strip())
    except ValueError:
        return None


def mode(v) -> str:
    return re.sub(r"staggered|\s", "", str(v or "").lower())


def montre(v) -> str:
    return "?" if v is None else (f"+{v}" if isinstance(v, int) and v > 0 else str(v))


def valeur(nom, v) -> str:
    """Une valeur comme sur l'écran, avec son sens entre parenthèses quand le signe seul ne dit rien (« o » : u 30/12)."""
    if v is None or str(v).strip() == "":
        return "⬜"
    if nom.endswith("Emphasis"):
        return f"{v} ({EMPHASIS[v]})" if v in EMPHASIS else str(v)
    if "%" in nom:
        return f"{entier(v)} %" if entier(v) is not None else str(v)
    n = entier(v)
    return montre(n) if n is not None else str(v)


def case(nom, actuel, voulu, change) -> str:
    """« +2 au lieu de 0 🔁 » : la case rouge dit aussi ce qu'il y a aujourd'hui dans le jeu."""
    if not change:
        return valeur(nom, voulu)
    ancien = valeur(nom, actuel).split(" (")[0]
    return f"{valeur(nom, voulu)}{'' if ancien == '⬜' else f' au lieu de {ancien}'} 🔁"


def game_start(rangs, motif, a_changer) -> str:
    """Section « Game Start ». `rangs` : [(réglage, actuel, voulu, change)] ; `a_changer` : faux si la saisie est déjà faite aujourd'hui."""
    return "\n".join(["## Game Tactics : Game Start (début du match)", "", "| Réglage | À avoir | Ce que ça règle |", "|---|---|---|",
                      *[f"| {nom} | {case(nom, actuel, voulu, change and a_changer and nom != 'Man % (reste)')} | {EXPLIQUE[nom]} |"
                        for nom, actuel, voulu, change in rangs], "", f"Pourquoi : {motif}."])


# ---------------------------------------------------------------------------
# Half Time Adjustments
# ---------------------------------------------------------------------------
def actif(a) -> bool:
    return str(a.get("trigger") or "").strip().lower() not in ("", "none", "inactive")


def bornes(a) -> tuple:
    """(bas, haut) d'un ajustement de mi-temps : « >=  -10 » / « none » -> (-10, inf)."""
    bas, haut = (re.search(r"-?\d+", str(a.get(k) or "")) for k in ("lower_threshold", "upper_threshold"))
    return (int(bas[0]) if bas else float("-inf"), int(haut[0]) if haut else float("inf"))


def _contient(large, etroit) -> bool:
    """Tout ce qui remplit `etroit` remplit déjà `large` (même mesure)."""
    (a, b), (c, d) = bornes(large), bornes(etroit)
    return large["trigger"] == etroit["trigger"] and a <= c and d <= b


def ajustements_morts(ajustements) -> list:
    """[(ajustement qui ne part jamais, celui qui passe avant)]."""
    res, vus = [], []
    for a in sorted((a for a in ajustements if actif(a)), key=lambda x: x.get("block") or 0):
        avant = next((v for v in vus if _contient(v, a)), None)
        if avant:
            res.append((a, avant))
        vus.append(a)
    return res


def ordre_voulu(ajustements) -> list:
    """Les ajustements actifs dans l'ordre où ils peuvent tous servir : un ajustement masqué remonte juste avant celui qui le masque.
    Deux conditions identiques : rien ne les sépare, l'ordre reste."""
    res = []
    for a in sorted((a for a in ajustements if actif(a)), key=lambda x: x.get("block") or 0):
        i = next((i for i, v in enumerate(res) if _contient(v, a) and bornes(v) != bornes(a)), len(res))
        res.insert(i, a)
    return res


# Seuils bas de l'ordre validé le 29/12 (n° 1 puis n° 2). Un seuil lu avec le signe contraire est une faute de saisie à dire,
# jamais un ordre à réarranger autour d'elle (31/12 : « -20 » saisi pour « 20 », les deux lignes échangées).
SEUILS_VALIDES = (20, -10)


def signes_inverses(ajustements) -> list:
    """[(ajustement lu, seuil validé)] : le seuil bas est l'opposé d'un seuil validé qui, lui, n'est plus nulle part."""
    actifs = [a for a in sorted(ajustements, key=lambda x: x["block"]) if actif(a)]
    lus = {bornes(a)[0] for a in actifs}
    return [(a, -bornes(a)[0]) for a in actifs if -bornes(a)[0] in SEUILS_VALIDES and -bornes(a)[0] not in lus
            and bornes(a)[0] not in SEUILS_VALIDES]


def gardes(ajustements, seuils) -> bool:
    """L'utilisateur garde ces réglages : les seuils lus sont ceux qu'il a dit vouloir garder."""
    return bool(seuils) and [bornes(a)[0] for a in sorted(ajustements, key=lambda x: x["block"]) if actif(a)] == list(seuils)


def seuil(a) -> str:
    bas, haut = bornes(a)
    return " et ".join(x for x in (f"≥ {bas}" if bas != float("-inf") else "", f"≤ {haut}" if haut != float("inf") else "") if x) or "sans seuil"


def _ecart(n) -> str:
    return "à égalité" if n == 0 else f"{'devant' if n > 0 else 'derrière'} de {abs(n)}"


def quand(a) -> str:
    """La condition en français : « on mène de 20 points ou plus à la mi-temps »."""
    bas, haut = bornes(a)
    trigger = str(a.get("trigger") or "").strip()
    if trigger.lower() != "point differential":
        return f"{MESURES.get(trigger.lower(), trigger)} : {seuil(a)}"
    if haut == float("inf"):
        return ("toujours" if bas == float("-inf") else f"on mène de {bas} points ou plus" if bas > 0 else "on mène ou on est à égalité" if bas == 0
                else f"on mène, ou on perd de {-bas} points au plus")
    if bas == float("-inf"):
        return (f"on perd de {-haut} points ou plus" if haut < 0 else "on perd ou on est à égalité" if haut == 0
                else f"on perd, ou on mène de {haut} points au plus")
    return f"on est entre {_ecart(bas)} et {_ecart(haut)}"


LIGNES = (("Threshold Type", "trigger"), ("Lower Threshold", "lower_threshold"), ("Upper Threshold", "upper_threshold"), ("Pace", "pace"),
          ("Inside/Outside Emphasis", "emphasis"), ("Zone %", "zone_pct"), ("Pressure %", "pressure_pct"), ("Extend", "extend"),
          ("Substitution Mode", "sub_mode"))


def _ecran(nom, v) -> str:
    """Valeur telle que l'écran l'écrit ; « >=  -10 » → « ≥ -10 »."""
    if nom.endswith("Threshold"):
        return re.sub(r"\s+", " ", str(v or "⬜")).replace(">=", "≥").replace("<=", "≤").strip()
    return str(v or "⬜") if nom == "Threshold Type" else valeur(nom, v)


def _man(a) -> str:
    zone, pression = entier(a.get("zone_pct")), entier(a.get("pressure_pct"))
    return "⬜" if None in (zone, pression) else f"{100 - zone - pression} %"


def half_time(ajustements, a_changer=True, garde=False) -> str:
    """Section « Half Time Adjustments » : une colonne par ajustement, dans l'ordre à avoir ; en rouge, ce qui change de place.
    `a_changer` : faux si l'échange est déjà saisi (la page exportée montre encore l'ancien ordre)."""
    tete = ["## Game Tactics : Half Time Adjustments (mi-temps)", ""]
    if not any(a.get("trigger") for a in ajustements):
        return "\n".join([*tete, "⬜ Pas lus : la dernière page Game Tactics exportée ne les montre pas."])
    par_numero = {a["block"]: a for a in ajustements}
    enregistres = [a for a in sorted(ajustements, key=lambda x: x["block"]) if actif(a)]
    fautes = {a["block"]: v for a, v in signes_inverses(ajustements)}
    # réglages gardés ou seuil au signe inversé : les colonnes restent celles de l'écran, rien ne change de place
    voulus = ([dict(a, lower_threshold=f">= {fautes[a['block']]}") if a["block"] in fautes and not garde else a for a in enregistres]
              if garde or fautes else ordre_voulu(ajustements))
    if not voulus:
        return "\n".join([*tete, "Aucun ajustement réglé : la seconde mi-temps se joue avec les réglages du Game Start."])
    numeros = [a["block"] for a in enregistres]
    res = tete + ["| Réglage | " + " | ".join(f"n° {n}" for n in numeros) + " |", "|---|" + "---|" * len(numeros),
                  "| **Il s'applique si** | " + " | ".join(("" if i == 0 else "sinon, si ") + quand(a) for i, a in enumerate(voulus)) + " |"]
    for nom, cle in LIGNES:
        cases = []
        for n, a in zip(numeros, voulus):
            nouveau, ancien = _ecran(nom, a.get(cle)), _ecran(nom, par_numero[n].get(cle))
            avant = "" if ancien == "⬜" else f" au lieu de {ancien.split(' (')[0]}"
            cases.append(nouveau if nouveau in (ancien, "⬜") or not a_changer else f"{nouveau}{avant} 🔁")
        res.append(f"| {nom} | " + " | ".join(cases) + " |")
        if nom == "Extend":
            res.append("| Man % (reste, calculé par le jeu) | " + " | ".join(_man(a) for a in voulus) + " |")
    libres = [str(n) for n in range(1, NOMBRE_AJUSTEMENTS + 1) if n not in numeros]
    if libres:
        res += ["", f"n° {', '.join(libres)} : Inactive."]
    if fautes and not garde and a_changer:
        res += ["", "Pourquoi : un seuil est lu avec le signe contraire de celui validé ; aucun autre réglage ne change."]
    elif voulus != enregistres and a_changer:
        mort, avant = ajustements_morts(ajustements)[0]
        res += ["", f"Pourquoi : à la mi-temps le jeu prend le premier ajustement dont la condition est vraie et ignore les suivants ; avec « {seuil(avant)} » "
                    f"placé avant, « {seuil(mort)} » ne sert jamais."]
    elif len(voulus) > 1:
        res += ["", "À la mi-temps le jeu prend le premier ajustement dont la condition est vraie et ignore les suivants."]
    return "\n".join(res)


def phrase_mi_temps(ajustements) -> str:
    """La ligne du que-faire : l'échange à faire, la fiche montre les cases. Vide si l'ordre est bon."""
    enregistres = [a for a in sorted(ajustements, key=lambda x: x["block"]) if actif(a)]
    fautes = signes_inverses(ajustements)
    if fautes:
        return "Game Tactics, Half Time Adjustments : " + " ; ".join(
            f"n° {a['block']}, Lower Threshold lu « ≥ {bornes(a)[0]} » : mets {v}, rien d'autre ne change" for a, v in fautes)
    voulus = ordre_voulu(ajustements)
    if voulus == enregistres:
        return ""
    mort, avant = ajustements_morts(ajustements)[0]
    return (f"Game Tactics, Half Time Adjustments : mets « {seuil(mort)} » en n° {avant['block']} et « {seuil(avant)} » en n° "
            f"{enregistres[voulus.index(avant)]['block']}, chacun avec ses réglages (cases rouges de la fiche)")

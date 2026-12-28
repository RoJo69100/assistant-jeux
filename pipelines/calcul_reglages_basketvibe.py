"""Réglages calculés sur nos tirs mesurés (28/12/2026, utilisateur : « comment tu as choisi Off. focus, Rôle, Tir, à l'arrache ? tu n'as pas
quelque chose pour faire ça correctement ? »). Fonctions pures, sauf effets_mesures (lit le dernier relevé docs/etudes/mesures-tactique-*.md).

Points attendus = somme, quart par quart, des tirs de chaque joueur × ses points par tir.
- Tirs d'un joueur : moyenne + effet mesuré d'un cran de Rôle et d'Off. focus ; le total de l'équipe ne bouge pas (un tir de plus pour l'un =
  un tir de moins pour les autres).
- Part de tirs à 3 : elle suit le cran de Tir. Points par tir à 2 et à 3 : les siens sur 60 jours, ramenés vers la moyenne du jeu tant qu'il a
  peu tiré (a_priori).
Un réglage du preset ne change que si le gain est presque sûr (probabilite_min) et utile (gain_min point par match), de `crans_max` crans au
plus à la fois. Valeurs : basketvibe.yaml, fiche_ligue.calcul. Test : python -I pipelines/test_calcul_reglages_basketvibe.py
"""
import math
import re
from pathlib import Path

ETUDES = Path(__file__).resolve().parent.parent / "docs" / "etudes"
NOMS = ("Off. focus", "Rôle", "Tir")
_NB = r"([+-]\d+(?:\.\d+)?)"


def effets_mesures(dossier=ETUDES) -> dict:
    """Dernier relevé de la tactique : {"jour", "role", "focus" (tirs / 36 min par cran), "zones": {zone: (réussite à 2, réussite à 3 adverses)}} ;
    {} si aucun relevé lisible (les valeurs du yaml servent alors)."""
    for f in sorted(Path(dossier).glob("mesures-tactique-*.md"), reverse=True):
        t = f.read_text(encoding="utf-8")
        m = re.search(rf"^tirs/36 \| {_NB} \[[^\]]*\] ?\*? \| {_NB} \[", t, re.M)
        if not m:
            continue
        zones = {z: (float(a), float(b)) for z, a, b in re.findall(rf"^zone (Perimeter|Rim) \|[^|]*\|[^|]*\| {_NB} \[[^\]]*\] \| {_NB} \[", t, re.M)}
        return {"jour": f.name[17:27], "role": float(m.group(1)), "focus": float(m.group(2)), "zones": zones}
    return {}


def regle_zone(Z: dict, effets: dict) -> dict:
    """Règle de zone avec les bascules du dernier relevé : Perimeter dès que les tirs à 3 perdus pèsent plus que les tirs à 2 rendus, Rim dans
    l'autre sens ; bornées par le yaml (zone.mesure). Relevé absent ou effets du mauvais signe : seuils du yaml."""
    M, z = Z.get("mesure"), (effets or {}).get("zones") or {}
    if not M or not Z.get("seuils") or "Perimeter" not in z or "Rim" not in z:
        return Z
    (p2, p3), (r2, r3) = z["Perimeter"], z["Rim"]
    if not (p2 > 0 > p3 and r2 < 0 < r3):
        return Z
    borne = lambda x, b: round(min(max(x, b[0]), b[1]), 3)  # noqa: E731
    return {**Z, "seuils": {"perimeter": borne(2 * p2 / (2 * p2 - 3 * p3), M["perimeter"]), "rim": borne(-2 * r2 / (3 * r3 - 2 * r2), M["rim"]),
                            "source": f"calculé sur les effets mesurés le {effets['jour'][8:]}/{effets['jour'][5:7]} (docs/etudes/mesures-tactique-{effets['jour']}.md)"}}


def attendu(j: dict, C: dict):
    """((points par tir à 2, variance), (points par tir à 3, variance)) ramenés vers la moyenne du jeu ; None sans tir en base."""
    a = j.get("adresse") or {}
    if not a.get("t2") and not a.get("t3"):
        return None
    P, res = C["a_priori"], []
    for v, r, t, moy in ((2, "r2", "t2", P["p2"]), (3, "r3", "t3", P["p3"])):
        n = float(a.get(t) or 0) + P["tirs"]
        e = (v * float(a.get(r) or 0) + P["tirs"] * moy) / n
        s = min(max(e / v, 0.01), 0.99)
        res.append((e, v * v * s * (1 - s) / n))
    return tuple(res)


def _sur(ecart: float, variance: float) -> float:
    """Probabilité que l'écart soit du bon côté de zéro."""
    return 0.5 * (1 + math.erf(abs(ecart) / math.sqrt(2 * variance))) if variance > 0 else 1.0


def _par_tir(e, tir, C):
    x = float(C["part3"][tir])
    return (1 - x) * e[0][0] + x * e[1][0], (1 - x) ** 2 * e[0][1] + x * x * e[1][1]


def _volume(reg, C, effets):
    """Tirs / 36 min à ces crans d'Off. focus et de Rôle (3 = moyenne), jamais sous tirs36_min."""
    f, r = (float((effets or {}).get(k) or C["effets"][k]) for k in ("focus", "role"))
    return max(float(C["tirs36_min"]), C["tirs36"] + f * (reg[0] - 3) + r * (reg[1] - 3))


def points(cinq: dict, quarts: list, reg: dict, E: dict, C: dict, effets=None) -> float:
    """Points au tir attendus par match ; un joueur sans tir en base compte à la moyenne du jeu."""
    P = C["a_priori"]
    moy, total = ((P["p2"], 0), (P["p3"], 0)), 0.0
    for q in quarts:
        v = {n: _volume(reg[n], C, effets) for n in cinq[q].values()}
        s = sum(v.values())
        total += sum(v[n] / s * C["tirs_equipe"] / len(quarts) * _par_tir(E.get(n) or moy, reg[n][2], C)[0] for n in v)
    return total


def ajuster(donnees: dict, cfg: dict, cinq: dict, reg: dict, fige=()) -> tuple:
    """(réglages, [{nom, reglage, avant, apres, gain, sur}]) : preset corrigé là où nos tirs le contredisent. `fige` : joueurs dont Off. focus et
    Rôle sont déjà décidés (leurre et relais). Sans `calcul` au yaml ou sans tirs en base : preset tel quel."""
    import reglages_ligue_basketvibe as rg
    C, R = cfg["fiche"].get("calcul"), cfg["fiche"]["reglages"]
    par_nom, quarts = {j["nom"]: j for j in donnees["joueurs"]}, cfg["tactique"]["quarts"]
    E = {n: e for n, j in par_nom.items() if C and (e := attendu(j, C))}
    if not E:
        return reg, []
    eff, reg, faits = donnees.get("effets"), dict(reg), []
    alignes = sorted({n for q in quarts for n in cinq[q].values()} & set(E))

    def essais(n, i):
        a = reg[n][i]
        haut = rg.plafond_tir(par_nom[n], R) if i == 2 else 5
        return [(*reg[n][:i], v, *reg[n][i + 1:]) for v in range(max(1, a - C["crans_max"]), min(max(haut, a), a + C["crans_max"]) + 1) if v != a]

    for i in (2, 1, 0):  # le Tir d'abord : il change les points par tir que Rôle et Off. focus multiplient
        for n in alignes:
            if i < 2 and n in fige:
                continue
            base = points(cinq, quarts, reg, E, C, eff)
            gain, mieux = max(((points(cinq, quarts, {**reg, n: v}, E, C, eff) - base, v) for v in essais(n, i)), default=(0, None))
            if mieux is None or gain < C["gain_min"]:
                continue
            if i == 2:
                sur = _sur(E[n][0][0] - E[n][1][0], E[n][0][1] + E[n][1][1])
            else:  # plus ou moins de ballons : ce joueur contre la moyenne de ceux qui jouent avec lui
                autres = [_par_tir(E[x], reg[x][2], C)[0] for q in quarts if n in cinq[q].values() for x in cinq[q].values() if x != n and x in E]
                e, var = _par_tir(E[n], reg[n][2], C)
                sur = _sur(e - sum(autres) / len(autres), var) if autres else 0.0
            if sur >= C["probabilite_min"]:
                faits.append({"nom": n, "reglage": NOMS[i], "avant": reg[n][i], "apres": mieux[i], "gain": gain, "sur": sur})
                reg[n] = mieux
    return reg, faits


def _v(x, signe="+") -> str:
    return f"{x:{signe}.1f}".replace(".", ",").replace("-", "−")


def phrase(faits: list):
    """Ligne de tête : « Tir : Bonnet 5 → 3, … : +2,1 points par match attendus » ; None sans changement."""
    if not faits:
        return None
    par = {}
    for f in sorted(faits, key=lambda f: -f["gain"]):
        par.setdefault(f["reglage"], []).append(f"{f['nom']} {f['avant']} → {f['apres']}")
    return " ; ".join(f"{k} : {', '.join(v)}" for k, v in par.items()) + f" ({_v(sum(f['gain'] for f in faits))} points par match attendus, sur nos tirs)"


def annexe(donnees: dict, cfg: dict, cinq: dict, reg: dict, faits: list) -> list:
    """Une ligne par joueur aligné : ses points par tir à 2 et à 3, et pourquoi son réglage change ou reste."""
    C = cfg["fiche"].get("calcul")
    quarts = cfg["tactique"]["quarts"]
    if not C or not any(attendu(j, C) for j in donnees["joueurs"]):
        return []
    eff, d = donnees.get("effets") or {}, lambda x: f"{x:.2f}".replace(".", ",")
    par = {}
    for f in faits:
        par.setdefault(f["nom"], []).append(f"{f['reglage']} {f['avant']} → {f['apres']} ({_v(f['gain'])} point par match, sûr à {100 * f['sur']:.0f} %)")
    L = ["### Off. focus, Rôle et Tir : calcul sur nos tirs (`fiche_ligue.calcul`, utilisateur 28/12)",
         f"- Un cran de Rôle = {_v(eff.get('role') or C['effets']['role'])} tirs / 36 min, un cran d'Off. focus = {_v(eff.get('focus') or C['effets']['focus'])} "
         + (f"(mesuré le {eff['jour'][8:]}/{eff['jour'][5:7]} sur nos matchs)" if eff.get("jour") else "(yaml)")
         + f" ; le Tir règle la part de tirs à 3. Un réglage du preset change si le gain est sûr à {100 * C['probabilite_min']:.0f} % et vaut au moins "
         f"{_v(C['gain_min'], '')} point par match, de {C['crans_max']} crans au plus."]
    alignes = {n for q in quarts for n in cinq[q].values()}
    for j in donnees["joueurs"]:
        e, a = attendu(j, C), j.get("adresse") or {}
        if j["nom"] not in alignes:
            continue
        L.append(f"- {j['nom']} : " + (f"{d(e[0][0])} point par tir à 2 ({float(a.get('t2') or 0):.0f} tirs), {d(e[1][0])} à 3 ({float(a.get('t3') or 0):.0f} tirs) → "
                                       if e else "aucun tir en base → ") + (" ; ".join(par[j["nom"]]) if j["nom"] in par else "preset gardé"))
    return L + [""]


def zones_alternees(apercu: list, zones: list, jour) -> dict:
    """Test de défense en amical (28/12, utilisateur : « tu ne peux pas faire 2 tests en même temps ? ») : à chaque poste, un adversaire sur deux
    dans chaque zone ; celui qui commence change de poste en poste et de jour en jour. Ordre alphabétique : une fiche refaite garde les mêmes zones,
    quel que soit l'ordre de l'export. {nom: zone}."""
    from fiche_amical_basketvibe import _cle_tri
    res, k = {}, jour.toordinal() % 2
    for p in ("PG", "SG", "SF", "PF", "C"):
        noms = sorted((a["nom"] for a in apercu if a["poste"] == p), key=_cle_tri)
        for i, n in enumerate(noms):
            res[n] = zones[(i + k) % 2]
        k += len(noms)
    return res


def appris(avant: str, apres: str) -> list:
    """Ce que le nouveau relevé établit et que le précédent n'établissait pas (ou l'inverse), effet par effet : une ligne chacun."""
    cols = ("Rôle", "Off. focus", "Tir", "Agress.")

    def lignes(t):
        res = {}
        for l in (t or "").splitlines():
            c = [x.strip() for x in l.split(" | ")]
            if len(c) == 5 and c[1][:1] in "+-" and "[" in c[1]:
                res.update({f"{c[0]}, un cran de {n}": x for n, x in zip(cols, c[1:])})
            elif c[0].startswith(("zone ", "focus ")) and len(c) == 7:
                res.update({f"défense, {c[0]}, {n}": x for n, x in zip(("réussite adverse à 2", "réussite adverse à 3", "points / 36", "tirs / 36"), c[3:])})
        return res

    def net(x):
        b = re.search(rf"\[{_NB} ; {_NB}\]", x or "")
        return None if not b else (1 if float(b.group(1)) > 0 else -1 if float(b.group(2)) < 0 else 0)
    a, b = lignes(avant), lignes(apres)
    fr = lambda x: x.rstrip(" *").replace(".", ",").replace("+-", "−").replace("-", "−")  # noqa: E731
    return [f"{k} : {'établi' if net(x) else 'plus établi'} ({fr(x)})" for k, x in b.items() if k in a and net(x) is not None and net(a[k]) is not None and net(x) != net(a[k])]

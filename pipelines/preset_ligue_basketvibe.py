"""Base des fiches de ligue et de coupe BasketVibe : le preset de l'utilisateur (26/12/2026, « oui partir du preset »).

Spec : docs/superpowers/specs/2026-12-26-fiche-depuis-preset-design.md. Appelé par fiche_ligue_basketvibe.py ; fonctions pures sauf lire().
Le cinq et les réglages du preset sont recopiés. Changements permis, chacun avec sa raison : (1) blessé, parti ou place vide → meilleur
ajustement au poste ; (2) fatigue estimée au-dessus du seuil → un quart de moins (yaml fiche_ligue.preset.quarts_repos), jamais 0 minute ;
(3) adversaire qui freine les meilleurs marqueurs plus que la ligue (indice déduit, « Remettre le focus », 26/12) → le meilleur marqueur sert
de leurre, le meilleur des autres prend le jeu dans chacun de ses quarts (Off. focus et Rôle seulement ; yaml fiche_ligue.anticipation).
Test : python -I pipelines/test_preset_ligue_basketvibe.py
"""
import json

import fiche_amical_basketvibe as fa

POSTES = fa.POSTES
MARQUE = "<!-- base : preset"  # lue par le validateur et le plan : limites de 36 min et de fatigue sans objet
CRANS = ("offensive_focus_tier", "role_tier", "shot_tier", "defense_tier")  # 0-4 en base, 1-5 à l'écran


def part_du_preset(texte: str) -> bool:
    return MARQUE in texte


def composer(donnees: dict, cfg: dict) -> tuple:
    """({quart: {poste: nom}}, [changements]) ; Impossible si une place obligatoire n'a aucun remplaçant."""
    import fiche_ligue_basketvibe as fl
    R, quarts = cfg["tactique"], cfg["tactique"]["quarts"]
    seuil, h_min, fit = R["fatigue"]["seuil_remplacer"], R["height_eff_min"]["valeur"], donnees["fit"]
    cinq = {q: dict(c) for q, c in donnees["preset"]["cinq"].items()}
    _, exclus, fat = fl.disponibles(donnees, cfg)
    effectif = {j["nom"] for j in donnees["joueurs"]}
    blesses = {n: r for n, r in exclus.items() if r.startswith("blessé")}
    fatigue = lambda n: fat.get(n) is not None and fat[n] > seuil  # noqa: E731

    def remplacant(q, s):
        def note(n):
            f = fit.get(n, {}).get(s)
            return None if not f or f["height_eff"] is None or f["height_eff"] < h_min or f["fit_with_form"] is None else float(f["fit_with_form"])
        libres = [n for n in effectif if n not in blesses and n not in cinq[q].values() and not fatigue(n) and note(n) is not None]
        return min(libres, key=lambda n: (-note(n), fa._cle_tri(n)), default=None)

    faits = {}  # (sortant, poste, entrant, raison) → quarts
    for q in cinq:
        for s in POSTES:
            n = cinq[q][s]
            if n in effectif and n not in blesses:
                continue
            cinq[q][s] = None  # le sortant ne compte plus dans le quart
            r = remplacant(q, s)
            if r is None:
                raise fa.Impossible(f"{q} {s} : aucun remplaçant pour {n or 'un joueur parti'}")
            cinq[q][s] = r
            faits.setdefault((n or "un joueur parti", s, r, blesses.get(n, "parti")), []).append(q)
    textes = [f"{', '.join(qs)} {s} : {r} remplace {n} ({raison})" for (n, s, r, raison), qs in faits.items()]
    for n in sorted((n for n in effectif if fatigue(n)), key=lambda n: (-fat[n], fa._cle_tri(n))):
        joue = [q for q in quarts if n in cinq[q].values()]
        q = next((q for q in cfg["fiche"]["preset"]["quarts_repos"] if q in joue), None)
        if len(joue) < 2 or q is None:
            continue
        s = next(s for s in POSTES if cinq[q][s] == n)
        r, raison = remplacant(q, s), f"fatigue estimée {str(fat[n]).replace('.', ',')} > {seuil}"
        if r is None:
            textes.append(f"{q} {s} : {n} reste ({raison}, aucun remplaçant reposé)")
            continue
        cinq[q][s] = r
        textes.append(f"{q} {s} : {r} remplace {n} ({raison})")
    return cinq, textes


def reglages(donnees: dict, cfg: dict) -> dict:
    """{nom: (Off. focus, Rôle, Tir, Agress.)} à l'écran : ceux du preset ; joueur absent du preset : valeurs neutres."""
    e, p = cfg["fiche"]["ecran2_neutre"], donnees["preset"]["reglages"]
    return {j["nom"]: tuple(p.get(j["nom"]) or (e["off_focus"], e["role"], e["tir"], e["agress"])) for j in donnees["joueurs"]}


def reglages_focus(donnees: dict, cfg: dict, cinq: dict) -> tuple:
    """(réglages, lignes « Anticipation » de l'annexe, changement ou None, risque ou None) : preset, plus leurre et relais si conseillés."""
    import fiche_ligue_basketvibe as fl
    import neutralisation_basketvibe as nb
    import reglages_ligue_basketvibe as rg
    reg, A = reglages(donnees, cfg), cfg["fiche"]["anticipation"]
    lignes, plan_b = fl.anticipation(donnees, cfg, cinq, {n: v[0] for n, v in reg.items()})
    if not lignes:
        return reg, [], None, None
    quarts = cfg["tactique"]["quarts"]
    joue = lambda n: [q for q in quarts if n in cinq[q].values()]  # noqa: E731
    neu = donnees.get("neutralisation") or {}
    ind, tem = neu.get("indice") or {}, neu.get("temoin") or {}
    if plan_b:
        reg.update({n: (k, k, *reg[n][2:]) for n, k in plan_b.items()})
        (leurre, k), *relais = plan_b.items()
        return reg, lignes, (f"Off. focus et Rôle : {leurre} {k} (leurre), " + ", ".join(
            f"{n} {x} ({', '.join(q for q in joue(n) if q in joue(leurre))})" for n, x in relais)
            + f" — {ind['equipe']} freine les meilleurs marqueurs plus que la ligue ({nb._v(ind['moyenne'])} pts/36 contre {nb._v(tem['moyenne'])}, "
              "déduit)"), None
    p36 = {j["nom"]: rg.pts36(j, cfg["fiche"]["reglages"]) for j in donnees["joueurs"] if joue(j["nom"])}
    n = max((x for x in p36 if p36[x] is not None), key=lambda x: (p36[x], x), default=None)
    if n is None:
        return reg, lignes, None, None
    v = nb.verdict(ind, tem) if ind and tem else "inconnu"
    return reg, lignes, None, (f"Focus adverse : {v} ({ind.get('n') or 0} match(s) mesuré(s)), preset gardé ; si {n} est visé en Intense, "
                               f"≈ {p36[n] + A['effet_intense']['estime']:.0f} pts/36 au lieu de {p36[n]:.0f}")


def _v(x: float) -> str:
    return f"{x:.2f}".replace(".", ",").replace("-", "−") if x < 0 else f"{x:.2f}".replace(".", ",")


def depassements(donnees: dict, cfg: dict, cinq: dict) -> list:
    """28/12 (utilisateur) : lignes d'en-tête quand un joueur du cinq joue plus de `minutes_max` min : joueurs, coût estimé (étude du 02/12,
    yaml tactique.minutes_max.effet) et meilleur remplaçant (meilleur fit au poste, hors du quart, sans blessé ni fatigué). Les minutes ne
    sont JAMAIS changées ici : la fiche garde le preset, l'utilisateur décide. Fonction pure ; [] si personne ne dépasse."""
    import fiche_ligue_basketvibe as fl
    R = cfg["tactique"]
    quarts, par_q, plafond = R["quarts"], R["minutes_par_quart"], R["minutes_max"]["valeur"]
    mins = {}
    for q in quarts:
        for n in cinq[q].values():
            mins[n] = mins.get(n, 0) + par_q
    trop = sorted((n for n, m in mins.items() if m > plafond), key=lambda n: (-mins[n], fa._cle_tri(n)))
    if not trop:
        return []
    e = R["minutes_max"]["effet"]
    k = len(trop)
    seuil, h_min, fit = R["fatigue"]["seuil_remplacer"], R["height_eff_min"]["valeur"], donnees["fit"]
    _, exclus, fat = fl.disponibles(donnees, cfg)
    effectif = {j["nom"] for j in donnees["joueurs"]}
    ok = lambda n: n in effectif and not exclus.get(n, "").startswith("blessé") and not (fat.get(n) is not None and fat[n] > seuil)  # noqa: E731

    def note(n, s):
        f = fit.get(n, {}).get(s)
        return None if not f or f["height_eff"] is None or f["height_eff"] < h_min or f["fit_with_form"] is None else float(f["fit_with_form"])
    pris, rempl = set(), []
    for n in trop:
        meilleur = None  # (perte, quart, poste, remplaçant, fit du remplaçant, fit du joueur)
        for q in quarts:
            for s in POSTES:
                if cinq[q][s] != n or note(n, s) is None:
                    continue
                libres = [x for x in effectif if x != n and x not in cinq[q].values() and (q, x) not in pris and ok(x) and note(x, s) is not None]
                r = min(libres, key=lambda x: (-note(x, s), fa._cle_tri(x)), default=None)
                if r is None:
                    continue
                c = (round(note(n, s) - note(r, s), 1), q, s, r, note(r, s), note(n, s))
                if meilleur is None or c[:2] < meilleur[:2]:
                    meilleur = c
        if meilleur is None:
            rempl.append(f"{n} → aucun remplaçant valide")
            continue
        perte, q, s, r, fr, fj = meilleur
        pris.add((q, r))
        ecart = f"perte {str(perte).replace('.', ',')}" if perte >= 0 else f"gain {str(-perte).replace('.', ',')}"  # fit du remplaçant > celui du joueur
        rempl.append(f"{n} → {r} ({s}, {q} : fit {str(fr).replace('.', ',')} au lieu de {str(fj).replace('.', ',')}, {ecart})")
    liste = ", ".join(f"{n} {mins[n]} min" for n in trop)
    return [f"⚠️ Plus de {plafond} min : {liste} — coût estimé {_v(k * e['estime'])} pts de marge [{_v(k * e['ic'][0])} ; {_v(k * e['ic'][1])}] "
            f"({_v(e['estime'])} [{_v(e['ic'][0])} ; {_v(e['ic'][1])}] par joueur, étude du {e['etude']}, mesuré en {e['version']}) ; "
            "preset et minutes gardés, rien ne change sans ton accord",
            "Meilleur remplaçant : " + " ; ".join(rempl)]


def tete(donnees: dict, changements: list, focus=None, risque=None, trop=()) -> list:
    """Lignes de tête de la fiche : minutes au-dessus du plafond, preset, changements, risque du focus adverse, marque."""
    changements = changements + ([focus] if focus else [])
    nom = donnees["preset"]["nom"]
    choix = f" (choisis « {nom} » à l'écran : la coupe peut en proposer un autre)" if donnees["match"]["kind"] == "coupe" else ""
    return [*trop,
            f"Preset « {nom} »{choix} : " + ("; ".join(changements).replace("; ", " ; ") if changements else "tel quel, seul l'Écran 3 est à saisir"),
            *([risque] if risque else []),
            f"{MARQUE} {nom}, page du {fa._hm(donnees['preset']['export'])} -->"]


def lire(lignes, avant: str, nom: str, noms: dict):
    """Preset tel qu'en base avant `avant` (littéral SQL, heure de Paris) ; None si le cinq ou les réglages manquent. `noms` = {player_id: nom}.
    Cinq : dernier preset de ce nom. Réglages : dernière page de tactique d'un match officiel NON sauvegardé (une page sauvegardée porte
    les réglages de ce match, pas ceux du preset). Joueur hors de l'effectif : place None."""
    src = ("from bronze.raw_pages r{} where r.game = 'basketvibe' and r.source_url ~ '/(fixtures|cup-fixtures)/[0-9a-f-]{{36}}/match-tactics$' "
           f"and r.captured_at at time zone 'Europe/Paris' < {avant} and {{}} order by r.captured_at desc limit 1")
    litteral = "'" + nom.replace("'", "''") + "'"
    c = lignes("select p.v -> 'lineup_by_quarter' as cinq, r.captured_at at time zone 'Europe/Paris' as export "
               + src.format(" cross join lateral jsonb_array_elements(r.payload -> 'body' -> 'presets') p(v)", f"p.v ->> 'name' = {litteral}"))
    if not c:
        return None
    d = lignes("select r.payload -> 'body' -> 'player_directives' as reglages "
               + src.format("", "r.payload -> 'body' ->> 'has_saved_match_tactics' = 'false' and r.payload -> 'body' ->> 'selected_preset_id' in "
                                "(select x ->> 'id' from jsonb_array_elements(r.payload -> 'body' -> 'presets') x "
                                f"where x ->> 'name' = {litteral})"))
    json_ = lambda x: json.loads(x) if isinstance(x, str) else x  # noqa: E731
    cinq, reg = json_(c[0]["cinq"]), json_(d[0]["reglages"]) if d else None
    if not cinq or len(cinq) != 5 or any(len(x) != 5 for x in cinq) or not reg:
        return None
    return {"nom": nom, "export": str(c[0]["export"])[:16],
            "cinq": {q: {s: noms.get(str(i)) for s, i in zip(POSTES, x)} for q, x in zip(("Q1", "Q2", "Q3", "Q4", "Prol."), cinq)},
            "reglages": {noms[str(x["player_id"])]: [int(x[k]) + 1 for k in CRANS] for x in reg if str(x["player_id"]) in noms}}

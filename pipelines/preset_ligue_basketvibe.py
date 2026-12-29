"""Base des fiches de ligue et de coupe BasketVibe : le preset de l'utilisateur (26/12/2026, « oui partir du preset »).

Spec : docs/superpowers/specs/2026-12-26-fiche-depuis-preset-design.md. Appelé par fiche_ligue_basketvibe.py ; fonctions pures sauf lire().
Le cinq et les réglages du preset sont recopiés. Changements permis (28/12 : aussi un réglage que nos tirs contredisent, calcul_reglages_basketvibe), chacun avec sa raison : (0) 28/12 : jamais plus de 36 min par joueur,
sauf en coupe sans fatigue (plafonner) ; (1) blessé, parti ou place vide → meilleur
ajustement au poste ; (2) fatigue estimée au-dessus du seuil → un quart de moins (yaml fiche_ligue.preset.quarts_repos), jamais 0 minute ;
(2 bis) 28/12, ligue : un jeune de l'académie en Q2 ou Q3 (jeunes_en_ligue) ;
(3) adversaire qui freine les meilleurs marqueurs plus que la ligue (indice déduit, « Remettre le focus », 26/12) → le meilleur marqueur sert
de leurre, le meilleur des autres prend le jeu dans chacun de ses quarts (Off. focus et Rôle seulement ; yaml fiche_ligue.anticipation).
Test : python -I pipelines/test_preset_ligue_basketvibe.py
"""
import json

import calcul_reglages_basketvibe as cr
import fiche_amical_basketvibe as fa

POSTES = fa.POSTES
MARQUE = "<!-- base : preset"  # lue par le validateur et le plan : limite de fatigue sans objet ; celle de 36 min vaut en ligue (28/12)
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

    def libres(q, s):
        """[(joueur, note au poste)] : hors du quart, ni blessé ni fatigué, assez grand."""
        def note(n):
            f = fit.get(n, {}).get(s)
            return None if not f or f["height_eff"] is None or f["height_eff"] < h_min or f["fit_with_form"] is None else float(f["fit_with_form"])
        return [(n, note(n)) for n in effectif if n not in blesses and n not in cinq[q].values() and not fatigue(n) and note(n) is not None]

    def remplacant(q, s):
        return min(libres(q, s), key=lambda x: (-x[1], fa._cle_tri(x[0])), default=(None,))[0]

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
    if not fl.sans_fatigue(donnees, cfg):
        textes += plafonner(donnees, cfg, cinq, libres)
    textes += jeunes_en_ligue(donnees, cfg, cinq, libres)
    return cinq, textes


def jeunes_en_ligue(donnees: dict, cfg: dict, cinq: dict, libre) -> list:
    """28/12 (utilisateur : « Appliquer aux presets ») : règle du 03/12 sur la fiche partie du preset. En ligue, Q2 et Q3 : un jeune de
    l'académie prend la place d'un non-jeune à son poste ou au poste voisin, 2 jeunes au plus sur le terrain, perte de fit cumulée du quart
    ≤ perte_fit_max. La perte se compte contre le quart tiré du preset (choisi par Claude : « le meilleur quart » du 03/12 est ici le tien).
    Change `cinq`, rend les textes des changements."""
    import fiche_ligue_basketvibe as fl
    R, J = cfg["tactique"], cfg["fiche"]["jeunes_ligue"]
    if donnees["match"]["kind"] not in J["competitions"]:
        return []
    quarts, mpq, plafond, fit = R["quarts"], R["minutes_par_quart"], R["minutes_max"]["valeur"], donnees["fit"]
    jeunes = {j["nom"] for j in donnees["joueurs"] if fl.est_jeune(j, cfg)}
    poste, voisins = {j["nom"]: j.get("poste") for j in donnees["joueurs"]}, cfg.get("postes_voisins") or {}
    textes = []
    top, M = set(fl.meilleurs_marqueurs(cinq, donnees, cfg)), cfg["fiche"].get("marqueurs") or {}
    joues = lambda n: sum(n in cinq[k].values() for k in quarts)  # noqa: E731
    for q in (q for q in quarts if q in J["quarts"]):
        perte = 0.0
        while len(jeunes & set(cinq[q].values())) < J["max_par_quart"]:
            choix = []
            for s in POSTES:
                n = cinq[q][s]
                f = (fit.get(n, {}).get(s) or {}).get("fit_with_form")
                # aucune autre règle défaite : le sortant garde au moins un quart, et le quart garde ses meilleurs marqueurs (22/12)
                if n in jeunes or f is None or joues(n) < 2 or (n in top and len(top & set(cinq[q].values())) <= M.get("par_quart", 0)):
                    continue
                for x, note in libre(q, s):
                    p = round(float(f) - note, 1)
                    if x in jeunes and (poste.get(x) == s or s in voisins.get(poste.get(x), [])) \
                            and perte + p <= J["perte_fit_max"] + 1e-9 \
                            and mpq * sum(x in cinq[k].values() for k in quarts) + mpq <= plafond:
                        choix.append((p, fa._cle_tri(x), s, x, n))
            if not choix:
                break
            p, _, s, x, n = min(choix)
            cinq[q][s], perte = x, perte + p
            textes.append(f"{q} {s} : {x} remplace {n} (jeune, fit perdu {str(p).replace('.', ',')})")
    return textes


def reglages(donnees: dict, cfg: dict) -> dict:
    """{nom: (Off. focus, Rôle, Tir, Agress.)} à l'écran : ceux du preset ; joueur absent du preset : valeurs neutres."""
    e, p = cfg["fiche"]["ecran2_neutre"], donnees["preset"]["reglages"]
    return {j["nom"]: tuple(p.get(j["nom"]) or (e["off_focus"], e["role"], e["tir"], e["agress"])) for j in donnees["joueurs"]}


def reglages_focus(donnees: dict, cfg: dict, cinq: dict) -> tuple:
    """(réglages, lignes « Anticipation » de l'annexe, changement ou None, risque ou None) : preset, leurre et relais si conseillés, puis les
    réglages que nos tirs contredisent (28/12, calcul_reglages_basketvibe.ajuster)."""
    reg, lignes, focus, risque = _leurre_relais(donnees, cfg, cinq)
    reg, faits = _calcul(donnees, cfg, cinq, reg)
    return reg, lignes, " ; ".join(x for x in (focus, cr.phrase(faits)) if x) or None, risque


def _calcul(donnees, cfg, cinq, reg):
    p = reglages(donnees, cfg)
    return cr.ajuster(donnees, cfg, cinq, reg, fige={n for n in reg if reg[n][:2] != p[n][:2]})


def annexe_calcul(donnees, cfg, cinq) -> list:
    """Lignes d'annexe du calcul : une par joueur aligné."""
    reg, faits = _calcul(donnees, cfg, cinq, _leurre_relais(donnees, cfg, cinq)[0])
    return cr.annexe(donnees, cfg, cinq, reg, faits)


def _leurre_relais(donnees: dict, cfg: dict, cinq: dict) -> tuple:
    """reglages_focus sans le calcul sur nos tirs."""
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
    k = ind.get("n") or 0  # 28/12 (utilisateur : « si tu n'as pas les données, demande-moi, je les exporte »)
    manque = (f"{k} match{'s' if k > 1 else ''} en base, il en faut {A['matchs_min']} : exporte ses derniers matchs de ligue, puis redemande la fiche"
              if k < A["matchs_min"] else f"{k} matchs mesurés")
    return reg, lignes, None, (f"Focus adverse : {v} ({manque}), preset gardé ; si {n} est visé en Intense, "
                               f"≈ {p36[n] + A['effet_intense']['estime']:.0f} pts/36 au lieu de {p36[n]:.0f}")


def plafonner(donnees: dict, cfg: dict, cinq: dict, libre) -> list:
    """28/12 (utilisateur : « j'espère que ça n'arrivera plus jamais, à part peut-être en coupe ou pas de fatigue ») : personne au-dessus de
    `minutes_max` (Q1-Q4). Chaque quart en trop va au joueur qui perd le moins de fit au poste : hors du quart, sans blessé ni fatigué
    (`libre(quart, poste)` = [(joueur, note)]), lui-même à `minutes_max` au plus ; à son poste ou au poste voisin d'abord (règle du 02/12) ;
    à perte égale, quarts de repos d'abord. Change `cinq`, rend les textes des changements."""
    R = cfg["tactique"]
    quarts, mpq, plafond, fit = R["quarts"], R["minutes_par_quart"], R["minutes_max"]["valeur"], donnees["fit"]
    repos = [q for q in cfg["fiche"]["preset"]["quarts_repos"] if q in quarts]
    ordre = repos + [q for q in quarts if q not in repos]
    mins = lambda n: mpq * sum(n in cinq[q].values() for q in quarts)  # noqa: E731
    poste, voisins = {j["nom"]: j.get("poste") for j in donnees["joueurs"]}, cfg.get("postes_voisins") or {}
    loin = lambda x, s: poste.get(x) != s and s not in voisins.get(poste.get(x), [])  # noqa: E731
    textes = []
    import fiche_ligue_basketvibe as fl
    J = cfg["fiche"]["jeunes_ligue"]
    jeunes = {j["nom"] for j in donnees["joueurs"] if fl.est_jeune(j, cfg)} if donnees["match"]["kind"] in J["competitions"] else set()
    trop = lambda x, q: x in jeunes and len(jeunes & set(cinq[q].values())) >= J["max_par_quart"]  # noqa: E731
    for n in sorted({n for q in quarts for n in cinq[q].values()}, key=lambda n: (-mins(n), fa._cle_tri(n))):
        while mins(n) > plafond:
            choix = []
            for k, q in enumerate(ordre):
                s = next((s for s in POSTES if cinq[q][s] == n), None)
                f = (fit.get(n, {}).get(s) or {}).get("fit_with_form") if s else None
                choix += [(trop(x, q), loin(x, s), round(float(f or 0) - note, 1), k, fa._cle_tri(x), q, s, x) for x, note in (libre(q, s) if s else [])
                          if mins(x) + mpq <= plafond]
            if not choix:
                textes.append(f"{n} reste à {mins(n)} min (aucun remplaçant pour passer à {plafond})")
                break
            *_, q, s, x = min(choix)
            cinq[q][s] = x
            textes.append(f"{q} {s} : {x} remplace {n} ({plafond} min au plus)")
    return textes


def tete(donnees: dict, changements: list, focus=None, risque=None) -> list:
    """Lignes de tête de la fiche : preset, changements, risque du focus adverse, marque."""
    changements = changements + ([focus] if focus else [])
    nom = donnees["preset"]["nom"]
    choix = f" (choisis « {nom} » à l'écran : la coupe peut en proposer un autre)" if donnees["match"]["kind"] == "coupe" else ""
    return [f"Preset « {nom} »{choix} : " + ("; ".join(changements).replace("; ", " ; ") if changements else "tel quel, seul l'Écran 3 est à saisir"),
            *([risque] if risque else []),
            f"{MARQUE} {nom}, page du {fa._hm(donnees['preset']['export'])} -->"]


def lire(lignes, avant: str, nom: str, noms: dict):
    """Preset tel qu'en base avant `avant` (littéral SQL, heure de Paris) ; None si le cinq ou les réglages manquent. `noms` = {player_id: nom}.
    Cinq : dernier preset de ce nom. Réglages : dernière page de tactique d'un match officiel NON sauvegardé (une page sauvegardée porte
    les réglages de ce match, pas ceux du preset). Joueur hors de l'effectif : place None."""
    # 29/12 : copie permanente des pages de match (sql/core/053), pas bronze.raw_pages, purgeable après 30 jours
    src = ("from silver.bv_fixture_api r{} where r.part = 'match-tactics' and r.competition in ('league', 'cup') "
           f"and r.captured_at at time zone 'Europe/Paris' < {avant} and {{}} order by r.captured_at desc limit 1")
    litteral = "'" + nom.replace("'", "''") + "'"
    c = lignes("select p.v -> 'lineup_by_quarter' as cinq, r.captured_at at time zone 'Europe/Paris' as export "
               + src.format(" cross join lateral jsonb_array_elements(r.body -> 'presets') p(v)", f"p.v ->> 'name' = {litteral}"))
    if not c:
        return None
    d = lignes("select r.body -> 'player_directives' as reglages "
               + src.format("", "r.body ->> 'has_saved_match_tactics' = 'false' and r.body ->> 'selected_preset_id' in "
                                "(select x ->> 'id' from jsonb_array_elements(r.body -> 'presets') x "
                                f"where x ->> 'name' = {litteral})"))
    json_ = lambda x: json.loads(x) if isinstance(x, str) else x  # noqa: E731
    cinq, reg = json_(c[0]["cinq"]), json_(d[0]["reglages"]) if d else None
    if not cinq or len(cinq) != 5 or any(len(x) != 5 for x in cinq) or not reg:
        return None
    return {"nom": nom, "export": str(c[0]["export"])[:16],
            "cinq": {q: {s: noms.get(str(i)) for s, i in zip(POSTES, x)} for q, x in zip(("Q1", "Q2", "Q3", "Q4", "Prol."), cinq)},
            "reglages": {noms[str(x["player_id"])]: [int(x[k]) + 1 for k in CRANS] for x in reg if str(x["player_id"]) in noms}}

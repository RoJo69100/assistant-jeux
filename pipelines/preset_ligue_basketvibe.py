"""Base des fiches de ligue et de coupe BasketVibe : le preset de l'utilisateur (26/12/2026, « oui partir du preset »).

Spec : docs/superpowers/specs/2026-12-26-fiche-depuis-preset-design.md. Appelé par fiche_ligue_basketvibe.py ; fonctions pures sauf lire().
Le cinq et les réglages du preset sont recopiés. Changements permis, chacun avec sa raison : (1) blessé, parti ou place vide → meilleur
ajustement au poste ; (2) fatigue estimée au-dessus du seuil → un quart de moins (yaml fiche_ligue.preset.quarts_repos), jamais 0 minute.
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


def tete(donnees: dict, changements: list) -> list:
    """Lignes de tête de la fiche : preset, changements, marque."""
    nom = donnees["preset"]["nom"]
    choix = f" (choisis « {nom} » à l'écran : la coupe peut en proposer un autre)" if donnees["match"]["kind"] == "coupe" else ""
    return [f"Preset « {nom} »{choix} : " + ("; ".join(changements).replace("; ", " ; ") if changements else "tel quel, seul l'Écran 3 est à saisir"),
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

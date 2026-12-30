"""Fiches joueurs FMP : potentiel (rapport de scout), talents visibles et cachés (u 30/12 : « ca c'est tres important »).

Source : le texte de chaque page joueur ouverte. Sans rapport de scout, le potentiel et les talents cachés restent inconnus.
Échelle du potentiel : manuel du jeu (guide, « Progression des joueurs »). Test : pipelines/test_fiche_fmp_joueur.py.
"""
import re

ECHELLE = ((22, "excellent"), (20, "très bon"), (17, "bon"), (14, "moyen"), (11, "faible"), (0, "très faible"))


def _un(motif: str, t: str):
    m = re.search(motif, t)
    return m.group(1).strip() if m else None


def mot(potentiel: float) -> str:
    return "exceptionnel" if potentiel > 24 else next(m for seuil, m in ECHELLE if potentiel >= seuil)


def lire_fiche(texte: str):
    """Une page joueur → dict ; None si la page n'en est pas une."""
    t = "|".join(x for x in (re.sub(r"[ \t]+", " ", l).strip() for l in texte.splitlines()) if x)
    nom = _un(r"(?:^|\|)\d+\. ([^|]+)\|Club ", t)
    if not nom:
        return None
    note = lambda libelle: _un(rf"{libelle} : [^|]*\((\d/8)\)", t)  # noqa: E731
    pot = _un(r"Résumé\|([\d.]+)\|/25", t)
    taille = _un(r"Taille (\d+) cm", t)
    return {"nom": nom, "club": _un(r"\|Club ([^|]+)", t), "poste": _un(r"PFp ([A-Z]+)", t), "age": _un(r"Age ([\d.]+)", t),
            "taille": int(taille) if taille else None, "agi": _un(r"\|Agi\|(\d/4)", t), "pha": _un(r"\|Pha\|(\d/4)", t),
            "pui": _un(r"\|Pui\|(\d/4)", t), "ada": _un(r"\|Ada\|(\d/8)", t), "potentiel": float(pot) if pot else None,
            "phy": _un(r"Physique : ([^|]+)", t), "def": _un(r"Défense : ([^|]+)", t), "mil": _un(r"Milieu : ([^|]+)", t),
            "att": _un(r"Attaque : ([^|]+)", t), "bloom": _un(r"Bloom : ([^|]+)", t), "pro": note("Professionnalisme"),
            "lead": note("Leadership"), "perso": note("Personnalité"), "sante": note("Santé")}


def section(joueurs: list) -> list:
    """Meilleurs potentiels d'abord ; sans rapport à la fin."""
    if not joueurs:
        return []
    tries = sorted(joueurs, key=lambda j: (j["potentiel"] is None, -(j["potentiel"] or 0), j["nom"]))
    v = lambda x: x if x not in (None, "") else "?"  # noqa: E731
    out = [f"## Fiches joueurs reçues ({len(tries)}) — potentiel", "",
           "| Joueur | Poste | Âge | Potentiel /25 | Phy · Déf · Mil · Att | Bloom |", "|---|---|---|---|---|---|"]
    for j in tries:
        pot = f"{j['potentiel']} ({mot(j['potentiel'])})" if j["potentiel"] is not None else "inconnu : envoyer un scout"
        cats = " · ".join(v(j[k]) for k in ("phy", "def", "mil", "att"))
        out.append(f"| {j['nom']} | {v(j['poste'])} | {v(j['age'])} | {pot} | {cats} | {v(j['bloom'])} |")
    out += ["", "## Fiches joueurs reçues — talents", "",
            "| Joueur | Taille | Agi | Pha | Pui | Pro | Leader | Perso | Santé |", "|---|---|---|---|---|---|---|---|---|"]
    for j in tries:
        out.append("| " + " | ".join(str(v(j[k])) for k in ("nom", "taille", "agi", "pha", "pui", "pro", "lead", "perso", "sante")) + " |")
    return out + ["", "Agi : penalties et coups francs (gardien), têtes au-dessus de 180 cm. Pha : coups de pied arrêtés. Pui : météo. "
                  "Pro : progression. Perso : pressing mais plus de cartons.", ""]


def lire(clubs: tuple) -> list:
    """Dernière page reçue de chaque joueur dont le club est dans `clubs`."""
    import json  # noqa: PLC0415

    import sql  # noqa: PLC0415
    _, ids = sql.executer("select max(id)::text as id from bronze.raw_pages where game='fmp' and page_type='team_player' "
                          "and payload->>'text' like '%Taille%' group by lower(page_url)")
    vus = {}
    for (i,) in sorted(ids, key=lambda x: int(x[0])):
        _, x = sql.executer(f"select bronze.payload_at({int(i)}, array['text']::text[]) as valeur")
        x = x[0][0]
        j = lire_fiche(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False))
        if j and j["club"] in clubs:
            vus[j["nom"]] = j
    return list(vus.values())

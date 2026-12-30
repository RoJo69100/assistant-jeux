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


GROUPES = (("Chomelix", ("Chomelix Cows", "Chomelix Calf")), ("Ben Ahmed", ("Ben Ahmed Donkey", "Ben Ahmed Filly")))
TRES_FORT, A_DEVELOPPER = 17, 15  # seuils choisis (17 = « bon » dans le manuel)


def _age(j: dict) -> int:
    return int(float(j["age"] or 0))


def verdict(j: dict) -> str:
    p = j["potentiel"]
    if p is None:
        return "fin de carrière" if _age(j) >= 30 else "inconnu"
    return "très fort potentiel" if p >= TRES_FORT else "à développer" if p >= A_DEVELOPPER else "remplaçable"


def _domaine(poste: str):
    """Catégorie de potentiel qui compte pour ce poste → compétence du scout ; aucune pour un gardien."""
    p = poste or ""
    if p.startswith("GK"):
        return None
    if p.startswith("FC"):
        return "att"
    return "def" if p.startswith("D") and not p.startswith("DM") else "mid"


def a_envoyer(j: dict, scouts: list) -> list:
    """Scouts à envoyer : très forts potentiels et jeunes sans rapport. Développement, mental, puis le domaine du poste."""
    p = j["potentiel"]
    if not scouts or (p is not None and p < TRES_FORT) or (p is None and _age(j) >= 30):
        return []
    cles = ["blo", "psy"] + ([_domaine(j["poste"])] if _domaine(j["poste"]) else [])
    noms = [max(scouts, key=lambda s: s[c])["name"] for c in cles]
    return list(dict.fromkeys(noms))


def section(joueurs: list, scouts: dict = None) -> list:
    """Par club : meilleurs potentiels d'abord, verdict et scouts à envoyer ; un club sans fiche est dit."""
    v = lambda x: x if x not in (None, "") else "?"  # noqa: E731
    out = []
    for groupe, equipes in GROUPES:
        mes = sorted((j for j in joueurs if j["club"] in equipes),
                     key=lambda j: (j["potentiel"] is None, -(j["potentiel"] or 0), j["nom"]))
        if not mes:
            out += [f"## {groupe} — potentiel", "", f"Aucune fiche joueur reçue pour {groupe}.", ""]
            continue
        out += [f"## {groupe} — potentiel ({len(mes)} fiches)", "",
                "| Joueur | Équipe | Poste | Âge | Potentiel /25 | Verdict | Scouts à envoyer |", "|---|---|---|---|---|---|---|"]
        for j in mes:
            pot = f"{j['potentiel']} ({mot(j['potentiel'])})" if j["potentiel"] is not None else "?"
            qui = a_envoyer(j, (scouts or {}).get(groupe) or [])
            out.append(f"| {j['nom']} | {j['club'].split()[-1]} | {v(j['poste'])} | {v(j['age'])} | {pot} | {verdict(j)} | "
                       f"{'🔁 ' + ', '.join(n.split()[-1] for n in qui) if qui else '—'} |")
        out += ["", f"## {groupe} — détail et talents", "",
                "| Joueur | Phy · Déf · Mil · Att | Bloom | Taille | Agi | Pha | Pui | Pro | Santé |", "|---|---|---|---|---|---|---|---|---|"]
        for j in mes:
            cats = " · ".join(v(j[k]) for k in ("phy", "def", "mil", "att"))
            out.append("| " + " | ".join([j["nom"], cats] + [str(v(j[k])) for k in ("bloom", "taille", "agi", "pha", "pui", "pro", "sante")]) + " |")
        out.append("")
    return out + [f"Verdict : ≥ {TRES_FORT} très fort, {A_DEVELOPPER} à {TRES_FORT} à développer, en dessous remplaçable (seuils choisis, "
                  "modifiables). « ? » : pas affiché par le rapport. Agi : penalties et coups francs (gardien), têtes au-dessus de 180 cm. "
                  "Pha : coups de pied arrêtés. Pui : météo.", ""]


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

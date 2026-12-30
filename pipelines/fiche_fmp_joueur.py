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


def capacites(t: str) -> dict:
    """Valeurs affichées d'un joueur de champ (vide pour un gardien)."""
    m = re.search(r"XP End Vit Mar Tac Pos\|([\d ]+)\|Pas Cen Tec Têt Tir Tdl\|([\d ]+)", t)
    if not m:
        return {}
    haut, bas = m.group(1).split()[-5:], m.group(2).split()
    return dict(zip(("End", "Vit", "Mar", "Tac", "Pos", "Pas", "Cen", "Tec", "Têt", "Tir", "Tdl"), (int(x) for x in haut + bas)))


def lire_fiche(texte: str):
    """Une page joueur → dict ; None si la page n'en est pas une."""
    t = "|".join(x for x in (re.sub(r"[ \t]+", " ", l).strip() for l in texte.splitlines()) if x)
    nom = _un(r"(?:^|\|)\d+\. ([^|]+)\|Club ", t)
    if not nom:
        return None
    note = lambda libelle: _un(rf"{libelle} : [^|]*\((\d/8)\)", t)  # noqa: E731
    pot = _un(r"Résumé\|([\d.]+)\|/25", t)
    taille = _un(r"Taille (\d+) cm", t)
    niveau = _un(r"Niveau\*?\|\(([\d.]+)\)", t)
    detail = t[t.find("Détails du Rapport"):t.find("Liste des Scouts")] if "Détails du Rapport" in t else ""
    return {"nom": nom, "club": _un(r"\|Club ([^|]+)", t), "poste": _un(r"PFp ([A-Z]+)", t), "age": _un(r"Age ([\d.]+)", t),
            "taille": int(taille) if taille else None, "agi": _un(r"\|Agi\|(\d/4)", t), "pha": _un(r"\|Pha\|(\d/4)", t),
            "pui": _un(r"\|Pui\|(\d/4)", t), "ada": _un(r"\|Ada\|(\d/8)", t), "potentiel": float(pot) if pot else None,
            "phy": _un(r"Physique : ([^|]+)", t), "def": _un(r"Défense : ([^|]+)", t), "mil": _un(r"Milieu : ([^|]+)", t),
            "att": _un(r"Attaque : ([^|]+)", t), "bloom": _un(r"Bloom : ([^|]+)", t), "pro": note("Professionnalisme"),
            "lead": note("Leadership"), "perso": note("Personnalité"), "sante": note("Santé"),
            "salaire": int((_un(r"Salaire[^\d]{0,6}([\d,]+)x Semaine", t) or "0").replace(",", "")),
            "dates": dict(re.findall(r"\|([^|]+)\|[\d.]+\|/25\|Age: [\d.]+\|Date: ([\d-]+)", detail)),
            "rapports": re.findall(r"\|([^|]+)\|[\d.]+\|/25\|Age:", detail),
            "programme": _un(r"Entraînement\|Type[^|]*\|(?:Actions\|)?([^|]+?\(\d+%\)(?: Généraliste)?)", t),
            "niveau": float(niveau) if niveau else None, "capacites": capacites(t)}


GROUPES = (("Chomelix", ("Chomelix Cows", "Chomelix Calf")), ("Ben Ahmed", ("Ben Ahmed Donkey", "Ben Ahmed Filly")))
TRES_FORT, A_DEVELOPPER = 17, 15  # seuils choisis (17 = « bon » dans le manuel)
ASSEZ = 4  # à partir de 4 scouts différents, on arrête (un scout = un joueur par jour)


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
    """Scouts qui manquent. ≥ 17 : meilleur en développement, mental, domaine du poste et physique. 15 à 17, ou jeune sans rapport :
    développement et mental seulement. Rien à partir de 4 rapports."""
    p = j["potentiel"]
    faits = set(j.get("rapports", []))
    if not scouts or len(faits) >= ASSEZ or (p is not None and p < A_DEVELOPPER) or (p is None and _age(j) >= 30):
        return []
    cles = ["blo", "psy"]
    if p is not None and p >= TRES_FORT:
        cles += ([_domaine(j["poste"])] if _domaine(j["poste"]) else []) + ["phy"]
    noms = [max(scouts, key=lambda s: s[c])["name"] for c in cles]
    return [n for n in dict.fromkeys(noms) if n not in faits]


def _court(noms) -> str:
    return ", ".join(n.split()[-1] for n in dict.fromkeys(noms))


def section(joueurs: list, scouts: dict = None) -> list:
    """Par club : potentiel, scouts reçus et manquants, talents, entraînement ; un club sans fiche est dit."""
    v = lambda x: x if x not in (None, "") else "?"  # noqa: E731
    out = []
    for groupe, equipes in GROUPES:
        mes = sorted((j for j in joueurs if j["club"] in equipes),
                     key=lambda j: (j["potentiel"] is None, -(j["potentiel"] or 0), j["nom"]))
        if not mes:
            out += [f"## {groupe} — potentiel", "", f"Aucune fiche joueur reçue pour {groupe}.", ""]
            continue
        out += [f"## {groupe} — potentiel ({len(mes)} fiches)", "",
                "| Joueur | Équipe | Poste | Âge | Potentiel /25 | Verdict | Rapports reçus | À envoyer |",
                "|---|---|---|---|---|---|---|---|"]
        for j in mes:
            pot = f"{j['potentiel']} ({mot(j['potentiel'])})" if j["potentiel"] is not None else "?"
            qui = a_envoyer(j, (scouts or {}).get(groupe) or [])
            out.append(f"| {j['nom']} | {j['club'].split()[-1]} | {v(j['poste'])} | {v(j['age'])} | {pot} | {verdict(j)} | "
                       f"{_court(j.get('rapports', [])) or 'détail non reçu'} | {'🔁 ' + _court(qui) if qui else '—'} |")
        out += ["", f"## {groupe} — talents", "",
                "| Joueur | Phy · Déf · Mil · Att | Bloom | Taille | Agi | Pha | Pui | Pro | Leader | Perso | Santé |",
                "|---|---|---|---|---|---|---|---|---|---|---|"]
        for j in mes:
            cats = " · ".join(v(j[k]) for k in ("phy", "def", "mil", "att"))
            out.append("| " + " | ".join([j["nom"], cats] + [str(v(j.get(k))) for k in
                       ("bloom", "taille", "agi", "pha", "pui", "pro", "lead", "perso", "sante")]) + " |")
        out += ["", f"## {groupe} — entraînement", "", "| Joueur | Équipe | Potentiel | Programme |", "|---|---|---|---|"]
        out += [f"| {j['nom']} | {j['club'].split()[-1]} | {v(j['potentiel'])} | {v(j.get('programme'))} |" for j in mes]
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

"""Jeunes FMP à suivre : capacités, scout encore ou non, entraînement, compo, scouts du jour, contrôle (30/12).

Un scout = un joueur par jour (page Académie : « Disponible d'ici 1 jour »). Seuils et programmes par poste : choisis ici.
Test : pipelines/test_fiche_fmp_jeunes.py.
"""
import fiche_fmp_joueur as joueurs

AGE_JEUNE = 21  # en dessous : suivi ici
# début du poste favori → programme proposé (noms relevés sur les fiches joueurs)
PROGRAMMES = (("GK", "Réflexes"), ("DC", "Défenseur"), ("DM", "Milieu défensif"), ("DL", "Arrière latéral"), ("DR", "Arrière latéral"),
              ("OMC", "Milieu"), ("MC", "Milieu"), ("OM", "Ailier"), ("ML", "Ailier"), ("MR", "Ailier"), ("FC", "Finisseur"))
ORDRE_CAPACITES = ("End", "Vit", "Mar", "Tac", "Pos", "Pas", "Cen", "Tec", "Têt", "Tir", "Tdl")


def jeunes_suivis(liste: list, equipes: tuple) -> list:
    """Jeunes au potentiel d'au moins 15 ; professionnalisme très faible (≤ 3/8) après les autres."""
    mes = [j for j in liste if j["club"] in equipes and joueurs._age(j) < AGE_JEUNE and (j["potentiel"] or 0) >= joueurs.A_DEVELOPPER]
    faible = lambda j: j["pro"] is not None and int(j["pro"][0]) <= 3  # noqa: E731
    return sorted(mes, key=lambda j: (faible(j), -j["potentiel"], j["nom"]))


def programme(j: dict) -> str:
    poste = j["poste"] or ""
    return next((p for debut, p in PROGRAMMES if poste.startswith(debut)), "?")


def a_changer(j: dict) -> bool:
    return programme(j) != "?" and not (j.get("programme") or "").startswith(programme(j) + " (")


def plan_du_jour(suivis: list, scouts: list) -> list:
    """[(scout, joueur)] : chaque scout libre une seule fois ; d'abord les spécialistes qui manquent, puis un 2e avis."""
    libres = [s["name"] for s in scouts if s.get("libre")]
    plan = []
    for j in suivis:
        for nom in joueurs.a_envoyer(j, scouts):
            if nom in libres:
                libres.remove(nom)
                plan.append((nom, j["nom"]))
    for nom in list(libres):
        cible = next((j for j in suivis if len(set(j.get("rapports", []))) < joueurs.ASSEZ and nom not in j.get("rapports", [])
                      and joueurs.a_envoyer(j, scouts)), None)
        if cible:
            plan.append((nom, cible["nom"]))
    return plan


def seuil_titulaire(liste: list, equipe: str) -> float:
    """Niveau du 11e meilleur joueur de l'équipe : en dessous, pas titulaire."""
    niveaux = sorted((j["niveau"] for j in liste if j["club"] == equipe and j.get("niveau") is not None), reverse=True)
    return niveaux[10] if len(niveaux) > 10 else 0.0


def compo(j: dict, liste: list, principale: str, u23: str) -> str:
    n = j.get("niveau")
    if n is None:
        return "?"
    if (j.get("poste") or "").startswith("GK"):  # un seul gardien joue
        meilleur = max((x.get("niveau") or 0 for x in liste if x["club"] == j["club"] and (x.get("poste") or "").startswith("GK")), default=0)
        return "titulaire possible" if n >= meilleur else "banc"
    if j["club"] == principale:
        if n >= seuil_titulaire(liste, principale):
            return "titulaire possible"
        return f"🔁 non ; déplacer vers {u23.split()[-1]}" + (" (titulaire possible)" if n >= seuil_titulaire(liste, u23) else " (banc)")
    return "titulaire possible" if n >= seuil_titulaire(liste, u23) else "banc"


def _court(nom: str) -> str:
    return nom.split()[-1]


def sections(liste: list, scouts: dict, effectifs: dict) -> list:
    """effectifs = {groupe: [noms lus dans la page Joueurs]} : contrôle qu'aucun joueur n'est oublié."""
    out = []
    v = lambda x: x if x not in (None, "") else "?"  # noqa: E731
    for groupe, (principale, u23) in joueurs.GROUPES:
        suivis = jeunes_suivis(liste, (principale, u23))
        if not suivis:
            continue
        s = scouts.get(groupe) or []
        out += [f"## {groupe} — jeunes à suivre ({len(suivis)})", "",
                "| Joueur | Équipe | Âge | Potentiel | Pro | Scouter encore ? | Entraînement | Compo |", "|---|---|---|---|---|---|---|---|"]
        for j in suivis:
            manque = joueurs.a_envoyer(j, s)
            scout = f"oui : {joueurs._court(manque)}" if manque else f"non ({len(set(j.get('rapports', [])))} rapports)"
            train = f"🔁 {programme(j)} (au lieu de {v(j.get('programme'))})" if a_changer(j) else f"garder {v(j.get('programme'))}"
            out.append(f"| {j['nom']} | {_court(j['club'])} | {j['age']} | {j['potentiel']} | {v(j['pro'])} | {scout} | {train} | "
                       f"{compo(j, liste, principale, u23)} |")
        out += ["", f"## {groupe} — jeunes à suivre, capacités", "",
                "| Joueur | Poste | Niveau | " + " | ".join(ORDRE_CAPACITES) + " |", "|---|---|---|" + "---|" * len(ORDRE_CAPACITES)]
        for j in suivis:
            c = j.get("capacites") or {}
            out.append(f"| {j['nom']} | {v(j['poste'])} | {v(j.get('niveau'))} | " + " | ".join(str(c.get(k, "—")) for k in ORDRE_CAPACITES) + " |")
        out.append("")
        out += controle(groupe, liste, (principale, u23), effectifs.get(groupe) or [])
    return out


def controle(groupe: str, liste: list, equipes: tuple, effectif: list) -> list:
    fiches = {j["nom"] for j in liste if j["club"] in equipes}
    sans = [n for n in effectif if n not in fiches]
    out = [f"## {groupe} — contrôle", "", "| Point | Résultat |", "|---|---|",
           f"| Joueurs de l'effectif lu | {len(effectif)} |", f"| Fiches joueurs reçues | {len(fiches)} |",
           f"| Dans l'effectif, sans fiche | {'aucun' if not sans else ', '.join(sans)} |"]
    nouveaux = [n for n in fiches if effectif and n not in effectif]
    if nouveaux:
        out.append(f"| Fiche reçue, absent de l'effectif lu (rouvre la page Joueurs) | {', '.join(sorted(nouveaux))} |")
    return out + [""]


def a_faire(liste: list, scouts: dict) -> list:
    """Sections de l'onglet « À faire » (30/12 « j'ai rien compris ») : qui envoyer où, quel programme, qui doit jouer."""
    out = []
    for groupe, (principale, u23) in joueurs.GROUPES:
        suivis = jeunes_suivis(liste, (principale, u23))
        plan = plan_du_jour(suivis, scouts.get(groupe) or [])
        if plan:
            cibles = dict.fromkeys(qui for _, qui in plan)
            out += [f"## À faire — scouts à envoyer ({groupe})", "",
                    "Ouvre la fiche du joueur, bloc « Rapports de Scouts », bouton « Envoyer » sur la ligne du scout.", "",
                    "| Joueur à ouvrir | Scout à envoyer |", "|---|---|"]
            out += [f"| {qui} | {', '.join('🔁 ' + s for s, j in plan if j == qui)} |" for qui in cibles] + [""]
        train = [j for j in suivis if a_changer(j)]
        if train:
            out += [f"## À faire — entraînement à changer ({groupe})", "", "| Joueur | Mettre | Au lieu de |", "|---|---|---|"]
            out += [f"| {j['nom']} | 🔁 {programme(j)} | {j.get('programme') or '?'} |" for j in train] + [""]
        bas = [j for j in suivis if compo(j, liste, principale, u23).startswith("🔁")]
        if bas:
            court = u23.split()[-1]
            out += [f"## À faire — jeunes à passer en {court} ({groupe})", "",
                    f"Ils ne sont pas dans les 17 des {principale.split()[-1]}. En {court} : sur le banc, puis les faire entrer avec un "
                    "remplacement programmé. Routine par match de championnat : 0,05 s'il entre, 0,02 s'il reste sur le banc "
                    "([manuel](https://footballmanagerproject.com/Community/Guide/Topic?id=12)).", "",
                    "| Joueur | Bouton sur sa fiche | Dans la compo |", "|---|---|---|"]
            out += [f"| {j['nom']} | 🔁 « Changer d'Equipe » → {u23} | 🔁 remplaçant qui entre |" for j in bas] + [""]
    return out


def actions(liste: list, scouts: dict) -> list:
    """Lignes « À faire » : scouts du jour, entraînement à changer, jeunes à déplacer en U23."""
    out = []
    for groupe, (principale, u23) in joueurs.GROUPES:
        suivis = jeunes_suivis(liste, (principale, u23))
        plan = plan_du_jour(suivis, scouts.get(groupe) or [])
        if plan:
            out.append(("🟧 IMPORTANT", "Académie/Draft", f"{groupe} : envoyer {len(plan)} scouts (tableau « scouts à envoyer » plus bas)"))
        train = sum(a_changer(j) for j in suivis)
        if train:
            out.append(("🟧 IMPORTANT", "Entraînement", f"{groupe} : {train} programmes à changer (tableau « entraînement à changer » plus bas)"))
        bas = [_court(j["nom"]) for j in suivis if compo(j, liste, principale, u23).startswith("🔁")]
        if bas:
            out.append(("🟩 SUIVI", "Composition", f"{', '.join(bas)} : passer en {u23} et les faire entrer en match (tableau plus bas)"))
    return out

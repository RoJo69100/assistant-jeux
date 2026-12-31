"""La grande fiche Hockey Nation (30/12, utilisateur : « la fiche doit être la même forme que Team Soccer et Six Zero ») : une seule page pour tout.

  python -I pipelines/fiche_hockeynation.py --publiee <url>     note l'adresse de la page publiée, puis affiche le plan du jour avec ce lien

Écrite par aujourdhui_hockeynation.py à chaque passage : outputs/hockeynation/fiche-AAAA-MM-JJ.md et outputs/hockeynation/pages/fiche.html.
Dans l'ordre : à faire, une partie par match à préparer (compositions complètes, dans l'ordre des onglets du jeu), entraînement des 4 équipes,
effectifs sur 4 saisons (jusqu'au premier match PRO), recrutement, coachs et recruteurs, calendrier des contrôles.
Elle ne recalcule rien : fiches tactiques, plan d'entraînement, projection et blocs du que-faire sont repris tels quels (une seule vérité).
🔁 = à changer (rouge), ⬜ = vide dans le jeu ou pas encore connu (blanc). Test : python -I pipelines/test_fiche_hockeynation.py
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import debut_saison_hockeynation as ds  # noqa: E402
import etat_equipes_hockeynation as ee  # noqa: E402
import calendrier_exports  # noqa: E402
import fiche_html_teamsoccer as commun  # noqa: E402
import fiche_tactique_hockeynation as ft  # noqa: E402
import forme_commune as fc  # noqa: E402
import forme_hockeynation as fh  # noqa: E402
import heure_paris  # noqa: E402
import liens  # noqa: E402
import projection_hockeynation as ph  # noqa: E402

BASE = Path(__file__).resolve().parent.parent / "outputs" / "hockeynation"
MEMOIRE = "fiche-effectifs.json"  # {jour: {joueurs: {nom: équipe}, annees: [{équipe: [noms]}]}} : de quoi voir ce qui a changé depuis la veille
JOURS_GARDES, REPERE_J = 3, 10
CLUB = ("PRO", "FRM", "U21", "U17")
REGLABLE = ("PRO", "FRM")  # compétence choisie par nous ; en U21 et U17 le jeu la tire au hasard
NOMS_MATCH = {"PRO": "PRO", "HUA": "Huaraz Lamas", "ISL": "Islande", "ISL21": "Islande U21"}
CHANGER, INCONNU = "🔁 ", "⬜ "

# ------------------------------------------------------------------------------------------------ outils


def norme(nom) -> str:
    return re.sub(r"\s+", " ", str(nom or "")).strip().lower()


def pluriel(n, mot) -> str:
    return f"{n} {mot}{'s' if n > 1 else ''}"


def cases(n) -> str:
    return f"{pluriel(n, 'case')} à changer"


def table(entetes, rangs) -> list:
    propre = lambda c: str(c).replace("|", "/").replace("\n", " ")  # noqa: E731
    return ["| " + " | ".join(entetes) + " |", "|" + "---|" * len(entetes)] + ["| " + " | ".join(map(propre, r)) + " |" for r in rangs] + [""]


def rouges(lignes) -> int:
    return sum(l.count("🔁") for l in lignes if l.startswith("|"))


def cellules(ligne) -> list:
    return [c.strip() for c in ligne.strip().strip("|").split("|")]


def tableaux(lignes) -> list:
    """[(en-têtes, rangs)] des tableaux d'un bloc du que-faire."""
    res, bloc = [], []
    for l in [*lignes, ""]:
        if l.startswith("|"):
            bloc.append(cellules(l))
        elif bloc:
            res.append((bloc[0], [r for r in bloc[1:] if set("".join(r)) - set("-: ")]))
            bloc = []
    return res


# ------------------------------------------------------------------------------------------------ compositions

UNITE = lambda prefixe, places: [(f"{prefixe}-{n} {p}", f"Unité {n} {p}") for n in (1, 2) for p in places]  # noqa: E731
ONGLETS = [("Avants", [(f"L{n} {p}",) * 2 for n in (1, 2, 3, 4) for p in ("LW", "C", "RW")]),
           ("Défenseurs", [(f"L{n} {p}",) * 2 for n in (1, 2, 3) for p in ("LD", "RD")]),
           ("Gardiens", [("G titulaire", "Titulaire"), ("G remplaçant", "Remplaçant")]),
           ("Supériorité (PP)", [(f"PP{n} {p}",) * 2 for n in (1, 2) for p in ("LW", "C", "RW", "D", "ANY")]),
           ("Infériorité à 4 (PK)", UNITE("PK4", ("FW1", "FW2", "LD", "RD"))),
           ("Infériorité à 3 (PK)", UNITE("PK3", ("FW", "LD", "RD"))),
           ("4 contre 4", UNITE("4V4", ("FW1", "FW2", "LD", "RD"))),
           ("Gardien retiré", [("EXT FW1", "FW1"), ("EXT FW2", "FW2"), ("tirs au but", "Tirs au but"), ("mises au jeu", "Mises au jeu")]),
           ("Plan de jeu", [(lib, lib.capitalize()) for lib, _ in ft.PLAN.values()])]


def lire_compo(texte) -> dict:
    """{case: (dans le jeu, à mettre, à changer)} : le tableau à saisir d'une fiche tactique, sans ses annexes."""
    res = {}
    for l in texte.split("## Annexe")[0].splitlines():
        c = cellules(l) if l.startswith("|") else []
        if len(c) >= 3 and c[0] != "poste" and not c[0].startswith("**") and set(c[0]) - set("-: "):
            res[c[0].replace("🔁", "").strip()] = (c[1], c[2], "🔁" in c[0])
    return res


def releve_compo(texte) -> str:
    m = re.search(r"Lineup A lue dans l'export Lineups du (\d{2}/\d{2})", texte)
    return m[1] if m else ""


def instructions(lu) -> tuple:
    """Plan de jeu des unités spéciales : ce qui est en place dans le jeu. lu : (type, nombre) de la dernière page Lineups, None si pas lue."""
    if lu is None:
        return f"{INCONNU}pas lu à ce passage", ""
    genre, n = lu
    if genre in (None, "null") or n == 0:
        return "aucune instruction, rien à ajouter", ""
    return (f"garde {'l’instruction' if n == 1 else f'les {n} instructions'} en place" if n else "garde ce qui est en place"), ""


def partie_match(m, jour) -> list:
    """Une partie par match : la composition complète, onglet par onglet, même quand rien ne change."""
    d, limite = m["quand"], m["quand"] - dt.timedelta(hours=1)
    compo, gel = m["compo"], m.get("gel")
    jeu_lu, n = bool(m["releve"]), 0 if gel else sum(x[2] for x in compo.values())
    quand = f"aujourd'hui {d:%H:%M}" if d.date() == jour else f"{d:%d/%m %H:%M}"
    fin = f"{limite:%H:%M}" if limite.date() == jour else f"le {limite:%d/%m %H:%M}"
    suite = "" if compo and not n and (gel or jeu_lu) else f" : à saisir avant {fin}"
    out = [f"## {m['nom']} contre {m['adv']}, {quand}{suite}", ""]
    if not compo:
        return out + ["Composition pas encore calculée : elle vient avec le plan, après tes exports.", ""]
    if gel:
        dit = gel
    elif not jeu_lu:
        dit = "Ta composition du jeu n'a jamais été relevée : saisis tout."
    else:
        dit = (cases(n) if n else "Rien à changer, c'est déjà ta composition") + f" (relevé du jeu le {m['releve']})."
    if m["fiche_du"] != jour:
        dit += f" Composition calculée le {m['fiche_du']:%d/%m}, refaite après tes exports."
    out += [dit, ""]
    vues = set()
    for onglet, places in ONGLETS:
        rangs = []
        for case, nom in places:
            if case not in compo:
                continue
            vues.add(case)
            jeu, mettre, change = compo[case]
            if mettre.startswith("rien à saisir"):
                rangs.append((nom, "automatique, rien à saisir", ""))
            else:
                change = change and not gel
                rangs.append((nom, (CHANGER if change else "") + mettre, jeu if change else "" if jeu_lu else f"{INCONNU}pas relevé"))
        out += table((onglet, "À mettre", "Dans le jeu"), rangs) if rangs else []
    autres = [(c, (CHANGER if x[2] and not gel else "") + x[1], x[0] if x[2] else "") for c, x in compo.items() if c not in vues]
    out += table(("Autres cases", "À mettre", "Dans le jeu"), autres) if autres else []
    return out + table(("Plan de jeu des unités spéciales", "À mettre", "Dans le jeu"), [("Instructions par ligne", *instructions(m.get("instructions")))])


# ------------------------------------------------------------------------------------------------ entraînement

AU_MAX = "aucune compétence ouverte"  # aujourdhui_hockeynation.bloc_entrainement


def note_max(j) -> str:
    if j is None or j.get("note") is None:
        return f"{INCONNU}pas lue"
    return f"{j['note']:.0f} ({j['pot_max']})" if j.get("pot_max") is not None else f"{INCONNU}{j['note']:.0f} (max pas lu)"


def ranger_equipe(plan, noms) -> list:
    """Le plan d'une équipe, du rang 1 au dernier : les joueurs qui progressent, puis ceux qui sont au plafond (dans l'ordre du jeu, pour ne rien
    changer sans raison)."""
    ouverts = [x for x in plan if x[0] != "fin de liste"]
    place = {norme(n): i for i, n in enumerate(noms or [])}
    return ouverts + sorted((x for x in plan if x[0] == "fin de liste"), key=lambda x: place.get(norme(x[1]), 99))


def partie_entrainement(eq, e) -> list:
    """Un tableau vertical par équipe, tous les joueurs. e : {plan, noms, releve, reglage, gel, joueurs, ou} ; ou : {nom: équipe où il doit être},
    celle de l'effectif ou celle où le plan dit de le bouger."""
    plan, noms, gel, ou = ranger_equipe(e["plan"], e["noms"]), e["noms"], e.get("gel"), e["ou"]
    ici = {norme(ph.court(j)): j for j in e["joueurs"] if ou[j["nom"]] == eq}
    autres = {norme(ph.court(j)): j for j in e["joueurs"] if ou[j["nom"]] != eq}
    competence, reglage, rangs = eq in REGLABLE, e["reglage"], []

    def nom_dit(joueur):
        j = ici.get(norme(joueur))
        if j is None and norme(joueur) in autres:
            return f"{joueur} (va en {ou[autres[norme(joueur)]['nom']]})"
        return joueur + (f" (vient de {j['equipe']})" if j and j["equipe"] != eq else "")
    for i, (rang, joueur, comp, coach) in enumerate(plan, 1):
        plafond = rang == "fin de liste"
        jeu = (noms[i - 1] if i <= len(noms) else "pas classé") if noms is not None else None
        bouge = not gel and not plafond and jeu is not None and norme(jeu) != norme(joueur)
        qui = (CHANGER if bouge else "") + nom_dit(joueur)
        vu = jeu if bouge else "" if jeu is not None or gel else f"{INCONNU}pas relevé"
        ligne = [i, qui, note_max(ici.get(norme(joueur)) or autres.get(norme(joueur)))]
        if competence:
            actuel = (reglage or {}).get(norme(joueur), "pas réglée")
            if plafond:
                c, avant = "tout est au plafond", ""
            elif comp.startswith("⚠"):
                c, avant = (CHANGER if not gel else "") + re.sub(r"^⚠ (.+?) au maximum.*", r"\1 est au plafond : prends-en une autre", comp), ""
            elif reglage is None and not gel:
                c, avant = comp, "pas relevée"
            else:
                c, avant = (CHANGER + comp, actuel) if actuel != comp and not gel else (comp, "")
            vu = " · ".join(x for x in (vu, f"compétence {avant}" if avant else "") if x)
            ligne += [c, coach or "", INCONNU + vu if avant.startswith("pas ") else vu]  # 30/12 (utilisateur) : « tu verrais du blanc »
        else:
            ligne.append(vu)
        rangs.append(ligne)
    absents = [j for k, j in ici.items() if k not in {norme(x[1]) for x in plan}]
    for j in absents:
        rangs.append(["—", nom_dit(ph.court(j)), note_max(j)] + ([f"{INCONNU}pas connue", "", ""] if competence else [f"{INCONNU}rang pas calculé"]))
    tete = ("Rang", "Joueur", "Note (max)") + (("Compétence", "Coach") if competence else ()) + ("Dans le jeu",)
    n = sum(str(c).startswith(CHANGER) for r in rangs for c in r)
    if gel:
        dit = gel
    elif noms is None:
        dit = f"Ordre jamais relevé dans le jeu : saisis tout, puis exporte Training {eq}."
    else:
        dit = (cases(n) if n else "Rien à changer") + f" (relevé du jeu le {e['releve']:%d/%m})."
    if not competence:
        dit += " Ici le jeu choisit la compétence au hasard : seul l'ordre se règle."
    if absents:
        geste = "Exporte" if all(j["equipe"] == eq for j in absents) else f"{'Bouge-les' if len(absents) > 1 else 'Bouge-le'} d'abord, puis exporte"
        dit += f" Pas encore dans le plan : {', '.join(ph.court(j) for j in absents)}. {geste} Roster {eq}."
    if vagues := [ph.court(j) for j in ici.values() if j.get("note") is None or j.get("pot_max") is None]:
        dit += f" Potentiel pas lu : {', '.join(vagues)}. Exporte leur page de joueur."
    if e.get("declare") and e["releve"] and e["declare"] > e["releve"]:
        n, dit = 0, f"Tu l'as ressaisi à {e['declare']:%H:%M} : je le vérifie au prochain export."
    e["n"], e["absents"] = n, absents
    return [f"## Entraînement {eq}", "", dit, ""] + table(tete, rangs)


# ------------------------------------------------------------------------------------------------ effectifs, 4 saisons

EMOJI = {"future": "🟦", "devenir": "🟪", "vieux": "⬛", "inconnu": "⬜"}
LEGENDE = ("🟦 future star, 🟪 star en devenir, ⬛ 30 ans ou plus (part à la fin de son contrat), (−4) : points qui manquent pour le niveau PRO.")


def titulaires(annee0, compo) -> dict:
    """La saison en cours avec, en PRO, les 20 de la composition du prochain match : la fiche ne dit jamais « en trop » un joueur aligné."""
    tous = {j["nom"]: j for v in annee0["PRO"].values() for j in v} | {j["nom"]: j for j in annee0["en_plus"]["PRO"]}
    places = {p: [f"L{n} {p}" for n in range(1, q + 1)] for p, q in ph.QUOTA.items() if p != "G"} | {"G": ["G titulaire", "G remplaçant"]}
    postes = {p: [tous.get((compo.get(c) or ("", ""))[1]) for c in v] for p, v in places.items()}
    if not compo or any(j is None for v in postes.values() for j in v):
        return annee0
    pris = {j["nom"] for v in postes.values() for j in v}
    reste = sorted((j for n, j in tous.items() if n not in pris), key=lambda j: (-(j["note"] or 0), j["nom"]))
    return {**annee0, "PRO": postes, "en_plus": {**annee0["en_plus"], "PRO": reste}}


def a_bouger(texte) -> dict:
    """{nom: (équipe où il doit aller, pourquoi)} : les lignes « Bouge X (…) de PRO en U21 : … » du que-faire, seule source."""
    return {m[1].strip(): (m[2], (m[3] or "").strip(" .|")) for m in re.finditer(
        r"Bouge ([^(\n]+?) \([^)\n]*\) (?:de|d') ?\w+ en (PRO|FRM|U21|U17)\b(?: : ([^\n|;]+))?", texte)}


def releve_effectifs(annees, joueurs) -> dict:
    """Ce qu'on garde d'un jour pour voir, le lendemain, ce qui a changé."""
    noms = lambda a, e: sorted(j["nom"] for v in a[e].values() for j in v)  # noqa: E731
    return {"joueurs": {j["nom"]: j["equipe"] for j in joueurs}, "annees": [{e: noms(a, e) for e in CLUB} for a in annees]}


def repere(base, jour) -> tuple:
    """(jour, relevé) du dernier passage d'un jour d'avant ; à défaut, les effectifs de la page des équipes (sans date). (None, None) : rien."""
    f = Path(base) / MEMOIRE
    garde = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    avant = [j for j in garde if (jour - dt.timedelta(days=REPERE_J)).isoformat() <= j < jour.isoformat()]
    if avant:
        return dt.date.fromisoformat(max(avant)), garde[max(avant)]
    f = Path(base) / ee.SUIVI.name
    equipes = json.loads(f.read_text(encoding="utf-8")).get("equipes", {}) if f.exists() else {}
    joueurs = {v[0]: e for e in CLUB for v in (equipes.get(e) or {}).values()}
    return None, {"joueurs": joueurs, "annees": []} if joueurs else None


def garder(base, jour, releve) -> None:
    f = Path(base) / MEMOIRE
    garde = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    garde = {j: v for j, v in sorted(garde.items()) if j < jour.isoformat()}
    garde = dict(list(garde.items())[-(JOURS_GARDES - 1):]) | {jour.isoformat(): releve}
    f.write_text(json.dumps(garde, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def changements(avant, joueurs, bouger) -> list:
    """[(joueur, équipe, ce qui a changé depuis le relevé d'avant)] ; d'abord les joueurs à changer d'équipe."""
    hier, out = (avant or {}).get("joueurs"), []
    for j in joueurs:
        n, e = j["nom"], j["equipe"]
        dits = [] if hier is None or hier.get(n) == e else ["arrivé"] if n not in hier else [f"arrive de {hier[n]}"]
        if n in bouger:
            vers, pourquoi = bouger[n]
            dits.append(f"à bouger en {vers}" + (f" : {pourquoi}" if pourquoi else ""))
        if dits:
            out.append((n not in bouger, f"{n} ({ph.fmt(j['note'])})", e, ", ".join(dits)))
    out = [x[1:] for x in sorted(out, key=lambda x: x[0])]
    noms = {j["nom"] for j in joueurs}
    return out + [(n, e, "parti") for n, e in (hier or {}).items() if n not in noms]


def partie_effectifs(d) -> list:
    """d : {annees, joueurs, R, saison, avant: (jour, relevé), bouger, premier}. Rouge : place tenue par un joueur qui n'y était pas la veille."""
    annees, R, (jour_avant, avant), bouger = d["annees"], d["R"], d["avant"], d["bouger"]
    S = ph.saisons(d["saison"], R)
    depuis = f"depuis le {jour_avant:%d/%m}" if jour_avant else "depuis le relevé d'avant"
    chg = changements(avant, d["joueurs"], bouger)
    rien = "" if chg else "Aucun joueur arrivé, parti ou déplacé. " if avant else "Premier relevé : les changements se verront demain. "
    out = [f"## Effectifs : ce qui a changé {depuis}" if avant else "## Effectifs", "",
           rien + "Refait chaque jour jusqu'au premier match PRO" + (f" ({d['premier']:%d/%m})." if d.get("premier") else "."), ""]
    out += table(("Joueur", "Équipe", "Changement"), [(n, e, CHANGER + quoi) for n, e, quoi in chg]) if chg else []

    def nouveau(j, n, e):
        if not avant:
            return False
        if not n:
            return avant["joueurs"].get(j["nom"]) != e
        return j["nom"] not in (avant["annees"][n][e] if n < len(avant["annees"]) else avant["joueurs"])

    def case(j, n, e, manque=0):
        if j is None:
            return "**trou**" if e == "PRO" or not n else "—"
        t = " ".join(x for x in (EMOJI.get(ph.categorie(j), ""), ph.court(j), ph.fmt(j["note"])) if x)
        t += f" (−{manque})" if manque else " (à drafter)" if j.get("a_drafter") else ""
        return (CHANGER if nouveau(j, n, e) else "") + t
    manques = [ph.manques(a["PRO"], R) for a in annees]
    for e in CLUB:
        rangs = []
        for p, q in ph.QUOTA.items():
            for r in range(q):
                rangs.append([f"{p}{r + 1}"] + [case(a[e][p][r] if r < len(a[e][p]) else None, n, e, manques[n][p][r] if e == "PRO" else 0)
                                                for n, a in enumerate(annees)])
        if e == "PRO":
            rangs.append(["Moyenne"] + [f"{ph.moyenne(a['PRO']):.1f}".replace(".", ",") for a in annees])
        plus = annees[0]["en_plus"][e]
        dit = lambda j: f"{ph.court(j)} {j['poste']} {ph.fmt(j['note'])}" + (f" → {bouger[j['nom']][0]}" if j["nom"] in bouger else "")  # noqa: E731
        if plus:
            rouge = any(j["nom"] in bouger or nouveau(j, 0, e) for j in plus)
            rangs.append(["Sans place", (CHANGER if rouge else "") + ", ".join(map(dit, plus))] + [""] * (len(S) - 1))
        out += [f"## Effectif {e}, {S[0]} à {S[-1]}", ""] + ([LEGENDE, ""] if e == "PRO" else []) + table(("Place", *S), rangs)
    return out


# 30/12 (utilisateur : « je veux tous les effectifs […] les joueurs en plus dans chaque équipe, bien en rouge, pile le nombre ») : l'effectif
# d'aujourd'hui de chaque équipe rangé dans ses 20 places ; une place vide se remplit avec le meilleur de l'équipe d'en dessous (on ne fait que monter)
def _ranger(joueurs) -> dict:
    return {e: ph.repartir([j for j in joueurs if j["equipe"] == e]) for e in CLUB}


def _dit(j) -> str:
    return f"{ph.court(j)} {ph.fmt(j['note'])}"


def partie_places(joueurs) -> list:
    """Par équipe : combien de joueurs, qui est en trop, quelle place est vide et qui monte."""
    places, dessous, pris, rangs = _ranger(joueurs), dict(zip(CLUB, CLUB[1:])), set(), []
    for e in CLUB:
        postes, reste = places[e]
        vides = []
        for p, q in ph.QUOTA.items():
            for r in range(len(postes[p]), q):
                bas = sorted((j for j in joueurs if j["equipe"] == dessous.get(e) and p in j["postes"] and j["nom"] not in pris and j.get("contrat")),
                             key=lambda j: (j["poste"] != p, -(j["note"] or 0), j["nom"]))  # le poste principal d abord : rien à échanger
                pris.update(j["nom"] for j in bas[:1])
                vides.append(f"{p}{r + 1}" + (f" : monte {_dit(bas[0])} de {dessous[e]}" if bas else " : personne sous contrat à monter"))
        trop = ", ".join(f"{ph.court(j)} {j['poste']} {ph.fmt(j['note'])}" for j in reste)
        rangs.append((e, sum(j["equipe"] == e for j in joueurs), CHANGER + trop if trop else "aucun", CHANGER + " ; ".join(vides) if vides else "aucune"))
    detail = " ".join(f"{n} {p}," for p, n in ph.QUOTA.items()).rstrip(",")
    return ["## Joueurs en trop et places vides", "", f"{sum(ph.QUOTA.values())} places par équipe : {detail}.", ""] \
        + table(("Équipe", "Joueurs", "En trop", "Places vides"), rangs)


def partie_prevus(joueurs) -> list:
    """Effectif prévu des équipes sans composition à saisir (FRM, U21, U17) : les vraies compositions viennent avec l'export des matchs."""
    places, out = _ranger(joueurs), []
    for e in CLUB[1:]:
        postes = places[e][0]
        rangs = []
        for r in range(max(ph.QUOTA.values())):
            rang = [str(r + 1)]
            for p in ("LW", "C", "RW", "LD", "RD", "G"):
                rang.append(_dit(postes[p][r]) if r < len(postes[p]) else CHANGER + "vide" if r < ph.QUOTA[p] else "")
            rangs.append(rang)
        out += [f"## Effectif prévu {e}", "", "D'après les joueurs d'aujourd'hui ; la vraie composition vient avec l'export des matchs.", ""]
        out += table(("Ligne", "LW", "C", "RW", "LD", "RD", "Gardien"), rangs)
    return out


# ------------------------------------------------------------------------------------------------ recrutement, coachs, calendrier

def refuses(blocs) -> tuple:
    """(coachs, joueurs) qui ont refusé une offre, d'après le bloc du que-faire."""
    rangs = [r for _, t, lignes in blocs if t.startswith("Offres refusées") for _, rs in tableaux(lignes) for r in rs]
    return [r[0] for r in rangs if not r[1].startswith("Joueur")], [r[0] for r in rangs if r[1].startswith("Joueur")]


def scouts(blocs, texte, specialite) -> list:
    """Un seul tableau, un scout par ligne : à placer maintenant (ou sa mission), puis les joueurs à voir. specialite : {scout: « RD, États-Unis »}."""
    placer, mission, ensuite, reste, dits = {}, {}, {}, [], []
    for _, titre, lignes in blocs:
        if not titre.startswith("Scouts"):
            continue
        dits += [l for l in lignes if l.startswith("Scouts : ") or l.startswith("Plus aucun joueur")]
        for tete, rangs in tableaux(lignes):
            place = lambda motif: next((i for i, c in enumerate(tete) if re.match(motif, c)), None)  # noqa: B023, E731
            maintenant, suite, poste, ou = place("À placer"), place("Dans l'ordre|Ensuite"), place("Poste$"), place("Mission")
            if tete[0] != "Scout" or maintenant is None and suite is None:
                reste.append((tete, rangs))
                continue
            for r in rangs:
                if maintenant is not None and r[maintenant].startswith("n° "):
                    placer[r[0]] = r[maintenant] + (f" ({r[poste]})" if poste is not None and r[poste] not in r[maintenant] else "")
                elif ou is not None:
                    mission[r[0]] = r[maintenant] if r[ou] == "libre" else f"en mission, {r[ou]}"
                if suite is not None and r[suite].strip(" —"):
                    ensuite[r[0]] = r[suite]
    m = re.search(r"^En mission, rien à placer : (.+)$", texte, re.M)
    partis = m[1].strip(". ").split(", ") if m else []
    mission = {**{s: "en mission" for s in partis}, **mission}
    noms = list(dict.fromkeys([*placer, *mission, *ensuite, *specialite]))
    out = [x for l in dict.fromkeys(dits) for x in (l, "")]
    if noms:
        out += table(("Scout", "Spécialité", "Maintenant", "Ensuite, dans l'ordre"), [
            (s, specialite.get(s, ""), CHANGER + placer[s] if s in placer else mission.get(s, "—"), ensuite.get(s, "")) for s in noms])
    for tete, rangs in reste:
        out += table(tete, rangs)
    return out


def partie_recrutement(blocs, texte, specialite) -> list:
    out = ["## Recrutement", ""]
    if m := re.search(r"^Tes choix de draft : (.+)$", texte, re.M):
        out += [f"Tes choix de draft : {m[1]}.", ""]
    out += scouts(blocs, texte, specialite)
    for _, titre, lignes in blocs:
        if titre.startswith("Échanges demandés"):
            for tete, rangs in tableaux(fh.echanges_en_bref(lignes)):
                out += table(("Joueur demandé en échange", *tete[1:]), rangs)
            out += [x for l in lignes if l.startswith("- ") for x in (f"Échange : {l[2:]}", "")]
        elif titre.startswith("Agents libres"):
            for tete, rangs in tableaux(lignes):
                out += table(tete if tete[0] != "État" else ("Agent libre", *tete[1:]), rangs)
    partis = refuses(blocs)[1]
    out += [f"Agents libres qui ont refusé ton offre : {', '.join(partis)}.", ""] if partis else []
    return out if len(out) > 2 else out + ["Rien à recruter aujourd'hui.", ""]


def partie_coachs(blocs, staff, etat) -> list:
    """Qui est en place, qui est attendu. staff, etat : decisions_hockeynation (Q_STAFF, Q_ETAT_STAFF) ; None : pas lus à ce passage."""
    partis, prevus = refuses(blocs)[0], {}
    for _, titre, lignes in blocs:
        if titre.startswith("Coachs"):
            for tete, rangs in tableaux(lignes):
                for r in rangs:
                    c = dict(zip(tete, r))
                    if c.get("À la place de"):
                        prevus[c["À la place de"]] = c

    def attente(nom):
        c = prevus.get(nom)
        if not c:
            return "", ""
        qui = f"{c.get('Prendre', '?')}" + (f", {c['Âge']} ans" if c.get("Âge") else "") + f" ({c.get('Gain', '?')})"
        if c.get("Prendre") in partis:
            return qui, "a refusé, le suivant vient avec l'export Coach Center"
        return (qui, "offre faite, réponse attendue") if "faite" in c.get("État", "") else (CHANGER + qui, "offre à faire")
    infos = {(x["eq"], norme(x["nom"])): x for x in etat or ()}
    rangs = []
    for eq in CLUB:
        for s in sorted((x for x in staff or () if x["team_level"] == eq), key=lambda x: (not x["head_coach"], x["name"])):
            i = infos.get((eq, norme(s["name"].split()[-1]))) or {}
            plus = [f"{i['age']} ans" if i.get("age") else "", "intérimaire" if i.get("interim") else "", "retraite en fin de saison" if i.get("retraite") else ""]
            plus = ", ".join(x for x in plus if x)
            rangs.append((f"{'Head coach' if s['head_coach'] else 'Assistant'} {eq}", s["name"] + (f" ({plus})" if plus else ""), *attente(s["name"])))
    if not rangs:
        rangs = [(c.get("Poste", ""), nom, *attente(nom)) for nom, c in prevus.items()]
    out = ["## Coachs et recruteurs", ""]
    out += table(("Poste", "En place", "Remplaçant (gain)", "Où ça en est"), rangs) if rangs else ["Coachs en place : pas lus à ce passage.", ""]
    if partis:
        out += [f"Coachs qui ont refusé : {', '.join(partis)}.", ""]
    for _, titre, lignes in blocs:
        if titre.startswith("Recruteurs"):
            dit = " ".join(l for l in lignes if l.strip() and not l.startswith("|") and l.strip() != "---")
            dit = dit.split(" : ")[0].rstrip(".") + "." if dit.startswith("On garde") else dit
            out += ([dit, ""] if dit else []) + [x for tete, r in tableaux(lignes) for x in table(tete, r)]
    return out


# (premier jour, dernier jour, quoi) : skill hockeynation-match-calendrier (03-calendrier) et hockeynation-draft-scouting ; jours de la saison
CONTROLES = ((1, 35, "Coachs, agents libres, échanges et changements d'équipe : tout ferme à 21:00 ce jour-là"),
             (1, 63, "Prolongations : je te réponds « accepte » ou « refuse » à chaque réponse d'agent"),
             (4, 63, "Scouts : une cible par scout, dès qu'il revient de mission"),
             (44, 44, "Playoffs : composition et tactique refaites"),
             (49, 54, "Import Draft : 6 joueurs de 14 ans révélés, 1 à choisir"),
             (51, 61, "Deuxième fenêtre d'échanges"),
             (63, 63, "Youth Draft : tes choix à enregistrer 1 h avant"))


def partie_calendrier(jour, jour1, matchs) -> list:
    dit = lambda d: f"{heure_paris.JOURS[d.weekday()]} {d:%d/%m}"  # noqa: E731
    rangs = [("chaque jour", "Entraînement : une compétence au plafond ou un joueur qui arrive change la liste")]
    rangs += [(f"{dit(m['quand'])} {m['quand'] - dt.timedelta(hours=1):%H:%M}", f"Composition et tactique {m['nom']} contre {m['adv']}, à saisir avant cette heure")
              for m in sorted(matchs, key=lambda m: m["quand"])]
    for debut, fin, quoi in CONTROLES if jour1 else ():
        a, b = (jour1 + dt.timedelta(days=n - 1) for n in (debut, fin))
        if b >= jour:
            rangs.append((dit(a) if a == b else f"jusqu'au {dit(b)}" if a <= jour else f"du {a:%d/%m} au {b:%d/%m}", quoi))
    return ["## Calendrier des contrôles", ""] + table(("Quand", "Ce qui se décide"), rangs)


# ------------------------------------------------------------------------------------------------ que-faire court et fiche

def sans_entrainement(lignes) -> list:
    """Le détail du jour sans les listes d'entraînement : elles sont entières dans la fiche, avec leur seul compte de cases."""
    garde, saute = [], False
    for l in lignes:
        if l.startswith("### "):
            saute = bool(re.match(r"### (Entraînement|Ordre de choix) ", l))
        if not saute:
            garde.append(l)
    return garde


def alleger(p, g) -> dict:
    """Le que-faire sans ce qui est recopié dans la fiche : une ligne par sujet avec le nombre de cases, aucun long tableau de saisie.
    g : {matchs, entrainement, lien, effectifs}."""
    p = {**p, "details": dict(p["details"]), "faire": list(p["faire"]), "cache": sans_entrainement(p["cache"])}
    garde, saute = [], False
    for l in p["details"].get(fc.FAIRE, ()):
        if m := re.fullmatch(r"\*\*(.+)\*\*", l):
            saute = bool(re.match(r"(Entraînement|Ordre de choix) ", m[1]) or any(m[1].startswith(f"{x['nom']} contre ") for x in g["matchs"]))
        if not saute:
            garde.append(l)
    p["details"][fc.FAIRE] = garde
    faire = []
    for prio, cat, action in p["faire"]:
        m = next((x for x in g["matchs"] if action.startswith(f"{x['nom']} contre ") and x["compo"] and not x.get("gel")), None)
        if cat == "Entraînement" and re.match(r"(Entraînement|Ordre de choix) (PRO|FRM|U21|U17)\b.*(recopier|détail|\d+ cases?\b)", action):
            continue
        if m and (t := re.match(r"(.+?— avant (?:\d{2}/\d{2} )?\d{2}:\d{2}) : ", action)):
            n = sum(x[2] for x in m["compo"].values())
            if m["releve"] and not n:  # 31/12 : rien à changer, rien d'affiché
                continue
            action = f"{t[1]} : " + (cases(n) if m["releve"] else "composition à saisir en entier")
        faire.append((prio, cat, action))
    a_changer = [f"{e['n']} en {eq}" for eq, e in g["entrainement"].items() if e.get("n") and not e.get("gel")]
    if a_changer:
        faire.append(("🟧 IMPORTANT", "Entraînement", "cases à changer : " + ", ".join(a_changer)))
    p["faire"] = sorted(faire, key=lambda l: fc.RANG.get(l[0][:1], 3))
    if g.get("effectifs"):
        p["notes"] = [n for n in p["notes"] if not str(n).startswith("Fiche de saison")]
    if g.get("lien"):
        p["lien"] = g["lien"]
    return p


def partie_a_faire(p) -> list:
    """Le même tableau que le que-faire, avec les exports qui manquent encore."""
    texte = fc.rendre({**p, "lien": None})
    m = re.search(rf"^### {fc.FAIRE}\n+((?:\|[^\n]*\n)+)", texte, re.M)
    lignes = m[1].strip().split("\n") if m else [fc.VIDE]
    pages = [str(e[0]) for e in p.get("exports") or ()]
    lignes = [re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", re.sub(r" \(\[[^\]]*\]\([^)]*\)\)", "", l)).replace("tableau dessous", "tableau plus bas") for l in lignes]  # tout est sur cette page
    return ["## À faire", "", *lignes, ""] + ([f"Avant, exporte : {' ; '.join(pages)}.", ""] if pages else []) + [
        "🔁 = case à changer dans le jeu ; ⬜ = vide dans le jeu, ou pas encore connu.", ""]


def fiche(d) -> str:
    """Le Markdown de la fiche. d : voir assembler()."""
    out = [f"# Hockey Nation — fiche du {d['maintenant']:%d/%m %H:%M}", ""] + partie_a_faire(d["p"])
    out += partie_places(d["joueurs"]) if d.get("joueurs") else []
    for m in d["matchs"]:
        out += partie_match(m, d["jour"])
    out += partie_prevus(d["joueurs"]) if d.get("joueurs") else []
    out += [l for eq in CLUB for l in d["entrainement"][eq]["lignes"]]
    out += partie_effectifs(d["effectifs"]) if d.get("effectifs") else ["## Effectifs", "", d["sans_effectifs"], ""]
    out += partie_recrutement(d["blocs"], d["texte"], d["specialite"]) + partie_coachs(d["blocs"], d["staff"], d["etat"])
    out += partie_calendrier(d["jour"], d["jour1"], d["matchs"]) + ([d["exports_semaine"], ""] if d.get("exports_semaine") else [])
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out))


# ------------------------------------------------------------------------------------------------ page

EQUIPE = ((r"U17\b", "U17"), (r"Islande U21\b", "ISL21"), (r"Islande\b", "ISL"), (r"Huaraz Lamas\b", "HUA"), (r"U21\b", "U21"), (r"FRM\b", "FRM"), (r"PRO\b", "PRO"))


def couleur(titre):
    """Classes d'une partie, d'après son titre : l'équipe (sa couleur), et « demi » pour les tableaux qui se mettent côte à côte."""
    t = titre.removeprefix("## ").split(" contre ")[0]
    if not re.match(r"(Entraînement|Effectif) |PRO$|Huaraz|Islande", t):
        return None
    eq = next((e for motif, e in EQUIPE if re.search(motif, t)), None)
    return f"eq-{eq.lower()}{' demi' if re.match(r'(Entraînement|Effectif) ', t) else ''}" if eq else None


CSS = ("main{max-width:1480px;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 28px}main>*{grid-column:1/-1}main>section.demi{grid-column:auto}"
       "main>.legend{justify-self:start;margin:0}section{display:flex;flex-wrap:wrap;gap:0 18px;align-items:flex-start;align-content:flex-start}"
       "section>h2,section>p{flex:1 0 100%;max-width:none;box-sizing:border-box;margin-bottom:4px}h2{padding:4px 8px;border-radius:4px;background:var(--grp);scroll-margin-top:8px}"
       ".tw{max-width:100%;margin:8px 0}table{min-width:0}td.vide{background:#fff;color:#101418;outline:1px dashed #8a949e;outline-offset:-2px}"
       "td.star{background:#bcdcff;color:#101418}td.devenir{background:#e0ccff;color:#101418}td.vieux{background:#d9dee3;color:#101418}td.trou{color:var(--mut);font-weight:600}"
       "nav{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0}nav a{padding:4px 10px;border:1px solid var(--line);border-radius:4px;background:var(--card);color:inherit;text-decoration:none}"
       "@media(max-width:1000px){main{display:block}section+section{margin-top:8px}}"
       + "".join(f".eq-{e.lower()} th,h2.eq-{e.lower()}{{background:hsl({t} 65% 86%);color:#101418;border-color:hsl({t} 45% 62%)}}"
                 f"h2.eq-{e.lower()}{{border-left:10px solid hsl({t} 60% 38%)}}" for e, t in ee.TEINTES.items()))
DESCRIPTION = ("Fiche de saisie pour un jeu de gestion de hockey : compositions, plan de jeu, entraînement, effectifs sur quatre saisons, "
               "recrutement et calendrier en tableaux, cases à changer en rouge.")
PASTILLES = (("🟦", "star"), ("🟪", "devenir"), ("⬛", "vieux"))
MENU = (("À faire", "À faire"), ("Joueurs en trop", "En trop"), ("Entraînement PRO", "Entraînement"), ("Effectif", "Effectifs"), ("Recrutement", "Recrutement"), ("Coachs", "Coachs"), ("Calendrier", "Calendrier"))


def page(texte) -> tuple:
    """(page HTML, nombre de cases à changer dans le jeu). Le rendu commun, puis : une section par titre, un menu, et une légende qui sépare ce qui
    est à saisir de ce qui a changé dans les effectifs."""
    texte = "\n".join(l for l in texte.splitlines() if not l.startswith("🔁 = "))  # la légende de la page le dit déjà
    brut, _ = commun.page(texte, "Fiche Hockey Nation", DESCRIPTION, classe=couleur, css=CSS)
    for signe, classe in PASTILLES:
        brut = re.sub(rf"<td>{signe} ", f'<td class="{classe}">', brut).replace(f'<td class="chg">{signe} ', '<td class="chg">')
    brut = brut.replace("<td><strong>trou</strong></td>", '<td class="trou">trou</td>')
    tete, *parts = brut.split("<h2")
    fin = "\n</main></body></html>\n"
    parts[-1] = parts[-1].removesuffix(fin)
    menu, sections, n = [], [], 0
    for i, part in enumerate(parts):
        classe = re.match(r' class="([^"]+)"', part)
        titre = re.sub(r"<[^>]+>", "", part.split(">", 1)[1].split("</h2>")[0])
        nom = titre.split(" contre ")[0] if " contre " in titre else next((court for debut, court in MENU if titre.startswith(debut)), None)
        if nom and nom not in [m[1] for m in menu]:
            menu.append((f"p{i}", nom))
        n += 0 if titre.startswith(("Effectif", "Joueurs en trop")) else part.count('class="chg"')
        sections.append(f'<section id="p{i}" class="{classe[1] if classe else ""}"><h2{part}</section>')
    legende = (f"En rouge : {n} case{'s' if n > 1 else ''} à changer dans le jeu" if n else "Rien à changer dans le jeu") + " ; dans les effectifs, le rouge montre les joueurs en trop, les places vides et ce qui a changé. En blanc : vide dans le jeu, ou pas encore connu."
    tete = re.sub(r'<p class="legend">.*?</p>', f'<p class="legend">{legende}</p>', tete)
    nav = "<nav>" + "".join(f'<a href="#{i}">{nom}</a>' for i, nom in menu) + "</nav>\n"
    return tete + nav + "\n".join(sections) + fin, n


def ecrire(texte, base=BASE) -> tuple:
    return commun.ecrire(texte, base, page, "fiche_hockeynation.py")


def adresse(base, jour, lien=None) -> str:
    """L'adresse à citer : la page publiée si elle montre cette fiche, sinon la fiche sur main."""
    m = re.search(r"\((https?://[^)]+)\)", lien or "")
    return m[1] if m else liens.lien(f"outputs/hockeynation/fiche-{jour.isoformat()}.md")


def publiee(url, base=BASE) -> str:
    """Note l'adresse, met le lien de la page dans le que-faire du jour, et rend ce que-faire (rien à relancer)."""
    commun.publiee(url, base)
    f = max(Path(base).glob("que-faire-*.md"))
    texte = f.read_text(encoding="utf-8").replace(adresse(base, dt.date.fromisoformat(f.stem[-10:])), url)
    f.write_text(texte, encoding="utf-8", newline="\n")
    return texte.split(fc.SEPARATION)[0]


# ------------------------------------------------------------------------------------------------ appel depuis la commande du jour

Q_INSTRUCTIONS = """select distinct on (endpoint) split_part(endpoint, '/', 3) as id, jsonb_typeof(l->'gameplan'->'instructions') as genre,
 case when jsonb_typeof(l->'gameplan'->'instructions') = 'array' then jsonb_array_length(l->'gameplan'->'instructions') end as n
 from silver.hn_api, jsonb_array_elements(body) l where route = '/team/:id/lineups' and l->>'id' = 'A' and split_part(endpoint, '/', 3) in ({ids})
 and captured_at > now() - interval '60 days' order by endpoint, captured_at desc"""


def lire_matchs(hn, donnees, blocs, jour, jour1, lire=None) -> list:
    """Un match par équipe dont on saisit la composition : le prochain encore modifiable, avec la fiche tactique du passage (sinon la dernière écrite
    cette saison). gel : ce que dit le que-faire quand il ne faut rien saisir."""
    jeux, res = hn.jeux_de(donnees), []
    for eq, nom, suffixe in hn.fiches_actives():
        ouverts = [j for j in hn.etat_equipe(jeux, eq, jour)[2] if j.get("modifiable") is not False]
        if not ouverts:
            continue
        j = min(ouverts, key=lambda x: hn.vers_dt(x["scheduled_at"]))
        texte, fiche_du = (donnees.get("fiches") or {}).get(eq), jour
        if not texte:
            vus = [f for f in sorted(ft.BRIEFS.glob(f"*-tactique-{suffixe}.md")) if (jour1 or jour).isoformat() <= f.name[:10] <= jour.isoformat()]
            texte, fiche_du = (vus[-1].read_text(encoding="utf-8"), dt.date.fromisoformat(vus[-1].name[:10])) if vus else ("", jour)
        dit = next((next((l for l in lignes if l.strip()), "") for _, t, lignes in blocs if t.startswith(f"{nom} contre ")), "")
        gel = re.sub(r" ?Fiche : \[.*", "", dit) if dit.startswith(("Aucune saisie", "Rien à changer aujourd'hui")) else None
        res.append({"eq": eq, "nom": nom, "adv": hn.adversaire(j) or "adversaire inconnu", "quand": hn.vers_dt(j["scheduled_at"]),
                    "compo": lire_compo(texte), "releve": releve_compo(texte), "fiche_du": fiche_du, "gel": gel})
    if lire and res:
        lu = ds.au_mieux(lire, Q_INSTRUCTIONS.format(ids=", ".join(f"'{ft.ID[m['eq']]}'" for m in res)), 10)
        par_id = {r[0]: (r[1], r[2]) for r in lu[1]} if lu else {}
        for m in res:
            m["instructions"] = par_id.get(ft.ID[m["eq"]])
    return sorted(res, key=lambda m: ("PRO", "HUA", "ISL", "ISL21").index(m["eq"]))


def lire_entrainement(hn, donnees, joueurs, bouger) -> dict:
    """{équipe: de quoi écrire son tableau} ; toujours les 4 équipes."""
    plan = hn.bloc_entrainement(donnees)
    ordres = {s["team_level"]: s for s in hn.divers(donnees, "saisi_ordre")}
    reglages = {s["team_level"]: s.get("reglage") or {} for s in hn.divers(donnees, "saisi_reglage")}
    vieux = [e.split()[1] for e, _, _ in hn.avant_saison(donnees) if e.startswith("Roster ")]
    res = {}
    for eq in CLUB:
        o = ordres.get(eq)
        gel = (f"Effectif d'avant la nouvelle saison : exporte Roster {eq}, ne saisis rien avant." if eq in vieux else
               "Ne touche à rien aujourd'hui : on attend que les joueurs qui changent d'équipe aient bougé." if eq in hn.gel_entrainement(donnees) else None)
        e = {"plan": plan.get(eq) or [], "noms": (o.get("noms") or []) if o else None, "releve": hn.vers_dt(o["releve"]) if o else None,
             "reglage": {norme(k): v for k, v in reglages[eq].items()} if eq in reglages else None, "gel": gel,
             "declare": (donnees.get("entrainement_fait") or {}).get(eq),
             "joueurs": joueurs, "ou": {j["nom"]: bouger.get(j["nom"], (j["equipe"],))[0] for j in joueurs}}
        e["lignes"] = partie_entrainement(eq, e)
        res[eq] = e
    return res


def lire_effectifs(hn, donnees, saison, matchs, bouger, jour, jour1, base) -> tuple:
    """(données de la partie Effectifs, ou None ; la phrase qui la remplace). Jusqu'au premier match PRO de la saison compris."""
    today = next(iter(hn.divers(donnees, "today")), {})
    ligue = [hn.vers_date(j["scheduled_at"]) for j in hn.jeux_de(donnees) if j.get("equipe") == "PRO" and j.get("game_type") == "League" and j.get("scheduled_at")]
    premier = min((x for x in ligue if not jour1 or x >= jour1), default=None)
    if premier and jour > premier:
        return None, f"La projection sur 4 saisons s'arrête au premier match PRO ({premier:%d/%m}) ; elle revient au début de la saison prochaine."
    if not saison or not saison.get("annees"):
        return None, "Effectifs pas lus à ce passage."
    pro = next((m for m in matchs if m["eq"] == "PRO"), {"compo": {}})
    annees = [titulaires(saison["annees"][0], pro["compo"]), *saison["annees"][1:]]
    numero = int(re.sub(r"\D", "", str(today.get("season") or 0)) or 0)
    return {"annees": annees, "joueurs": saison["joueurs"], "R": saison["R"], "saison": numero, "avant": repere(base, jour), "premier": premier,
            "bouger": bouger}, ""


def exports_semaine(hn, donnees) -> str:
    """« Exports de la semaine », comme dans les autres jeux ; les nations n'y sont pas tant qu'elles sont fermées."""
    suivies = {*CLUB, *(eq for eq, _, _ in hn.fiches_actives())}
    aware = lambda x: (x - heure_paris.decalage_regle(x.replace(tzinfo=dt.timezone.utc))).replace(tzinfo=dt.timezone.utc)  # noqa: E731  heure de Paris -> instant
    matchs = [(aware(hn.vers_dt(j["scheduled_at"])), f"{hn.NOMS[j['equipe']]} contre {hn.adversaire(j) or 'adversaire inconnu'}", f"page du match {hn.NOMS[j['equipe']]}")
              for j in hn.jeux_de(donnees) if j.get("equipe") in suivies and j.get("scheduled_at") and hn.vers_dt(j["scheduled_at"]) > donnees["maintenant"]]
    return calendrier_exports.de("hockeynation", hn.releves_du_plan(donnees), next(iter(hn.divers(donnees, "today")), {}), aware(donnees["maintenant"]),
                                 donnees.get("ouverts"), matchs)


def assembler(hn, donnees, texte, saison, jour, base, lire=None) -> dict:
    """Tout ce que la fiche affiche. texte : le que-faire avant sa mise en forme ; saison : données de début de saison, ou None."""
    blocs, jour1, bouger = fh.blocs(texte), hn.jour1_saison(donnees), a_bouger(texte)
    joueurs = (saison or {}).get("joueurs") or ((ds.au_mieux(lambda _: ph.effectif_base(), None, 20) or []) if lire else [])
    matchs = lire_matchs(hn, donnees, blocs, jour, jour1, lire)
    entrainement = lire_entrainement(hn, donnees, joueurs, bouger)
    effectifs, sans = lire_effectifs(hn, donnees, saison, matchs, bouger, jour, jour1, base)
    staff = donnees.get("staff") or {}
    d = {"maintenant": donnees["maintenant"], "jour": jour, "jour1": jour1, "matchs": matchs, "entrainement": entrainement, "effectifs": effectifs,
         "sans_effectifs": sans, "blocs": blocs, "texte": texte, "staff": staff.get("staff"), "etat": staff.get("etat"),
         "joueurs": joueurs, "specialite": {s["scout"]: ", ".join(x for x in (s.get("poste"), s.get("nation")) if x) for s in hn.lignes(donnees, "board")}}
    d["p"] = fh.grouper(alleger(fh.ranger(texte, donnees["maintenant"]), d))
    d["exports_semaine"] = exports_semaine(hn, donnees)
    return d


def passer(hn, donnees, texte, saison, jour, temps, lire=None) -> dict:
    """Écrit la fiche et la page du passage ; rend de quoi mettre le que-faire en forme (rendre, fichier). hn : le module de la commande du jour."""
    base = Path(hn.BASE)
    d = assembler(hn, donnees, texte, saison, jour, base, lire)
    sortie = fiche(d)
    base.mkdir(parents=True, exist_ok=True)
    (base / f"fiche-{jour.isoformat()}.md").write_text(sortie, encoding="utf-8", newline="\n")
    if d["effectifs"]:
        garder(base, jour, releve_effectifs(d["effectifs"]["annees"], d["effectifs"]["joueurs"]))
    lien, consigne = ecrire(sortie, base)
    if consigne and temps == 2:  # au temps 1, les exports vont encore tout changer : une seule publication par passage
        print(consigne.replace(", et relance la commande", ""), file=sys.stderr)  # --publiee affiche lui-même le que-faire
    elif consigne:  # la page publiée montre encore l'ancienne fiche : le lien va à celle du dépôt
        lien = None
    return {**d, "lien": adresse(base, jour, lien)}


def rendre(texte, maintenant, g) -> str:
    """Le que-faire du jour ; sans fiche (g vide : échec dit par la commande), le rendu d'avant, avec ses tableaux."""
    if not g or "## " not in texte:
        return fh.rendre(texte, maintenant)
    return fc.rendre(fh.grouper(alleger(fh.ranger(texte, maintenant), g)))


def fichier(texte, maintenant, g) -> str:
    if not g or "## " not in texte:
        return fh.fichier(texte, maintenant)
    reste = fc.details(fh.grouper(alleger(fh.ranger(texte, maintenant), g)))
    return rendre(texte, maintenant, g) + (fc.SEPARATION + reste if reste else "")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--publiee":
        sys.stdout.reconfigure(encoding="utf-8")
        print(publiee(sys.argv[2]))
    else:
        sys.exit(__doc__)

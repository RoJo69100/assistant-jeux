"""Grande fiche Hockey Nation : un cas par demande du 30/12, sans base ni réseau.

  python -I pipelines/test_fiche_hockeynation.py   (code 1 si un cas se trompe)

Jeu d'essai : le passage du 30/12 (fiches tactiques et que-faire réels, effectifs de la page des équipes du 29/12, écarts d'entraînement réels ;
compétences sans écart et coachs en place : exemples), dans pipelines/jeu_essai/hockeynation/.
"""
import contextlib
import copy
import datetime as dt
import io
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aujourdhui_hockeynation as hn  # noqa: E402
import fiche_hockeynation as fg  # noqa: E402

ESSAI = Path(__file__).resolve().parent / "jeu_essai" / "hockeynation"
JOUR, MAINTENANT = dt.date(2026, 12, 30), dt.datetime(2026, 12, 30, 10, 58)
LU = json.loads((ESSAI / "fiche-2026-12-30.json").read_text(encoding="utf-8"))
BRUT = (ESSAI / "que-faire-brut-2026-12-30.md").read_text(encoding="utf-8")
VRAI = ESSAI / "que-faire-2026-12-30.md"  # copie du que-faire réel du 30/12, celui qu'il a commenté
PRO, HUA = ((ESSAI / "grande_fiche" / f"2026-12-30-tactique-{e}.md").read_text(encoding="utf-8") for e in ("pro", "huaraz-lamas"))


def charger(**plus):
    """(données du passage du 30/12, données de début de saison) ; plus : clés remplacées."""
    lu = copy.deepcopy(LU)
    divers = [("today", {"day1": "2026-12-27", "season": 28, "season_day": 4})]
    divers += [("saisi_ordre", x) for x in lu["saisi_ordre"]] + [("saisi_reglage", x) for x in lu["saisi_reglage"]]
    divers += [("roster_equipe", {"team_level": e, "dernier_paris": "2026-12-30T09:07:00"}) for e in fg.CLUB]
    cles = list(lu["jeux"][0])
    d = {"divers": (["k", "v"], [(k, json.dumps(v, ensure_ascii=False)) for k, v in divers]),
         "plan": (["team_level", "ordre", "joueur", "competence", "coach"], [tuple(r) for r in lu["plan"]]),
         "jeux": (cles, [tuple(j[c] for c in cles) for j in lu["jeux"]]), "board": (["scout", "poste", "nation"], lu["board"]),
         "fiches": {"PRO": PRO, "HUA": HUA}, "staff": {"staff": lu["staff"], "etat": []}, "maintenant": MAINTENANT, **plus}
    R = fg.ph.reglages()
    return d, {"R": R, "joueurs": lu["joueurs"], "annees": [fg.ph.annee(lu["joueurs"], n, R) for n in range(R["saisons"] + 1)]}


class Commande:
    """Le module de la commande du jour, avec son dossier de sortie remplacé."""
    def __init__(self, base):
        self.BASE = Path(base)

    def __getattr__(self, nom):
        return getattr(hn, nom)


def passer(base, d, texte, s, jour, temps):
    """fg.passer, avec la consigne de publication gardée dans g["consigne"] au lieu d'être affichée."""
    with contextlib.redirect_stderr(io.StringIO()) as dit:
        g = fg.passer(Commande(base), d, texte, s, jour, temps)
    return {**g, "consigne": dit.getvalue()}


def passage(base, texte=BRUT, jour=JOUR, temps=2, saison=True, **plus):
    """(fiche écrite, que-faire, données de la fiche) d'un passage complet dans `base`."""
    d, s = charger(**plus)
    g = passer(base, d, texte, s if saison else None, jour, temps)
    return (Path(base) / f"fiche-{jour.isoformat()}.md").read_text(encoding="utf-8"), fg.rendre(texte, d["maintenant"], g), g


# ------------------------------------------------------------------------------------------------ lecture d'un rendu

def partie(texte, titre) -> str:
    """Une partie de la fiche, du titre `## …` au suivant."""
    m = re.search(rf"^## {titre}[^\n]*\n(.*?)(?=^## |\Z)", texte, re.M | re.S)
    return m[0] if m else ""


def rangs(texte) -> list:
    return [fg.cellules(l) for l in texte.splitlines() if l.startswith("|") and set(l) - set("|- ")]


def ordre(texte) -> list:
    """[(onglet, [cases])] d'une partie de match, dans l'ordre affiché."""
    return [(tete[0], [r[0] for r in rs]) for tete, rs in fg.tableaux(texte.splitlines())]


ONGLETS = [("Avants", ["L1 LW", "L1 C", "L1 RW", "L2 LW", "L2 C", "L2 RW", "L3 LW", "L3 C", "L3 RW", "L4 LW", "L4 C", "L4 RW"]),
           ("Défenseurs", ["L1 LD", "L1 RD", "L2 LD", "L2 RD", "L3 LD", "L3 RD"]), ("Gardiens", ["Titulaire", "Remplaçant"]),
           ("Supériorité (PP)", ["PP1 LW", "PP1 C", "PP1 RW", "PP1 D", "PP1 ANY", "PP2 LW", "PP2 C", "PP2 RW", "PP2 D", "PP2 ANY"]),
           "Infériorité à 4 (PK)", "Infériorité à 3 (PK)", "4 contre 4", "Gardien retiré", "Plan de jeu", "Plan de jeu des unités spéciales"]
EQUIPES = {e: [j for j in LU["joueurs"] if j["equipe"] == e] for e in fg.CLUB}


def cas():
    """(demande du 30/12, vrai ou faux, détail)."""
    with tempfile.TemporaryDirectory() as b:
        t, q, g = passage(b)
        html = (Path(b) / "pages" / "fiche.html").read_text(encoding="utf-8")
        yield from cas_sections(t, html)
        yield from cas_compositions(t)
        yield from cas_entrainement(t)
        yield from cas_que_faire(t, q, g)
        yield from cas_page(t, html)
    yield from cas_effectifs()
    yield from cas_places()
    yield from cas_recrutement(t)
    yield from cas_robustesse()


def cas_sections(t, html):
    titres = [l[3:].split(" contre ")[0].split(",")[0].split(" : ")[0] for l in t.splitlines() if l.startswith("## ")]
    yield "toutes les parties, dans l'ordre : à faire, matchs, entraînement, effectifs, recrutement, coachs, calendrier", titres == [
        "À faire", "Joueurs en trop et places vides", "PRO", "Huaraz Lamas", *(f"Effectif prévu {e}" for e in fg.CLUB[1:]), *(f"Entraînement {e}" for e in fg.CLUB), "Effectifs", *(f"Effectif {e}" for e in fg.CLUB), "Recrutement",
        "Coachs et recruteurs", "Calendrier des contrôles"], titres
    long = [l for bloc in re.split(r"^## .*$", t, flags=re.M)[1:] for l in [x for x in bloc.splitlines() if x and not x.startswith("|")][:1] if len(l) > 330]
    yield "des tableaux, une phrase courte par partie", long == [], long
    yield "du français simple : aucun nom de table, de fichier ou de code", not re.search(r"gold\.|silver\.|\.py|\.json|None|nan\b", t), re.findall(r".{20}(?:gold\.|silver\.|\.py|\.json|None|nan\b).{20}", t)


def cas_compositions(t):
    for nom, source in (("PRO contre", PRO), ("Huaraz Lamas contre", HUA)):
        p = partie(t, nom)
        o = ordre(p)
        yield f"{nom} : les onglets dans l'ordre de l'export, avants d'abord, PP en LW, C, RW, D, ANY", [x if isinstance(ONGLETS[i], tuple) else x[0]
               for i, x in enumerate(o)] == ONGLETS, o
        compo = fg.lire_compo(source)
        vus = [r[1].replace("🔁", "").strip() for r in rangs(p)]
        manque = [c for c, x in compo.items() if x[1] not in vus and "rien à saisir" not in x[1]]
        yield f"{nom} : composition complète, toutes les cases de la fiche tactique", len(compo) >= 57 and not manque and len(rangs(p)) == len(compo) + 1 + 10, (len(compo), len(rangs(p)), manque)
    p = partie(t, "PRO contre")
    faux = [r for r in rangs(p) if len(r) == 3 and r[1].startswith("🔁") != bool(r[2]) and r[2] != "Dans le jeu" and "⬜" not in r[1]]
    yield "en rouge les cases à changer seulement, avec ce qui est dans le jeu à côté", fg.rouges(p.splitlines()) == 24 and "24 cases à changer" in p and faux == [], faux
    h = partie(t, "Huaraz Lamas contre")
    yield "rien ne change : la composition reste affichée en entier, sans rouge", "Rien à changer" in h and "🔁" not in h and "| L1 LW | Lisa Huisman |" in h, h[:300]


def cas_entrainement(t):
    pro = rangs(partie(t, "Entraînement PRO"))
    yield "PRO commence au rang 1 : Jasiński y est, même s'il ne change pas", pro[1][:2] == ["1", "Jasiński"] and pro[1][-1] == "", pro[1]
    for e in fg.CLUB:
        p = partie(t, f"Entraînement {e}")
        rs = rangs(p)[1:]
        noms = {re.sub(r"🔁| \(.*", "", r[1]).strip() for r in rs}
        absents = [fg.ph.court(j) for j in EQUIPES[e] if fg.ph.court(j) not in noms]
        n = [r[0] for r in rs if r[0] != "—"]
        yield f"{e} : un tableau de haut en bas, tous les rangs, personne d'oublié", absents == [] and n == [str(i) for i in range(1, len(n) + 1)] and len(rangs(p)[0]) <= 6, (absents, n[:3])
    for e, nom in (("FRM", "Arhosuo"), ("PRO", "Arnold"), ("PRO", "Jóhannesson"), ("U21", "van Hoorn"), ("U21", "Krenn")):
        yield f"{nom} est dans la liste {e}", any(nom in r[1] for r in rangs(partie(t, f"Entraînement {e}"))), ""
    yield "un nouveau sans compétence : en blanc dans le jeu, la compétence à mettre en rouge", any(
        "Arhosuo" in r[1] and r[3].startswith("🔁") and r[5].startswith("⬜") and "pas réglée" in r[5] for r in rangs(partie(t, "Entraînement FRM"))), ""
    yield "le joueur qui doit changer d'équipe est dit dans les deux listes", "Jóhannesson (va en U21)" in partie(t, "Entraînement PRO") \
        and "Jóhannesson (vient de PRO)" in partie(t, "Entraînement U21") and "Bouge-le d'abord, puis exporte Roster U21" in partie(t, "Entraînement U21"), ""
    u17 = partie(t, "Entraînement U17")
    yield "l'ordre U17 est là, même sans changement", "Rien à changer" in u17 and len(rangs(u17)) == 1 + len(EQUIPES["U17"]), u17[:200]
    with tempfile.TemporaryDirectory() as b:
        lu = copy.deepcopy(LU["joueurs"])
        next(j for j in lu if j["nom"].endswith("Roponen")).update(note=None, pot_max=None)
        lu.append({**lu[0], "nom": "Essai Nouveau", "equipe": "FRM", "poste": "LD"})
        d, s = charger()
        s = {**s, "joueurs": lu, "annees": [fg.ph.annee(lu, n, s["R"]) for n in range(s["R"]["saisons"] + 1)]}
        f = partie(fg.fiche(fg.assembler(Commande(b), d, BRUT, s, JOUR, Path(b))), "Entraînement FRM")
        yield "contrôle : le joueur absent du plan est nommé, le potentiel pas lu est blanc", "Pas encore dans le plan : Nouveau. Exporte Roster FRM." in f \
            and "Potentiel pas lu : Roponen" in f and re.search(r"Roponen \| ⬜", f), f[:500]
        d, s = charger()
        d["divers"] = (["k", "v"], [r for r in d["divers"][1] if r[0] not in ("saisi_ordre", "saisi_reglage")])
        f = fg.fiche(fg.assembler(Commande(b), d, BRUT, s, JOUR, Path(b)))
        yield "ordre jamais relevé : la liste reste entière, tout est à saisir", "Ordre jamais relevé dans le jeu : saisis tout, puis exporte Training U17." in f and "| 1 | Blais |" in f, ""


def cas_que_faire(t, q, g):
    yield "le que-faire donne une seule ligne vers la fiche", q.count("Fiche à recopier, cases à changer en rouge : [ouvrir la fiche](") == 1, ""
    yield "il ne recopie plus les longs tableaux de saisie", "| L1 LD |" not in q and "| Rang " not in q and "Ordre de choix" not in q, q[:1500]
    n = {e: x["n"] for e, x in g["entrainement"].items()}
    dits = [fg.rouges(partie(t, f"Entraînement {e}").splitlines()) for e in fg.CLUB]
    yield "les mêmes nombres dans le que-faire et dans la fiche", f"Cases à changer : {n['PRO']} en PRO, {n['FRM']} en FRM, {n['U21']} en U21" in q and dits == list(n.values()) \
        and "avant 03/01 16:15 : 24 cases à changer" in q, (n, dits)
    actions = lambda x: [re.sub(r" \(\[.*", "", r[1]).replace("tableau plus bas", "tableau dessous") for r in rangs(re.split(r"^\*\*", x, flags=re.M)[0])]  # noqa: E731
    yield "« À faire » : le même tableau des deux côtés", actions(partie(t, "À faire")) == actions(q.split("### À faire")[1].split("\n### ")[0]), partie(t, "À faire")
    vrai = VRAI.read_text(encoding="utf-8").split(fg.fc.SEPARATION)[0]
    noms = {fg.ph.court(j) for j in LU["joueurs"]} | {fg.norme(j["nom"]) for j in LU["joueurs"]}
    cites = {n for n in noms if re.search(rf"\b{re.escape(n)}\b", vrai)}
    perdus = sorted(n for n in cites if n not in t and n not in t.lower())
    yield f"chaque joueur du club cité dans le vrai que-faire du 30/12 ({len(cites)}) a sa place dans la fiche", len(cites) > 40 and perdus == [], perdus


def cas_page(t, html):
    yield "une seule page, à la même adresse, aux couleurs des équipes", all(f'class="eq-{e} demi"' in html for e in ("pro", "frm", "u21", "u17")) \
        and 'class="eq-hua"' in html and all(f"hsl({fg.ee.TEINTES[e]} 65% 86%)" in html for e in (*fg.CLUB, "HUA")) and html.count("<h1") == 1, ""
    a_saisir = fg.rouges([l for bloc in re.split(r"^(?=## )", t, flags=re.M) if not bloc.startswith(("## Effectif", "## Joueurs en trop")) for l in bloc.splitlines()])
    yield "la légende compte les cases à saisir, pas les effectifs", f"En rouge : {a_saisir} cases à changer" in html, (a_saisir, re.findall(r'legend">[^<]+', html))
    yield "aucun carré ni flèche laissé dans les cases", not re.search(r"<td[^>]*>[^<]*[🔁⬜🟦🟪⬛]", html), ""
    with tempfile.TemporaryDirectory() as b:
        d, s = charger()
        g = passer(b, d, BRUT, s, JOUR, 1)
        (Path(b) / "que-faire-2026-12-30.md").write_text(fg.fichier(BRUT, MAINTENANT, g), encoding="utf-8")
        avant = fg.rendre(BRUT, MAINTENANT, g)
        apres = fg.publiee("https://claude.ai/artifact/essai", Path(b))
        yield "page publiée : son lien remplace l'autre dans le que-faire du jour, sans rien relancer", "[ouvrir la fiche](https://claude.ai/artifact/essai)" in apres \
            and "[ouvrir la fiche](https://github.com/" in avant and apres.count("claude.ai") == 1, apres[-400:]
        g = passer(b, d, BRUT, s, JOUR, 1)
        yield "avant « fait » : la fiche est écrite, la page n'est pas encore à publier ; après : une seule page à publier", g["consigne"] == "" \
            and passage(tempfile.mkdtemp(dir=b))[2]["consigne"].count("Page à publier") == 1, g["consigne"]
        yield "au passage suivant, page inchangée : le même lien tout de suite", "https://claude.ai/artifact/essai" in fg.rendre(BRUT, MAINTENANT, g), ""
        import calendrier_exports
        vus = [{"route": r, "dernier": "2026-12-30T09:07:00"} for r in fg.ds.ROUTES.values()]
        d["divers"] = (d["divers"][0], d["divers"][1] + [("releve", json.dumps(v)) for v in vus])
        semaine = partie(fg.fiche(passer(b, d, BRUT, s, JOUR, 2)), "Exports de la semaine")
        yield "la fiche finit par les exports de la semaine : News chaque jour, matchs du club et de Huaraz", "Chaque jour : News du club" in semaine \
            and "| dim 03/01 | " in semaine and "17:15 PRO contre Forest Hills Rangers" in semaine and "Islande" not in semaine, semaine or calendrier_exports.TITRE
        assert "page à cases rouges" not in (g["lien"] or "")


def cas_effectifs():
    demain = JOUR + dt.timedelta(days=1)
    with tempfile.TemporaryDirectory() as b:
        t, _, _ = passage(b)
        e = partie(t, "Effectif PRO")
        yield "effectifs n à n+3, une colonne par saison", rangs(e)[0] == ["Place", "S28", "S29", "S30", "S31"] and len(rangs(e)) >= 22, rangs(e)[0]
        aligne = [r[1] for r in rangs(partie(t, "PRO contre"))[1:19]]
        sans = next(r[1] for r in rangs(e) if r[0] == "Sans place")
        yield "un joueur aligné n'est jamais « sans place »", "Arnold" not in sans and "Lukas Arnold" in " ".join(aligne) and "Stampfli" in sans, sans
        yield "Jóhannesson : l'équipe où le bouger est dite", "Jóhannesson LW 59 → U21" in sans and "à bouger en U21" in partie(t, "Effectifs"), sans
        bouges = copy.deepcopy(LU["joueurs"])
        parti = next(j["nom"] for j in bouges if j["nom"].endswith("Stampfli"))
        bouges = [j for j in bouges if j["nom"] != parti]
        next(j for j in bouges if j["nom"].endswith("Jóhannesson"))["equipe"] = "U21"
        d, s = charger()
        s = {**s, "joueurs": bouges, "annees": [fg.ph.annee(bouges, n, s["R"]) for n in range(s["R"]["saisons"] + 1)]}
        sans_ligne = "\n".join(l for l in BRUT.splitlines() if "Bouge Kristinn" not in l)
        passer(b, d, sans_ligne, s, demain, 2)
        t = (Path(b) / f"fiche-{demain}.md").read_text(encoding="utf-8")
        p = partie(t, "Effectifs")
        yield "le lendemain : ce qui a changé depuis la veille, en rouge", "depuis le 30/12" in p and "| U21 | 🔁 arrive de PRO |" in p and f"| {parti} | PRO | 🔁 parti |" in p \
            and re.search(r"🔁 (🟦 |🟪 )?Jóhannesson 59", partie(t, "Effectif U21")), p
        jours = json.loads((Path(b) / fg.MEMOIRE).read_text(encoding="utf-8"))
        yield "deuxième passage du même jour : la veille reste la référence", list(jours) == ["2026-12-30", "2026-12-31"] and "depuis le 30/12" in partie(fg.fiche(
            fg.assembler(Commande(b), d, sans_ligne, s, demain, Path(b))), "Effectifs"), list(jours)
        d["maintenant"] = dt.datetime(2027, 1, 4, 9, 30)
        t = fg.fiche(fg.assembler(Commande(b), d, sans_ligne, s, dt.date(2027, 1, 4), Path(b)))
        yield "après le premier match PRO : plus de projection, une phrase", "s'arrête au premier match PRO (03/01)" in t and "## Effectif PRO" not in t, partie(t, "Effectifs")


def cas_recrutement(t):
    r = partie(t, "Recrutement")
    lignes = next(rs for tete, rs in fg.tableaux(r.splitlines()) if tete[0] == "Scout")
    yield "les scouts : un seul tableau, une ligne par scout, la même cible que le que-faire", len(lignes) == 6 and ["Darren McDonald", "RD, United States", "🔁 n° 6 Dennis Grewal (RD)",
                                                                                                                 "n° 98 Ed Parrott"] in lignes, lignes
    neuf = ("## À saisir aujourd'hui\n\n### Scouts\n\n| Scout | Mission | À placer | Poste | Ensuite |\n|---|---|---|---|---|\n| Darren McDonald | libre | n° 6 Dennis Grewal | RD | n° 98 Ed Parrott |\n"
            "| Frank Löffler | encore 3 jours | — |  | n° 56 Jona Straub |\n| Rob Gardner | libre | plus personne à voir |  | — |\n")
    x = {rg[0]: rg[2:] for _, rs in fg.tableaux(fg.scouts(fg.fh.blocs(neuf), neuf, {})) for rg in rs}
    yield "scouts : en mission, combien de jours encore ; plus personne à voir n'est pas une saisie", x == {
        "Darren McDonald": ["🔁 n° 6 Dennis Grewal (RD)", "n° 98 Ed Parrott"], "Frank Löffler": ["en mission, encore 3 jours", "n° 56 Jona Straub"], "Rob Gardner": ["plus personne à voir", ""]}, x
    yield "choix de draft et échanges demandés, sans chiffre inventé", "1er tour = n° 2" in r and "| Þórsson (LD, 18 ans, 56, potentiel 59-77) | 1er tour (n° 2) |" in r, r
    c = partie(t, "Coachs et recruteurs")
    yield "coachs en place, et ceux qui ont refusé", "| Head coach PRO | Esteban Soriano | Simo Kangassalo, 62 ans (+15) | a refusé" in c and "Coachs qui ont refusé : Jacob Boatwright" in c, c
    k = partie(t, "Calendrier")
    yield "calendrier : les matchs à préparer et les dates de la saison", "| dimanche 03/01 16:15 |" in k and "| jusqu'au samedi 30/01 |" in k and "| samedi 27/02 |" in k, k


def cas_robustesse():
    d, _ = charger()
    yield "si la fiche échoue, le fichier du jour garde ses tableaux", "| L1 LD |" in fg.fichier(BRUT, MAINTENANT, None) and "ouvrir la fiche" not in fg.rendre(BRUT, MAINTENANT, None), ""
    with tempfile.TemporaryDirectory() as b:
        t, q, g = passage(b, fiches={}, staff={}, mouvements_en_attente=True)
        yield "avant tes exports : tout est montré, rien n'est rouge en entraînement", "Ne touche à rien aujourd'hui" in partie(t, "Entraînement PRO") and "🔁" not in partie(t, "Entraînement PRO") \
            and "| 1 | Jasiński" in t and "Coachs et recruteurs" in t, partie(t, "Entraînement PRO")[:300]
        t, _, _ = passage(b, saison=False)
        yield "effectifs pas lus : c'est dit, le reste de la fiche sort", "Effectifs pas lus à ce passage." in t and "| L1 LW | Soma Yokoyama |" in t, partie(t, "Effectifs")
    m = {"nom": "PRO", "adv": "X", "quand": dt.datetime(2027, 1, 3, 17, 15), "compo": fg.lire_compo(PRO), "releve": "23/12", "fiche_du": JOUR}
    dit = lambda **k: "\n".join(fg.partie_match({**m, **k}, JOUR))  # noqa: E731
    yield "le jour où l'adversaire ou les mouvements sont attendus : la composition reste, sans rouge", "🔁" not in dit(gel="Aucune saisie aujourd'hui.") and "L4 RW" in dit(gel="Aucune saisie aujourd'hui."), ""
    yield "composition du jeu jamais relevée : dit, et en blanc", "saisis tout" in dit(releve="") and "⬜ pas relevé" in dit(releve=""), dit(releve="")[:400]
    yield "plan de jeu des unités spéciales : ce qui est en place est gardé", "aucune instruction, rien à ajouter" in dit(instructions=("array", 0)) and "garde les 3 instructions en place" in dit(instructions=("array", 3)) \
        and "⬜ pas lu" in dit(instructions=None), ""


def rendu():
    return [(n, bool(ok)) for n, ok, _ in cas()]


def cas_places():
    j = lambda nom, eq, poste, note: {"nom": f"X {nom}", "equipe": eq, "poste": poste, "postes": [poste], "note": note, "contrat": True}  # noqa: E731
    joueurs = [j(f"C{i}", "FRM", "C", 50 + i) for i in range(3)] + [j(f"U{i}", "U21", "C", 40 + i) for i in range(5)]
    places = "\n".join(fg.partie_places(joueurs))
    yield "30/12 : la place vide dit qui monte de l'équipe d'en dessous, en rouge", "| FRM | 3 |" in places and "C4 : monte U4 44 de U21" in places, places[:900]
    yield "30/12 : les joueurs en trop sont nommés en rouge", "| U21 | 5 | " + fg.CHANGER + "U0 C 40" in places, places
    signe = "\n".join(fg.partie_places([{**x, "contrat": x["nom"] == "X U3"} for x in joueurs]))
    yield "30/12 : seul un joueur sous contrat est proposé à la montée", "C4 : monte U3 43 de U21" in signe, signe[:900]
    aucun = "\n".join(fg.partie_places([{**x, "contrat": False} for x in joueurs]))
    yield "30/12 : personne sous contrat, la place est dite vide", "C4 : personne sous contrat" in aucun, aucun[:900]
    prevus = "\n".join(fg.partie_prevus(joueurs))
    yield "30/12 : un effectif prévu pour FRM, U21 et U17, places vides marquées", all(f"## Effectif prévu {e}" in prevus for e in ("FRM", "U21", "U17")) and fg.CHANGER + "vide" in prevus, prevus[:600]


def main() -> int:
    ko = n = 0
    for nom, ok, detail in cas():
        n, ko = n + 1, ko + (not ok)
        print("OK   " if ok else "ECHEC", nom, "" if ok else f": {str(detail)[:900]}")
    print(f"{n - ko}/{n}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

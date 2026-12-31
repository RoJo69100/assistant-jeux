"""Tennis Web Manager — que faire du tour (lundi et jeudi, 8 h) et fiche de toutes les semaines jusqu'à la fin de la saison 2.

  python -I pipelines/aujourdhui_tenniswebmanager.py             que-faire du tour à préparer, fiche et page
  python -I pipelines/aujourdhui_tenniswebmanager.py --exports   la liste des exports seule

Aucune base lue (consigne de l'utilisateur) : l'état des joueurs vient de outputs/tenniswebmanager/etat.json, un relevé par
passage. Les prévisions sont des calculs, pas des mesures. Saison 2 : simulation/simulation_saison2.py (calendrier unique).
Règles du jeu : outputs/tenniswebmanager/REPRISE.md, § 6. Test : pipelines/test_aujourdhui_tenniswebmanager.py.
"""
import functools
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aujourdhui as auj  # noqa: E402
import calendrier_exports  # noqa: E402
import fiche_html_tenniswebmanager  # noqa: E402
import heure_paris  # noqa: E402
import plan_commun  # noqa: E402
import veille_tenniswebmanager as veille  # noqa: E402
from plan_commun import IMPORTANT, RANG, SUIVI, URGENT  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
BASE = RACINE / "outputs" / "tenniswebmanager"
sys.path.insert(0, str(BASE / "simulation"))
import coaching_ou_xp  # noqa: E402
import simulation_saison2 as saison2  # noqa: E402

JOUEURS = {"Rami": "Rami", "Ragnheiður": "Ragnheidur"}          # nom dans le jeu -> nom dans la simulation
NOMS = ("Service", "Retour", "Coup droit-revers", "Effet", "Volée", "Déplacement", "Puissance", "Résistance")
# Les tours se suivent sans trou : 32 = 31/12/2026 ; 49 = pré-saison, 50 = semaine 0, 51 = semaine 1 de la saison 2.
LUNDI_31 = dt.date(2026, 12, 28)
FIN_S1, DEBUT_S2 = 48, 51
HEURE_DU_TOUR = 8
MISE_A_JOUR_ENERGIE = 5                                         # +5 en fin de semaine 4, 8, 12… (jamais en S48)
XP_ENTRAINEMENT = 8
SEUIL_MOULINETTE = 200
PLAFOND_AVANT_INTERSAISON = 27      # 30 au plus (règles), moins les 3 points d'intersaison

# Ordre des XP d'entraînement en fin de saison 1 (programme.md) : (compétence, valeur visée)
CIBLES_XP = {"Rami": (("Puissance", 24), ("Résistance", 24), ("Volée", 24), ("Service", 49), ("Retour", 49)),
             "Ragnheiður": (("Effet", 24), ("Volée", 24), ("Retour", 24), ("Puissance", 24), ("Effet", 49))}
# Coaching : (disposition, rang visé). « B » = la moulinette ne touche rien sous 200 points.
CIBLES_COACHING = {"Rami": {"defaut": (("Indoor", 3),), "B": (("Indoor", 6), ("Dernier carré", 10), ("Premiers tours", 10))},
                   "Ragnheiður": {"defaut": (), "B": (("Sang froid", 10), ("Dernier carré", 9), ("Premiers tours", 10))}}
INTERSAISON = {"Rami": {"defaut": "les 3 en Indoor (jusqu'à 8)", "B": "Premiers tours"},
               "Ragnheiður": {"defaut": "les 3 en Dernier carré", "B": "1 en Dernier carré, 2 en Premiers tours"}}
QUESTION = ("Demande à l'administrateur sur Discord : « Moulinette : à partir de quel total s'applique-t-elle ? Un joueur à 195 points "
            "de compétences est-il réduit ? Et l'énergie est-elle gardée à l'intersaison (la page des règles dit les deux) ? »")


# ---------------------------------------------------------------------------
# Tours
# ---------------------------------------------------------------------------
def date_tour(tour: int) -> dt.date:
    """Date du tour : lundi pour les impairs, jeudi pour les pairs."""
    n = tour - 31
    return LUNDI_31 + dt.timedelta(weeks=n // 2, days=3 * (n % 2))


def tour_a_preparer(maintenant) -> int:
    """Premier tour dont l'échéance (8 h, heure de Paris) n'est pas passée."""
    p = plan_commun.local(maintenant)
    tour = 31
    while (date_tour(tour), HEURE_DU_TOUR) <= (p.date(), p.hour):
        tour += 1
    return tour


def nom_tour(tour: int) -> str:
    if tour <= FIN_S1:
        return f"S{tour}"
    return {49: "Pré-saison", 50: "S0"}.get(tour, f"S{tour - DEBUT_S2 + 1}")


def echeance(tour: int) -> str:
    d = date_tour(tour)
    return f"{heure_paris.JOURS[d.weekday()]} {d:%d/%m} {HEURE_DU_TOUR} h"


# ---------------------------------------------------------------------------
# Saison 1 : projection semaine par semaine
# ---------------------------------------------------------------------------
def eroder(v: dict) -> dict:
    return {k: x - int(x // 25) for k, x in v.items()}


def repartir(v: dict, xp: float, cibles) -> tuple:
    """(compétences après l'XP, « Effet 0 → 8 »)."""
    v, avant = dict(v), dict(v)
    for nom, vise in cibles:
        ajout = min(xp, max(0, vise - v[nom]))
        v[nom] += ajout
        xp -= ajout
    for nom in sorted(v, key=v.get):                            # tout est au plafond : la plus basse
        ajout = min(xp, max(0, 49 - v[nom]))
        v[nom] += ajout
        xp -= ajout
    return v, ", ".join(f"{k} {avant[k]:.0f} → {v[k]:.0f}" for k in v if v[k] != avant[k])


def a_coacher(dispositions: dict, cibles):
    if sum(dispositions.values()) >= PLAFOND_AVANT_INTERSAISON:       # au-delà, les 3 points d'intersaison seraient perdus
        return None
    return next((nom for nom, vise in cibles if dispositions.get(nom, 0) < vise), None)


def saison1(nom: str, releve: dict, moulinette, fin: int = FIN_S1, choix: dict = None) -> tuple:
    """(lignes S(n+1) à S48, compétences finales, énergie finale) depuis un relevé.

    Lecture B : d'abord les entraînements qui laissent le total final sous 200, puis le coaching.
    choix = {"31": {nom: disposition}} : coaching fait depuis le relevé, son point est ajouté (à partir du tour 32, il
    remplace l'action prévue ce tour-là)."""
    if moulinette == "B":
        essais = [_derouler(nom, releve, "B", n, fin, choix) for n in range(fin - releve["tour"] + 1)]
        permis = [e for e in essais if sum(e[1].values()) < SEUIL_MOULINETTE]
        return permis[-1] if permis else essais[0]
    return _derouler(nom, releve, "defaut", None, fin, choix)


def _derouler(nom, releve, lecture, entrainements, fin, choix):
    j = releve["joueurs"][nom]
    v = {k: j["competences"][k] + j.get("xp_en_attente", {}).get(k, 0) for k in NOMS}
    dispo, forme, mental, energie = dict(j["dispositions"]), j["forme"], j["mental_max"], j["energie"]
    if releve["tour"] < 31:                                     # tours passés depuis le relevé, actions inconnues : érosion seule
        for _ in range(releve["tour"] + 1, 32):
            v = eroder(v)
    for t, x in (choix or {}).items():
        if releve["tour"] <= int(t) <= max(31, releve["tour"]) and nom in x:    # point pas encore compté dans le relevé
            dispo[x[nom]] = dispo.get(x[nom], 0) + 1
    lignes, faits = [], 0
    for tour in range(max(releve["tour"] + 1, 32), fin + 1):
        force = (choix or {}).get(str(tour), {}).get(nom)          # coaching réellement saisi ce tour
        cible = force or a_coacher(dispo, CIBLES_COACHING[nom][lecture])
        ligne = {"tour": tour, "forme": forme, "mental": mental, "energie": energie, "style": "", "mise": "0", "total": sum(v.values())}
        if tour == 47:
            ligne |= {"type": "repos", "action": "Repos", "detail": "forme et mental au maximum"}
            forme = min(100.0, 103 - j["usure"] / 10)
        elif force or (cible and (entrainements is None or faits >= entrainements)):
            rang = dispo.get(cible, 0)
            dispo[cible] = rang + 1
            ligne |= {"type": "coaching", "action": "Coaching mental", "detail": f"+1 {cible} ({rang} → {rang + 1})"}
        elif entrainements is not None and faits >= entrainements:          # lecture B : plus d'XP sans passer 200
            ligne |= {"type": "repos", "action": "Repos", "detail": "aucun XP : rester sous 200 points"}
            forme = min(100.0, 103 - j["usure"] / 10)
        else:
            v, detail = repartir(v, XP_ENTRAINEMENT, CIBLES_XP[nom])
            faits += 1
            ligne |= {"type": "entrainement", "action": "Entraînement général", "detail": f"{XP_ENTRAINEMENT} XP : {detail}"}
        lignes.append(ligne)
        v = eroder(v)
        if tour % 4 == 0 and tour < FIN_S1:
            energie = min(100, energie + MISE_A_JOUR_ENERGIE)
        if tour == 37:                                          # rabot après l'US Open
            mental = 100 + max(0.0, mental - 100) / 3
    return lignes, v, energie


# ---------------------------------------------------------------------------
# Saison 2 : lignes de la simulation
# ---------------------------------------------------------------------------
def ordre_xp(nom: str, semaine: int) -> str:
    ordre = saison2.ordre_de(JOUEURS[nom], semaine)
    return " → ".join(NOMS[i] for i in ordre[:4])


@functools.lru_cache(maxsize=None)
def _simuler(cle: str, energie: int, essais: int) -> tuple:
    """Graine fixe : mêmes entrées, même résultat (lu seulement), inutile de rejouer la saison."""
    saison2.ENERGIE_DEPART[cle] = energie
    return saison2.simuler(cle, essais=essais)


def lignes_saison2(nom: str, energie: float, essais: int = 1500) -> list:
    cle = JOUEURS[nom]
    bilan, styles = _simuler(cle, int(energie), essais)
    calendrier, lignes = saison2.CALENDRIERS[cle], []
    for s in range(1, 49):
        t = calendrier.get(s)
        if t is None and (s - 1) in calendrier and s <= max(calendrier) and not isinstance(calendrier[s - 1], str):
            lignes.append({**lignes[-1], "tour": s + DEBUT_S2 - 1, "type": "suite", "action": "2e semaine du tournoi",
                           "detail": "si éliminé la 1re semaine : entraînement", "mise": "", "forme": None, "mental": None, "energie": None})
            continue
        e = bilan.get(s)
        ligne = {"tour": s + DEBUT_S2 - 1, "style": "", "mise": ""}
        ligne |= {c: e[c] / e["n"] if e else None for c in ("forme", "mental", "energie")}
        if t is None or t == saison2.ENTRAINEMENT:
            ligne |= {"type": "entrainement", "action": "Entraînement général", "detail": f"8 XP : {ordre_xp(nom, s)}"}
        elif t == saison2.REPOS:
            ligne |= {"type": "repos", "action": "Repos", "detail": "forme et mental au maximum"}
        else:
            debut, fin = (saison2.NOMS[x] for x in styles[s])
            ligne |= {"type": "tournoi", "action": t["nom"] + (" ★" if t["objectif"] else ""), "objectif": t["objectif"],
                      "detail": "objectif" if t["objectif"] else "XP et mental",
                      "style": f"{debut} puis {fin}" if t["objectif"] else fin, "mise": str(t["mise"])}
        lignes.append(ligne)
    return lignes


def inscription(lignes: list, tour: int) -> str:
    """Tournoi dont l'inscription ouvre à ce tour (5 semaines avant)."""
    return next((x["action"].replace(" ★", "") for x in lignes if x["tour"] == tour + 5 and x["type"] == "tournoi"
                 and "si qualifié" not in x["action"]), "")


# ---------------------------------------------------------------------------
# Que faire et fiche
# ---------------------------------------------------------------------------
def programme(etat: dict) -> dict:
    """{joueur: toutes les lignes, de la prochaine semaine connue à la S48 de la saison 2}."""
    releve, sortie = etat["releves"][-1], {}
    for nom in JOUEURS:
        s1, _, energie = saison1(nom, releve, etat.get("moulinette"), choix=etat.get("choix"))
        s2 = lignes_saison2(nom, energie)
        lecture = "B" if etat.get("moulinette") == "B" else "defaut"
        entre = [{"tour": 49, "type": "intersaison", "action": "Répartir les points de la moulinette", "detail": ordre_xp(nom, 1)},
                 {"tour": 50, "type": "intersaison", "action": "3 points de disposition", "detail": INTERSAISON[nom][lecture]}]
        lignes = s1 + [{"style": "", "mise": "", "forme": None, "mental": None, "energie": None, **x} for x in entre] + s2
        for x in lignes:
            x["inscription"] = inscription(s2, x["tour"])
        sortie[nom] = lignes
    return sortie


def releve_perime(etat: dict, tour: int) -> bool:
    """Le dernier relevé doit dater du tour en cours (celui qui précède le tour à préparer)."""
    return etat["releves"][-1]["tour"] < tour - 1


def exports(etat: dict, tour: int) -> list:
    if not releve_perime(etat, tour):
        return []
    r = etat["releves"][-1]
    return [(SUIVI, "Export", "Exporte la page joueur de Rami et celle de Ragnheiður, puis joins le CSV ici : "
             f"facultatif, pour vérifier forme, énergie et compétences, dernier état connu du {dt.date.fromisoformat(r['date']):%d/%m} ; "
             "rien à exporter pour les tournois ni le calendrier")]


def alertes(etat: dict, ligne: dict, nom: str) -> list:
    j, res = etat["releves"][-1]["joueurs"][nom], []
    if j["forme"] < 70 and not ligne.get("objectif") and ligne["type"] != "repos":
        res.append((URGENT, "Entraînement", f"{nom} : forme {j['forme']:.0f}, sous 70 : repos à la place de « {ligne['action']} »"))
    return res


def construire(etat: dict, maintenant, fait: str = "") -> dict:
    tour = tour_a_preparer(maintenant)
    plan = programme(etat)
    lignes = exports(etat, tour)
    if etat.get("moulinette") is None and tour <= FIN_S1 and not plan_commun.fait_pour(fait, ("moulinette", "administrateur", "admin")):
        lignes.append((URGENT, "Question", QUESTION))
    du_tour = {nom: next((x for x in p if x["tour"] == tour), None) for nom, p in plan.items()}
    for nom, point in etat.get("choix", {}).get(str(tour - 1), {}).items():     # coaching du tour en cours : point à placer
        pose = nom in etat.get("poses", {}).get(str(tour - 1), ())
        if not pose and not plan_commun.fait_pour(fait, (nom,)):
            releve = etat["releves"][-1]
            rang = releve["joueurs"][nom]["dispositions"].get(point, 0)
            valeur = f" ({rang} → {rang + 1})" if releve["tour"] == tour - 1 else ""
            lignes.append((URGENT, "Entraînement", f"{nom} : place le point de coaching sur {point}{valeur}, avant {echeance(tour)}"))
    for nom, x in du_tour.items():
        if x is None:
            continue
        urgentes = alertes(etat, x, nom)
        lignes += urgentes
        if not urgentes and not plan_commun.fait_pour(fait, (nom,)):
            texte = f"{nom} : {x['action']}, {x['detail']}"
            if x["style"]:
                texte += f" ; style {x['style']}, mise {x['mise']}"
            lignes.append((URGENT, "Tactique" if x["type"] == "tournoi" else "Entraînement", f"{texte}, avant {echeance(tour)}"))
        if x["inscription"]:
            lignes.append((IMPORTANT, "Tactique", f"{nom} : inscris à {x['inscription']} (dans 5 semaines)"))
    lignes.sort(key=lambda x: RANG[x[0]])
    notes = ["Un tournoi déjà inscrit passe avant la ligne du jour."]
    if tour < FIN_S1:
        notes.append("Aucune énergie misée d'ici la fin de la saison 1.")
    if releve_perime(etat, tour):
        notes.append("Forme, énergie et compétences sont calculées depuis un vieil état : à corriger avec ton export.")
    return {"lignes": lignes, "notes": notes, "fiche": fiche(etat, plan, tour, maintenant), "tour": tour, "programme": plan,
            "demain": [(f"avant {echeance(t)}", " ; ".join(f"{nom} : {x['action']}, {x['detail']}" for nom, p in plan.items()
                                                          for x in p if x["tour"] == t)) for t in (tour + 1, tour + 2)]}


def nombre(v) -> str:
    return "" if v is None else f"{v:.0f}"


def tableau(lignes: list, tour: int) -> list:
    res = ["| Sem. | Date | Action | XP ou disposition | Style | Mise | Forme | Mental max | Énergie | S'inscrire à |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for x in lignes:
        r = " 🔁" if x["tour"] == tour else ""                  # rouge : à saisir avant la prochaine échéance
        action = x["action"] if x["type"] in ("entrainement", "suite") else f"**{x['action']}**"
        res.append(f"| {nom_tour(x['tour'])}{r} | {date_tour(x['tour']):%d/%m} | {action}{r} | {x['detail']}{r} | {x['style']} | {x['mise']} | "
                   f"{nombre(x['forme'])} | {nombre(x['mental'])} | {nombre(x['energie'])} | {x['inscription']} |")
    return res


def suivi(etat: dict) -> list:
    """Prévu (depuis le relevé précédent) contre réel, au dernier relevé."""
    res = ["## Le point : prévu contre réel", "", "| Joueur | Relevé | Forme | Mental max | Énergie | Total des compétences |", "|---|---|---|---|---|---|"]
    r = etat["releves"][-1]
    avant = etat["releves"][-2] if len(etat["releves"]) > 1 else None
    for nom in JOUEURS:
        j = r["joueurs"][nom]
        prevu = None
        if avant and r["tour"] <= FIN_S1:
            prevu = next((x for x in saison1(nom, avant, etat.get("moulinette"))[0] if x["tour"] == r["tour"]), None)
        p = lambda c: f" (prévu {prevu[c]:.0f})" if prevu else ""  # noqa: E731
        res.append(f"| {nom} | {dt.date.fromisoformat(r['date']):%d/%m} | {j['forme']:.0f}{p('forme')} | {j['mental_max']:.0f}{p('mental')} | "
                   f"{j['energie']:.0f}{p('energie')} | {sum(j['competences'].values()):.0f}{p('total')} |")
    return res


def pourquoi_pas_de_coaching() -> list:
    """La question de l'utilisateur (29/12), chiffrée pour les deux lectures de la moulinette."""
    res = ["## Ragnheiður : coaching mental ou entraînement ?", "",
           "Chance de titre à Roland-Garros / Wimbledon selon le nombre de coachings de S32 à S46, le reste en entraînement "
           "(adversaires supposés : compare les colonnes). 8 coachings mènent à 30 points de disposition, le maximum.", "",
           "| Si la moulinette… | Classement | 0 coaching | 4 | 6 | 7 | 8 |", "|---|---|---|---|---|---|---|"]
    for lecture, sens in (("A", "s'applique à tout le monde"), ("B", "ne touche rien sous 200 points")):
        for tete, rang in ((True, "tête de série"), (False, "pas tête de série")):
            r = coaching_ou_xp.comparer(lecture, tete)
            res.append(f"| {sens} | {rang} | " + " | ".join(f"{r[n][2]:.0%} / {r[n][3]:.0%}" for n in (0, 4, 6, 7, 8)) + " |")
    return res + ["", "La suite se décide avant S40 (28/01), avec la réponse de l'administrateur et son classement."]


def fiche(etat: dict, plan: dict, tour: int, maintenant) -> str:
    p = plan_commun.local(maintenant)
    res = [f"# Tennis Web Manager — programme du {p:%d/%m %H:%M}", "",
           f"En rouge : à saisir avant {echeance(tour)}. ★ = objectif. Forme, mental et énergie : valeurs prévues au départ de la semaine.", ""]
    res += suivi(etat)
    for nom, lignes in plan.items():
        s1 = [x for x in lignes if tour <= x["tour"] <= FIN_S1]
        if s1:
            res += ["", f"## {nom} : fin de la saison 1", "", *tableau(s1, tour)]
    if etat.get("moulinette") is None and tour <= FIN_S1:
        res += ["", *pourquoi_pas_de_coaching()]
    if tour < DEBUT_S2:
        res += ["", "## Intersaison", "", "| Joueur | Date | Action | Où |", "|---|---|---|---|"]
        res += [f"| {nom} | {date_tour(x['tour']):%d/%m} | {x['action']} | {x['detail']} |"
                for nom, lignes in plan.items() for x in lignes if x["type"] == "intersaison"]
    for nom, lignes in plan.items():
        res += ["", f"## {nom} : saison 2", "", *tableau([x for x in lignes if x["tour"] >= max(tour, DEBUT_S2)], tour)]
    res += ["", "## À savoir", "",
            "Saison 2 : dates approximatives, adversaires supposés ; les XP montent chaque compétence nommée à 24 d'abord, puis à 49.", "",
            "Style « A puis B » : A aux premiers tours, B aux tours difficiles. Un style joué à un tournoi est interdit au suivant.", "",
            "Forme sous 70 : repos à la place d'un tournoi sans ★. L'énergie ne dépasse pas 100 : au-dessus de 95, mise avant la semaine 4, 8, 12…", "",
            "Le coaching mental donne des points de disposition ; il ne monte pas le mental, qui monte en jouant et revient à 100 à l'intersaison."]
    calendrier = calendrier_exports.de("tenniswebmanager", etat, maintenant)  # 30/12 : « j'aime beaucoup le petit calendrier, il me le faut pour tous »
    return "\n".join(res + (["", calendrier] if calendrier else [])) + "\n"


def lire_etat(base=BASE) -> dict:
    return json.loads((Path(base) / "etat.json").read_text(encoding="utf-8"))


def main(argv=None, base=BASE) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--exports", action="store_true", help="la liste des exports seule")
    p.add_argument("--jour", help="AAAA-MM-JJ, heure de Paris (tests)")
    p.add_argument("--heure", help="HH:MM, heure de Paris (tests)")
    a = p.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    maintenant = heure_paris.paris()
    if a.jour or a.heure:
        from zoneinfo import ZoneInfo
        maintenant = dt.datetime.combine(dt.date.fromisoformat(a.jour) if a.jour else maintenant.date(),
                                         dt.time.fromisoformat(a.heure) if a.heure else maintenant.time(), ZoneInfo("Europe/Paris"))
    base, etat = Path(base), lire_etat(base)
    rendre = lambda plan, **k: plan_commun.rendre(plan, maintenant, "Tennis Web Manager", "(Rami et Ragnheiður)", **k)  # noqa: E731
    if a.exports:
        texte = rendre({"lignes": exports(etat, tour_a_preparer(maintenant)), "notes": []}, exports_seuls=True)
        (base / f"exports-{maintenant.date().isoformat()}.md").write_text(texte, encoding="utf-8")
        print(texte, end="")
        return 0
    jour = plan_commun.local(maintenant).date()
    plan = construire(etat, maintenant, auj.lire_fait(jour, base))
    releve_page, message = veille.verifier(base)          # 31/12 : la page donnée par l'utilisateur entre dans la veille
    if message:
        plan["lignes"].append((IMPORTANT, "Analyse", message))
    if releve_page:
        plan["fiche"] += "\n" + veille.section(releve_page)
    (base / f"fiche-{jour.isoformat()}.md").write_text(plan["fiche"], encoding="utf-8")
    lien, consigne = fiche_html_tenniswebmanager.ecrire(plan["fiche"], base)
    if consigne:
        print(consigne, file=sys.stderr)
    texte = rendre(plan, lien_fiche=lien or f"{plan_commun.DEPOT}outputs/tenniswebmanager/fiche-{jour.isoformat()}.md")
    texte = texte.replace("Fiche à recopier, cases à changer en rouge :", "Programme de chaque semaine :")
    (base / f"que-faire-{jour.isoformat()}.md").write_text(texte, encoding="utf-8")
    print(texte, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())

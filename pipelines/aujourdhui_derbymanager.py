"""Que faire Derby Manager, sans modèle ni agent (31/12 : « créer comme pour Team Soccer »). Un seul club : Queen of the South (547).

Même socle que les autres jeux (plan_commun : lecture, heure de Paris, registre « fait », forme commune, page à cases rouges).

Usage :
  python -I pipelines/aujourdhui_derbymanager.py            le que-faire + la fiche (composition, coups de pied, réglages, entraînement)
  python -I pipelines/aujourdhui_derbymanager.py --exports  la liste des exports seule
  --jour AAAA-MM-JJ --heure HH:MM                           heure de Paris imposée (tests)
Écrit outputs/derbymanager/que-faire-AAAA-MM-JJ.md et fiche-AAAA-MM-JJ.md.

Les valeurs marquées « choisi » ne viennent ni du jeu ni de l'utilisateur.
"""
import datetime as dt
import itertools
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I n'ajoute pas le dossier du script
import calendrier_exports  # noqa: E402
import fiche_html_derbymanager  # noqa: E402
import heure_paris  # noqa: E402
import plan_commun  # noqa: E402
from plan_commun import IMPORTANT, RANG, SUIVI, URGENT, age_h, instant, lignes_exports, local  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
BASE = RACINE / "outputs/derbymanager"
PARIS = ZoneInfo("Europe/Paris")

CLUB_ID, CLUB = 547, "Queen of the South"
CONDITION_REPOS = 80        # statut CON : remplacé sous 80 % de condition [skill derbymanager-tactique, remplacements]
EXPORT_JOUR_H = 20          # gold.dm_exports_etat : « chaque jour » = 20 h
EXPORT_SEMAINE_H = 24 * 7
PROLONGER_URGENT_J = 7      # gold.dm_contrats
PROLONGER_J = 14            # choisi : rappelé dans le plan deux semaines avant
NOYAU = {1: 2, 2: 7, 3: 6, 4: 2}   # choisi : par ligne, ceux qu'on garde (titulaires 5-4-1 et banc) ; au-delà, contrat non prolongé
VENTES_EFFECTIF_MIN = 19    # refus du jeu constaté le 02/11 : jamais sous 19 joueurs non listés
FRAIS_ACHAT = 1.10          # prix + 5 % + 5 % [U:2026-11-02]
ORDRE_POSTES = ("GK", "DL", "DLC", "DC", "DRC", "DR", "DML", "DMLC", "DMC", "DMRC", "DMR", "ML", "MLC", "MC", "MRC", "MR",
                "FL", "FLC", "FC", "FRC", "FR")
DEPART = (("GK", "GK"), ("DL", "FB"), ("DLC", "CD"), ("DC", "CD"), ("DRC", "CD"), ("DR", "FB"), ("ML", "WM"), ("MLC", "BTB"),
          ("MRC", "BTB"), ("MR", "WM"), ("FC", "CF"))  # 5-4-1 [skill tactique, conseils du développeur] : seulement sans compo enregistrée
# curseurs 0-1-2 et options : réglage des conseils C-001 (541 défensif contre plus fort, développeur) et C-010 (têtes)
CURSEURS = (("defensive_line", "Defensive line", 0, ("Low", "Médian", "High")), ("pass_type", "Pass preference", 2, ("Short", "Médian", "Direct")),
            ("pass_focus", "Pass focus", 2, ("Narrow", "Médian", "Wide")), ("shot_focus", "Shooting", 2, ("On sight", "Médian", "From box")),
            ("headers", "Headers", 2, ("Avoid", "Médian", "Prioritise")))
OPTIONS = (("pressing", "Pressing", False), ("counters", "Counters", True), ("through_balls", "Through balls", False),
           ("run_with_ball", "Run with ball", False))
RAPPORT_MATCHS = "Rapport des matchs (page Matches du club)"

_sql = plan_commun.sql_json
REQUETES = {
    "exports": _sql("select team_id, page, derniere from gold.dm_exports_etat"),
    "joueurs": _sql("select v.*, s.slot, s.sub_policy, s.pos as poste_jeu, s.captured_at from gold.dm_verdict_joueurs v "
                    f"join silver.dm_squad s on s.team_id = v.team_id and s.name = v.name where v.team_id = {CLUB_ID}"),
    "matchs": _sql("select coup_envoi, competition, is_home, opponent, opp_rank, gf_home_side as pour, ga_away_side as contre, my_result "
                   f"from silver.dm_fixtures where team_id = {CLUB_ID} and coup_envoi is not null"),
    "rapports": _sql(f"select max(played_at) as dernier from silver.dm_matches where team_id = {CLUB_ID}"),
    "reglages": _sql("select f->>'name' as nom, f->>'value' as valeur from silver.dm_team_src s, jsonb_array_elements(s.fields) f "
                     f"where s.team_id = {CLUB_ID}"),
    "coups": _sql("select name, finition, precision, passe, xp, pen_regle, fk_regle, cor_regle, cap_regle from gold.dm_setpieces "
                  f"where team_id = {CLUB_ID}"),
    "entrainement": _sql(f"select name, grp_name, group_training, intensity from silver.dm_training where team_id = {CLUB_ID}"),
    "plan_entrainement": _sql(f"select groupe, competence, moyenne from gold.dm_entrainement_plan where team_id = {CLUB_ID} and conseille"),
    "finances": _sql("select money, flux_jour_estime, marge_salaire_jour, capacite_invest, facilities_level, upgrade_at, captured_at "
                     f"from gold.dm_finances_bilan where team_id = {CLUB_ID}"),
    "marche": _sql("select name, pos, age, tier, price, salary, decision, gain_sur, gain_milieu from gold.dm_marche_notes "
                   f"where team_id = {CLUB_ID} and gain_sur > 0 order by gain_sur desc limit 5"),
    "ecole": _sql("select distinct on (name) name, pos, age, days_left, potential_level, potential_target from silver.dm_school "
                  f"where team_id = {CLUB_ID} order by name, captured_at desc"),
}


def lire(executer):
    return plan_commun.lire(executer, REQUETES, 3)


# ---------------------------------------------------------------------------
# Matchs et registre
# ---------------------------------------------------------------------------
def coup(m) -> dt.datetime:
    """Heure du match telle que le jeu l'affiche, lue comme heure de Paris."""
    return dt.datetime.fromisoformat(str(m["coup_envoi"])[:19]).replace(tzinfo=PARIS)


def joues(d, maintenant) -> list:
    return sorted((m for m in d["matchs"] if m["my_result"] and coup(m) <= instant(maintenant)), key=coup)


def a_venir(d, maintenant) -> list:
    return sorted((m for m in d["matchs"] if not m["my_result"] and coup(m) > instant(maintenant)), key=coup)


def passes(d, maintenant) -> list:
    """Matchs dont l'heure est passée de 2 h, avec ou sans résultat lu."""
    return sorted((m for m in d["matchs"] if coup(m) + dt.timedelta(hours=2) <= instant(maintenant)), key=coup)


def genre(m) -> str:
    c = str(m["competition"]).lower()
    return "amical" if "friendl" in c else "coupe" if "cup" in c else "ligue"


def lieu(m) -> str:
    return "domicile" if m["is_home"] else "extérieur"


def declare(fait: str, mots: tuple, maintenant, depuis=None) -> bool:
    """Le registre du jour dit la chose faite ; `depuis` : une ligne écrite avant ce coup d'envoi ne compte plus."""
    for ligne in fait.lower().splitlines():
        if not plan_commun.fait_pour(ligne, mots, ("enregistr", "saisi", "fait", "réglé", "mis")):
            continue
        h = re.search(r"\[[^\]]*?(\d{1,2}):(\d\d)( ?utc)?\]", ligne)
        if depuis and depuis.date() == local(maintenant).date():
            ecrite = h and dt.datetime.combine(depuis.date(), dt.time(int(h[1]), int(h[2])), dt.timezone.utc if h[3] else PARIS)
            if not ecrite or ecrite <= depuis.replace(tzinfo=depuis.tzinfo or PARIS):
                continue
        return True
    return False


# ---------------------------------------------------------------------------
# Exports
# ---------------------------------------------------------------------------
def capture(d, page):
    x = next((e for e in d["exports"] if e["page"].startswith(page) and e["team_id"] in (CLUB_ID, None)), None)
    return instant(x["derniere"]) if x and x.get("derniere") else None


def exports(d, maintenant, fait=""):
    """[(priorité, None, page, pourquoi, bloquant)] : seulement ce qui sert au plan."""
    res = []
    joue = passes(d, maintenant)
    dernier_match = joue[-1] if joue else None
    fin_dernier = coup(dernier_match) + dt.timedelta(hours=2) if dernier_match else None

    def ajoute(prio, page, pourquoi, bloquant=False):
        if not plan_commun.fait_pour(fait, (page.split(" (")[0],), ("export",)):
            res.append((prio, None, page, pourquoi, bloquant))

    equipe = capture(d, "Équipe")
    if equipe is None or age_h(equipe, maintenant) > EXPORT_JOUR_H:
        ajoute(URGENT, "Équipe", "condition, contrats et calendrier du jour", True)
    elif fin_dernier and equipe < fin_dernier:
        ajoute(URGENT, "Équipe", f"{dernier_match['opponent']} joué depuis : condition et blessés", True)
    rapport = next((r["dernier"] for r in d["rapports"] if r.get("dernier")), None)
    if dernier_match and (rapport is None or instant(rapport) < coup(dernier_match)):
        ajoute(IMPORTANT, RAPPORT_MATCHS, "tirs, xG et formations : analyse des matchs")
    for page, ecran, prio, limite, pourquoi in (
            ("Finances", "Finances", IMPORTANT, EXPORT_JOUR_H, "marge salariale : prolongations et achats"),
            ("School", "School", IMPORTANT, EXPORT_JOUR_H, "jeunes à promouvoir"),
            ("Installations", "Installations", SUIVI, EXPORT_SEMAINE_H, "niveau et coût de la montée"),
            ("Graduates", "Graduates", SUIVI, EXPORT_SEMAINE_H, "jeunes sortis de l'école")):
        vu = capture(d, page)
        if vu is None or age_h(vu, maintenant) > limite:
            ajoute(prio, ecran, pourquoi)
    for page, ecran, pourquoi in (("Marché", "Marché", "le marché se regarde chaque jour"),
                                  ("Transferts", "Transferts", "prix des joueurs vendus")):
        vu = capture(d, page)
        if vu is None or local(vu).date() < local(maintenant).date():
            ajoute(IMPORTANT, ecran, pourquoi)
    classement = capture(d, "Classement")
    if classement is None or (fin_dernier and classement < fin_dernier):
        ajoute(SUIVI, "Classement de la ligue", "rang avant le prochain match")
    return res


# ---------------------------------------------------------------------------
# Composition
# ---------------------------------------------------------------------------
def ligne_du_poste(poste: str) -> int:
    if poste == "GK":
        return 1
    if poste.startswith(("DM", "M", "AM")):
        return 3
    return 2 if poste.startswith("D") else 4


NUMERO = {"GK": 1, "D": 2, "M": 3, "F": 4}


def emplacements(joueurs) -> tuple:
    """([(poste, rôle)] de la compo enregistrée ou du 5-4-1 de départ, {poste: nom}, [nom ou None pour S1-S5])."""
    cases, titulaires, banc = [], {}, [None] * 5
    for j in joueurs:
        slot = j.get("slot") or ""
        m = re.fullmatch(r"([A-Z]+) \(([A-Z]+)\)", slot)
        if m:
            cases.append((m[1], m[2]))
            titulaires[m[1]] = j["name"]
        elif re.fullmatch(r"S[1-5]", slot):
            banc[int(slot[1]) - 1] = j["name"]
    if len(cases) != 11:
        return list(DEPART), titulaires, banc
    cases.sort(key=lambda c: ORDRE_POSTES.index(c[0]) if c[0] in ORDRE_POSTES else len(ORDRE_POSTES))
    return cases, titulaires, banc


def rang(j):
    """Au repos sous 80 % de condition, sinon la meilleure note au poste."""
    return (float(j.get("condition") or 0) < CONDITION_REPOS, -float(j.get("note_poste") or 0), j["name"])


def mauvais_cote(poste: str, j) -> int:
    """0 si le joueur couvre le côté de la case : DL et ML demandent un « L », DR un « R », les cases centrales un « C »."""
    cotes = {c for c in re.sub(r"DM|AM", "", str(j.get("poste_jeu") or "")) if c in "LRC"}
    voulu = poste[-1] if poste in ("DL", "DR", "DML", "DMR", "ML", "MR", "FL", "FR") else "C"
    return 0 if not cotes or voulu in cotes else 1


def composition(joueurs):
    """{'cases': [(poste, rôle, joueur)], 'banc': [(joueur, statut)], 'avant', 'banc_avant', 'absents'} ou None sous 11 joueurs."""
    cases, avant, banc_avant = emplacements(joueurs)
    libres = [j for j in joueurs if not j.get("blessure")]
    absents = [j for j in joueurs if j.get("blessure")]
    if len(libres) < 11:
        return None
    par_ligne, pris = {}, set()
    for n in (1, 2, 3, 4):
        besoin = sum(ligne_du_poste(p) == n for p, _ in cases)
        par_ligne[n] = sorted((j for j in libres if NUMERO[j["ligne"]] == n), key=rang)[:besoin]
        pris.update(j["name"] for j in par_ligne[n])
    for n, choisis in par_ligne.items():   # une ligne trop courte : le meilleur restant, hors poste
        besoin = sum(ligne_du_poste(p) == n for p, _ in cases)
        for j in sorted((j for j in libres if j["name"] not in pris and j["ligne"] != "GK"), key=rang)[:besoin - len(choisis)]:
            choisis.append(j)
            pris.add(j["name"])
    places = {}
    for n, choisis in par_ligne.items():    # dans la ligne : le moins de joueurs du mauvais côté, puis le moins de cases à changer
        postes = [p for p, _ in cases if ligne_du_poste(p) == n]
        mieux = min(itertools.permutations(choisis, len(postes)), default=(), key=lambda ordre: (
            sum(mauvais_cote(p, j) for p, j in zip(postes, ordre)), sum(avant.get(p) != j["name"] for p, j in zip(postes, ordre))))
        places.update(zip(postes, mieux))
    reste = sorted((j for j in libres if j["name"] not in pris), key=rang)
    banc = []
    for ligne in ("GK", "D", "M", "F", None):
        j = next((j for j in reste if (ligne is None or j["ligne"] == ligne) and j not in [b for b, _ in banc]
                  and (ligne is not None or j["ligne"] != "GK")), None)
        if j:
            # un gardien remplaçant : « blessure seulement » [skill tactique] ; 21 ans et moins : temps de jeu (choisi)
            banc.append((j, "EMR" if j["ligne"] == "GK" else "DEV" if (j.get("age") or 99) <= 21 else "AUTO"))
    return {"cases": [(p, r, places[p]) for p, r in cases], "banc": banc, "avant": avant, "banc_avant": banc_avant, "absents": absents,
            "statuts_avant": {j["name"]: statut_lu(j) for j in joueurs}}


def statut_lu(j) -> str:
    m = re.match(r"(RAT|CON|AUTO|DEV|IMP|EMR)", str(j.get("sub_policy") or ""))  # « AUTOA » : le libellé suit, collé
    return m[1] if m else ""


def marque(valeur, change: bool) -> str:
    """🔁 = case à changer (en rouge sur la page publiée)."""
    return f"{valeur} 🔁" if change else str(valeur)


def milliers(v) -> str:
    return f"{round(float(v or 0)):,}".replace(",", " ")


def forme_de(cases) -> str:
    n = [sum(ligne_du_poste(p) == i for p, *_ in cases) for i in (2, 3, 4)]
    return "-".join(map(str, n))


def nb(valeur) -> str:
    return f"{float(valeur):.1f}".replace(".", ",")


def tableau_compo(c) -> tuple:
    """(lignes Markdown, nombre de titulaires à changer, places du banc à changer)."""
    res = ["| Poste | Rôle | Joueur | Note au poste | Condition |", "|---|---|---|---|---|"]
    n_xi = n_banc = 0
    for poste, role, j in c["cases"]:
        change = c["avant"].get(poste) != j["name"]
        n_xi += change
        res.append(f"| {poste} | {role} | {marque(j['name'], change)} | {nb(j['note_poste'])} | {int(j['condition'] or 0)} % |")
    res += ["", "**Remplaçants**", "", "| Banc | Joueur | Statut d'entrée | Condition |", "|---|---|---|---|"]
    for n, (j, statut) in enumerate(c["banc"], 1):
        change = c["banc_avant"][n - 1] != j["name"]
        change_statut = change or c["statuts_avant"].get(j["name"]) != statut
        n_banc += change
        res.append(f"| S{n} | {marque(j['name'], change)} | {marque(statut, change_statut)} | {int(j['condition'] or 0)} % |")
    if c["absents"]:
        res += ["", "Absents : " + " ; ".join(f"{j['name']} ({str(j['blessure']).strip()})" for j in c["absents"]) + "."]
    return res, n_xi, n_banc


def coups_de_pied(d, c) -> tuple:
    """(lignes Markdown, nombre à changer). Preneurs parmi les onze : penalty = finition, coup franc = précision, corner = passe + précision."""
    titulaires = {j["name"] for *_, j in c["cases"]}
    xi = [x for x in d["coups"] if x["name"] in titulaires]
    if not xi:
        return [], 0
    meilleur = lambda cle: max(xi, key=lambda x: (cle(x), x["name"]))["name"]  # noqa: E731
    v = lambda x, k: float(x.get(k) or 0)  # noqa: E731
    roles = (("PEN (penalty)", "pen_regle", meilleur(lambda x: v(x, "finition"))),
             ("FK (coup franc)", "fk_regle", meilleur(lambda x: v(x, "precision"))),
             ("COR (corner)", "cor_regle", meilleur(lambda x: v(x, "passe") + v(x, "precision"))),
             ("CAP (capitaine)", "cap_regle", meilleur(lambda x: (v(x, "xp"), v(x, "passe")))))
    res = ["## Set pieces (coups de pied arrêtés)", "", "| Rôle | Réglé aujourd'hui | À mettre en Priority |", "|---|---|---|"]
    n = 0
    for nom, champ, choisi in roles:
        actuel = next((x["name"] for x in d["coups"] if str(x.get(champ) or "").startswith("PRI")), None)
        n += actuel != choisi
        res.append(f"| {nom} | {actuel or '—'} | {marque(choisi, actuel != choisi)} |")
    res += ["", "DEF et ATT : automatiques (les 6 meilleurs de la tête montent seuls)."]
    return res, n


def reglages(d) -> tuple:
    """(lignes Markdown, réglages à changer)."""
    lus = {r["nom"]: r["valeur"] for r in d["reglages"]}
    res = ["## Réglages (onglet Squad)", "", "| Réglage | Aujourd'hui | À mettre |", "|---|---|---|"]
    change = []
    for champ, nom, cible, crans in CURSEURS:
        actuel = crans[int(lus[champ])] if str(lus.get(champ, "")).isdigit() else "?"
        if actuel != crans[cible]:
            change.append(nom)
        res.append(f"| {nom} | {actuel} | {marque(crans[cible], actuel != crans[cible])} |")
    for champ, nom, cible in OPTIONS:
        actuel, voulu = ("cochée" if lus.get(champ) else "décochée"), ("cochée" if cible else "décochée")
        if actuel != voulu:
            change.append(nom)
        res.append(f"| {nom} | {actuel} | {marque(voulu, actuel != voulu)} |")
    return res, change


def entrainement(d, joueurs) -> tuple:
    """(lignes Markdown, groupes à changer [(groupe, compétence)], intensités à changer [(nom, cible)])."""
    cle = lambda t: re.sub(r"[^a-z]", "", str(t or "").lower())  # noqa: E731
    actuels = {}
    for e in d["entrainement"]:
        actuels.setdefault(e["grp_name"], e["group_training"])
    res = ["## Entraînement – groupes", "", "| Groupe | Aujourd'hui | À mettre | Moyenne du groupe |", "|---|---|---|---|"]
    groupes = []
    for g in ("Goalkeepers", "Defenders", "Midfielders", "Forwards"):
        bas = sorted((p for p in d["plan_entrainement"] if p["groupe"] == g and p["moyenne"] is not None), key=lambda p: p["competence"])
        if not bas or g not in actuels:
            continue
        cible = next((p for p in bas if cle(p["competence"]) == cle(actuels[g])), bas[0])   # égalité : on garde
        change = cle(cible["competence"]) != cle(actuels[g])
        if change:
            groupes.append((g, cible["competence"]))
        res.append(f"| {g} | {actuels[g]} | {marque(cible['competence'], change)} | {nb(cible['moyenne'])} |")
    par_nom = {j["name"]: j for j in joueurs}
    intensites = []
    res += ["", "## Entraînement – intensité", "", "| Joueur | Aujourd'hui | À mettre |", "|---|---|---|"]
    for e in d["entrainement"]:   # ordre de l'écran
        j = par_nom.get(e["name"])
        if not j:
            continue
        cible, actuel = j["intensite_conseillee"], e.get("intensity") or "—"
        if cible != actuel:
            intensites.append((e["name"], cible))
        res.append(f"| {e['name']} | {actuel} | {marque(cible, cible != actuel)} |")
    res += ["", "Intensité (choisi) : LOW si blessé, condition sous 80 %, 30 ans et plus ; HIGH à 23 ans et moins avec potentiel ; sinon MED."]
    return res, groupes, intensites


# ---------------------------------------------------------------------------
# Contrats, marché, école
# ---------------------------------------------------------------------------
def jours_restants(j, maintenant) -> int | None:
    if j.get("contract_days") is None:
        return None
    return int(j["contract_days"]) - (local(maintenant).date() - local(j["captured_at"]).date()).days


def contrats(joueurs, maintenant, fait="") -> tuple:
    """(lignes de plan, section de fiche). Prolonger le noyau, laisser finir les autres tant que l'effectif reste à 19."""
    lus = sorted(((jours_restants(j, maintenant), j) for j in joueurs if j.get("contract_days") is not None), key=lambda x: (x[0], x[1]["name"]))
    lignes, table, partants = [], [], 0
    urgents, bientot, a_laisser = [], [], []
    for jours, j in lus:
        if jours > PROLONGER_J * 2:
            continue
        if plan_commun.fait_pour(fait, (j["name"],), ("prolongé",)):   # dit fait : jamais redemandé
            table.append(f"| {j['name']} | {jours} j | {j['statut_contrat']} | {nb(j['note_poste'])} | prolongé (déclaré) | — |")
            continue
        garder = j["rang_ligne"] <= NOYAU[NUMERO[j["ligne"]]] and not j.get("veut_retraite")
        if not garder and len(joueurs) - partants <= VENTES_EFFECTIF_MIN:
            garder = True
        partants += not garder
        frais = milliers(float(j["price"] or 0) * 0.05)
        table.append(f"| {j['name']} | {jours} j | {j['statut_contrat']} | {nb(j['note_poste'])} | "
                     f"{'prolonger' if garder else 'laisser finir'} | {frais if garder else '—'} |")
        if not garder:
            if jours <= PROLONGER_J:
                a_laisser.append(f"{j['name']} ({jours} j, note {nb(j['note_poste'])}, {milliers(j['salary'])} par jour)")
        elif jours <= PROLONGER_URGENT_J:
            urgents.append(f"{j['name']} ({jours} j)")
        elif jours <= PROLONGER_J:
            bientot.append(f"{j['name']} ({jours} j)")
    if urgents:
        lignes.append((URGENT, "Transferts", f"{CLUB} : prolonge {', '.join(urgents)} — ouvre la page contrat et exporte-la avec Finances, "
                                             "je te donne le salaire à proposer"))
    if bientot:
        lignes.append((IMPORTANT, "Transferts", f"{CLUB} : à prolonger aussi : {', '.join(bientot)} — même export, joueur par joueur"))
    if a_laisser:
        lignes.append((IMPORTANT, "Transferts", f"{CLUB} : je propose de laisser finir {' ; '.join(a_laisser)} — garder ou non"))
    section = ["## Contrats", "", "| Joueur | Reste | Statut | Note | Proposition | Frais (5 % du prix) |", "|---|---|---|---|---|---|", *table]
    return lignes, section if table else []


def marche(d, maintenant) -> tuple:
    """(lignes de plan, section de fiche). Jamais d'achat sans finances lues ni sans accord écrit."""
    cibles = d["marche"]
    f = d["finances"][0] if d["finances"] else None
    table = [f"| {x['name']} | {x['pos']} | {x['age']} | {x['tier']} | {milliers(x['price'])} | {milliers(x['salary'])} | +{nb(x['gain_sur'])} |"
             for x in cibles]
    section = ["## Recrutement (marché)", "", "| Joueur | Poste | Âge | Niveau | Prix | Salaire actuel / jour | Gain garanti sur la note |",
               "|---|---|---|---|---|---|---|", *table] if table else []
    if not cibles:
        return [(SUIVI, "Transferts", f"{CLUB} : rien à acheter — aucun joueur du marché exporté n'est sûrement meilleur qu'un titulaire")], section
    if not f or f.get("marge_salaire_jour") is None:
        return [(SUIVI, "Transferts", f"{CLUB} : rien à acheter tant que Finances n'est pas exporté — {len(cibles)} cibles dans la fiche")], section
    payables = [x for x in cibles if float(x["price"] or 0) * FRAIS_ACHAT <= float(f["capacite_invest"] or 0)
                and float(x["salary"] or 0) <= float(f["marge_salaire_jour"])]
    if not payables:
        return [(SUIVI, "Transferts", f"{CLUB} : rien à acheter — aucune cible n'entre dans la caisse et la marge salariale")], section
    x = payables[0]
    total = milliers(float(x["price"]) * FRAIS_ACHAT)
    return [(IMPORTANT, "Transferts", f"{CLUB} : {x['name']} ({x['pos']}, {x['age']} ans), {total} frais compris, +{nb(x['gain_sur'])} sur la "
                                      "note — à toi de dire oui")], section


def ecole(d) -> list:
    if not d["ecole"]:
        return []
    return ["## Jeunes (school)", "", "| Joueur | Poste | Âge | Jours restants | Potentiel |", "|---|---|---|---|---|"] + [
        f"| {e['name']} | {e['pos']} | {e['age']} | {e['days_left']} | {e['potential_level']} → {e['potential_target']} |" for e in d["ecole"]]


# ---------------------------------------------------------------------------
# Plan
# ---------------------------------------------------------------------------
def bilan(d, maintenant) -> str:
    ligue = [m for m in joues(d, maintenant) if genre(m) == "ligue"]
    c = {r: sum(m["my_result"] == r for m in ligue) for r in "WDL"}
    return f"ligue : {c['W']} V, {c['D']} N, {c['L']} D en {len(ligue)} matchs" if ligue else ""


def resultat(m) -> str:
    mot = {"W": "gagné", "D": "nul", "L": "perdu"}[m["my_result"]]
    return f"{mot} {m['pour']}-{m['contre']} {'contre' if m['is_home'] else 'chez'} {m['opponent']} ({coup(m):%d/%m})"


def registres_anciens(base, maintenant, jours: int = 7) -> str:
    """Les registres des jours précédents : une saisie dite faite la veille au soir reste faite."""
    jour = local(maintenant).date()
    return "\n".join(plan_commun.auj.lire_fait(jour - dt.timedelta(days=i), base) for i in range(1, jours + 1))


def construire(d, maintenant, fait="", erreurs=None, anciens=""):
    """{'lignes': [(priorité, catégorie, action)], 'notes': [str], 'fiche': str | None, 'demain': [...]}."""
    if erreurs:
        return plan_commun.lecture_incomplete(erreurs, "derbymanager")
    d = {k: (d.get(k) or []) for k in REQUETES}
    a_exporter = exports(d, maintenant, fait)
    lignes = lignes_exports(a_exporter)
    bloque = any(bloquant for *_, bloquant in a_exporter)
    prochains = a_venir(d, maintenant)
    if bloque or not d["joueurs"]:
        lignes.append((URGENT, "Question", f"{CLUB} : j'attends les exports ci-dessus avant de décider ; dis « fait » ensuite"))
        return {"lignes": lignes, "notes": [], "fiche": None, "demain": agenda_demain(d, maintenant)}
    joueurs, fiche, notes = d["joueurs"], [], []
    c = composition(joueurs)
    m = prochains[0] if prochains else None
    dernier = passes(d, maintenant)
    depuis = coup(dernier[-1]) if dernier else None
    if c is None:
        lignes.append((URGENT, "Export", "Exporte Équipe : moins de 11 joueurs disponibles lus"))
    elif m is None:
        lignes.append((SUIVI, "Composition", f"{CLUB} : rien — aucun match à venir au calendrier exporté"))
    else:
        tableaux, n_xi, n_banc = tableau_compo(c)
        cpa, n_cpa = coups_de_pied(d, c)
        regl, changes = reglages(d)
        titre = f"## Match – {m['opponent']} ({genre(m)}, {lieu(m)}, {coup(m):%d/%m %H:%M}) : {forme_de(c['cases'])}"
        bloc = [titre, "", *tableaux, "", *cpa, "", *regl]
        cle = f"{m['opponent']} {coup(m):%d/%m}".lower()   # [clé=adversaire JJ/MM] écrite un jour précédent
        saisie = declare(fait, ("compo",), maintenant, depuis) or plan_commun.fait_pour(
            "\n".join(x for x in anciens.splitlines() if cle in x.lower()), ("compo",), ("saisi", "enregistr"))
        if saisie:   # saisie dite faite : plus de rouge
            bloc = [x.replace(" 🔁", "") for x in bloc]
        fiche += bloc
        jour_match = coup(m).date()
        proche = (jour_match - local(maintenant).date()).days <= 1   # un match de demain se prépare aujourd'hui
        quand = "aujourd'hui" if jour_match == local(maintenant).date() else f"le {coup(m):%d/%m}"
        detail = [f"{n_xi} titulaire{'s' if n_xi > 1 else ''}" if n_xi else "", f"{n_banc} remplaçant{'s' if n_banc > 1 else ''}" if n_banc else "",
                  f"{n_cpa} set piece{'s' if n_cpa > 1 else ''}" if n_cpa else "", f"réglages ({', '.join(changes)})" if changes else ""]
        detail = [x for x in detail if x]
        if saisie:
            lignes.append((SUIVI, "Composition", f"{CLUB} : rien — composition contre {m['opponent']} déjà saisie (registre)"))
        elif not detail:
            lignes.append((SUIVI, "Composition", f"{CLUB} : rien — composition contre {m['opponent']} identique à la mienne"))
        else:
            lignes.append((URGENT if proche else IMPORTANT, "Composition",
                           f"{CLUB} : saisis contre {m['opponent']} avant {coup(m):%H:%M} {quand} ({forme_de(c['cases'])}) — "
                           f"à changer : {', '.join(detail)} (en rouge dans la fiche)"))
        if not changes:
            lignes.append((SUIVI, "Tactique", f"{CLUB} : rien — curseurs et options déjà au bon réglage"))
    tab, groupes, intensites = entrainement(d, joueurs)
    fiche += ["", *tab]
    if declare(fait, ("entraînement",), maintenant):
        lignes.append((SUIVI, "Entraînement", f"{CLUB} : rien — déjà réglé (registre du jour)"))
    elif groupes or intensites:
        quoi = [", ".join(f"{g} → {s}" for g, s in groupes) if groupes else "",
                f"{len(intensites)} intensité{'s' if len(intensites) > 1 else ''} (en rouge dans la fiche)" if intensites else ""]
        lignes.append((IMPORTANT, "Entraînement", f"{CLUB} : {' ; '.join(x for x in quoi if x)}"))
    else:
        lignes.append((SUIVI, "Entraînement", f"{CLUB} : rien — réglages conformes"))
    l, section = contrats(joueurs, maintenant, f"{fait}\n{anciens}")
    lignes += l
    fiche += ["", *section]
    l, section = marche(d, maintenant)
    lignes += l
    fiche += ["", *section, "", *ecole(d)]
    f = d["finances"][0] if d["finances"] else None
    if f:
        lignes.append((SUIVI, "Finances", f"{CLUB} : rien à saisir — {milliers(f['money'])} en caisse"))
    else:
        lignes.append((SUIVI, "Finances", f"{CLUB} : rien — Finances jamais exporté"))
    faits = joues(d, maintenant)
    if faits:
        lignes.append((SUIVI, "Analyse", f"{CLUB} : {resultat(faits[-1])} ; {bilan(d, maintenant)}"))
    lignes.sort(key=lambda x: RANG[x[0]])
    lus = [instant(j["captured_at"]) for j in joueurs]
    notes.append(f"{CLUB} : effectif du {local(max(lus)):%d/%m %H:%M}, {len(joueurs)} joueurs.")
    p = local(maintenant)
    a_faire = [(a, b, t) for a, b, t in lignes if " : rien" not in t and b != "Analyse"]
    tete = [f"# Derby Manager — {CLUB}, fiche du {p:%d/%m %H:%M}", "En rouge sur la page (🔁 ici) : les cases à changer.",
            "\n".join(["## À faire", "", "| Priorité | Catégorie | Action |", "|---|---|---|"]
                      + [f"| {a} | {b} | {t.replace('|', '/')} |" for a, b, t in a_faire]) if a_faire else "## À faire\n\nRien à changer."]
    cal = calendrier_exports.de("derbymanager", d, maintenant)
    texte = "\n\n".join(tete) + "\n\n" + re.sub(r"\n{3,}", "\n\n", "\n".join(fiche)).strip() + (f"\n\n{cal}" if cal else "") + "\n"
    return {"lignes": lignes, "notes": notes, "fiche": texte, "demain": agenda_demain(d, maintenant)}


def agenda_demain(d, maintenant) -> list:
    jour = local(maintenant).date() + dt.timedelta(days=1)
    res = [(f"{coup(m):%H:%M}", f"{m['opponent']} ({genre(m)}, {lieu(m)}), composition avant le coup d'envoi")
           for m in sorted((m for m in d.get("matchs") or [] if coup(m).date() == jour), key=coup)]
    res.append(("à toute heure", "Exports Équipe, Finances, School, Marché et Transferts"))
    return res


def rendre(plan, maintenant, lien_fiche=None, exports_seuls=False) -> str:
    jour = local(maintenant).date() + dt.timedelta(days=1)
    plan = {**plan, "demain": [(f"{heure_paris.JOURS[jour.weekday()]} {jour:%d/%m}, {h}", t) for h, t in plan.get("demain") or ()]}
    return plan_commun.rendre(plan, maintenant, "Derby Manager", f"({CLUB})", lien_fiche, exports_seuls)


def main(argv=None, executer=None, base=BASE) -> int:
    def du_jour(d, maintenant, fait="", erreurs=None):
        return construire(d, maintenant, fait, erreurs, registres_anciens(base, maintenant))

    return plan_commun.main(argv, jeu="derbymanager", doc=__doc__, lire_jeu=lire, construire=du_jour, exports=exports,
                            rendre_jeu=rendre, base=base, executer=executer, page=fiche_html_derbymanager.ecrire)


if __name__ == "__main__":
    sys.exit(main())

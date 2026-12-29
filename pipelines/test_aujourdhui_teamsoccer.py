"""Que faire Team Soccer : un cas par règle, sans base (données de jeu_essai/teamsoccer.py).

  python -I pipelines/test_aujourdhui_teamsoccer.py   (code 1 si un cas se trompe)

Chaque fonction cite la règle qu'elle garde (R-, A- = docs/attentes/attentes.md ; « u JJ/MM » = docs/regles-utilisateur.md ou
consigne Team Soccer). Une remarque de l'utilisateur sur Team Soccer = un cas ajouté ici dans le même commit.
"""
import contextlib
import copy
import datetime as dt
import io
import re
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ICI / "jeu_essai"))
import aujourdhui_teamsoccer as ts  # noqa: E402
import forme  # noqa: E402
import teamsoccer as essai  # noqa: E402

PARIS = ZoneInfo("Europe/Paris")
MAINTENANT = dt.datetime(2026, 12, 28, 15, 0, tzinfo=PARIS)  # lundi : Donkey 19:30 ce soir, Cows mardi 13:50
COWS, DONKEY = essai.COWS, essai.DONKEY
COLONNES_COMPO = ["Empl.", "Poste", "Joueur", "Compétence clé", "Forme", "Ultra déf.", "Défensive", "Médiane", "Offensive", "Finition"]


def donnees():
    return essai.vues(MAINTENANT)


def plan(d=None, maintenant=MAINTENANT, fait="", erreurs=None):
    p = ts.construire(d if d is not None else donnees(), maintenant, fait, erreurs)
    p["rendu"] = ts.rendre(p, maintenant, "lien" if p["fiche"] else None)
    return p


def actions(p, categorie=None, club=None):
    return [a for _, c, a in p["lignes"] if (categorie is None or c == categorie) and (club is None or club in a)]


def texte(p, categorie=None, club=None):
    return " | ".join(actions(p, categorie, club))


def section(fiche, titre):
    """La section « ## titre… » de la fiche."""
    bloc = next((b for b in re.split(r"(?m)^## ", fiche or "")[1:] if b.startswith(titre)), None)
    return bloc


def compo(p, club):
    """Lignes du tableau de composition du club : [{colonne: valeur}]."""
    bloc = section(p["fiche"], f"{club} – ")
    if bloc is None:
        return []
    lignes = [l for l in bloc.splitlines() if re.match(r"^\| \d+ \| (GB|D[LCR]|M[LCR]|A[LCR]) \|", l)]
    return [dict(zip(COLONNES_COMPO, [c.strip() for c in l.strip("|").split("|")])) for l in lignes]


def banc(p, club):
    bloc = section(p["fiche"], f"{club} – ")
    return re.findall(r"(?m)^\| (\d) \| ([^|]+?) \| (GB|DC|MC|AC) \|$", bloc or "")


def noms(rows):
    return [r["Joueur"] for r in rows]


def joueur(d, nom):
    return next(j for j in d["joueurs"] if j["name"] == nom)


def capture(d, endpoint, quand, team=None, marche=None):
    for c in d["captures"]:
        if c["endpoint"] == endpoint and (team is None or c["q_team_id"] == team) and (marche is None or c["marche"] == marche):
            c["quand"] = None if quand is None else essai.utc(quand)
    d["captures"] = [c for c in d["captures"] if c["quand"]]


def cible(team=COWS, **autres):
    c = {"team_id": team, "zone": "DEF", "listing_id": 1, "name": "Cible Une", "age": 19, "key_skill": 99, "forme": 100,
         "weakest_starter": "CowDef4", "weakest_starter_key": 87, "gain_key": 12, "asking_price": 200000, "bids": 0,
         "deadline_paris": "2026-12-30T21:15:00", "seen_at": essai.utc(MAINTENANT - dt.timedelta(hours=1))}
    c.update(autres)
    return c


# ---- Format et socle --------------------------------------------------------------------------------------------------------

def test_format_accepte_par_le_controle_commun():
    """R-3, R-12 : le plan et la fiche passent forme.py (le même contrôle que les autres jeux)."""
    p = plan()
    assert forme.fautes_de(p["rendu"], "teamsoccer") == [], forme.fautes_de(p["rendu"], "teamsoccer")
    assert forme.fautes_de(p["fiche"], "teamsoccer") == [], forme.fautes_de(p["fiche"], "teamsoccer")


def test_les_deux_clubs_toujours():
    """T1, R-3 : un seul tableau, les deux clubs ; chaque domaine a sa ligne pour chacun (u 15/12)."""
    p = plan()
    assert p["rendu"].count("|---|---|---|") == 1
    for club in ("Cows", "Donkey"):
        cats = {c for _, c, a in p["lignes"] if a.startswith(club)}
        assert {"Composition", "Entraînement", "Transferts", "Académie/Draft", "Finances"} <= cats, (club, cats)


def test_priorites_triees_et_categories_fixes():
    """R-3 : urgent d'abord ; catégories de la liste fixe."""
    p = plan()
    rangs = [ts.RANG[x] for x, _, _ in p["lignes"]]
    assert rangs == sorted(rangs)
    assert all(forme.norm(c) in forme.CATEGORIES for _, c, _ in p["lignes"])


def test_reponse_sans_composition_ni_consignes():
    """u 28/12 : la réponse est le tableau des actions et le lien de la fiche, jamais les compos ni les consignes."""
    p = plan()
    assert "Ultra déf." not in p["rendu"] and "Dégager" not in p["rendu"] and "lien" in p["rendu"]


def test_aujourdhui_seulement_sans_si_sans_jargon():
    """R-1, R-5 : ni « demain » comme étape, ni « si », ni nom de table, de fichier, de conseil ou d'agent."""
    for p in (plan(), plan(ts_vide())):
        t = p["rendu"].split("## 🗓️ Demain et après")[0] + (p["fiche"] or "")  # u 29/12 : la partie « Demain » est demandée
        for interdit in (r"\bsi\b", r"(?i)demain", r"après le prochain", r"\bplus tard\b", r"gold\.", r"silver\.", r"\bts_",
                         r"\bC-0\d\d", r"(?i)\bagent\b", r"\.py\b", r"\bNone\b", r"\bnan\b"):
            assert not re.search(interdit, t), (interdit, re.search(interdit, t).group(0), t[:200])


# ---- Composition ------------------------------------------------------------------------------------------------------------

def test_compo_complete_emplacements_exacts():
    """R-4, R-12 : onze emplacements 0-10 nommés DL/DC/DR, ML/MC/MR, AC ; aucune case vide."""
    p = plan()
    for club in ("Cows", "Donkey"):
        rows = compo(p, club)
        assert [r["Empl."] for r in rows] == [str(i) for i in range(11)], (club, rows)
        assert [r["Poste"] for r in rows] == ["GB", "DL", "DC", "DC", "DR", "ML", "MC", "MC", "MR", "AC", "AC"]
        assert all(v not in ("", "-", "—") for r in rows for v in r.values())
        assert len(set(noms(rows))) == 11


def test_toutes_les_formations_ont_leurs_etiquettes():
    """R-4 : les six formations du jeu donnent onze joueurs aux postes exacts."""
    attendu = {"1-4-3-3": ["GB", "DL", "DC", "DC", "DR", "ML", "MC", "MR", "AL", "AC", "AR"],
               "1-5-4-1": ["GB", "DL", "DC", "DC", "DC", "DR", "ML", "MC", "MC", "MR", "AC"]}
    for f in ts.FORMATIONS:
        xi, b, _ = ts.onze(essai.effectif(COWS), f, {})
        assert len(xi) == 11 and len(b) == 6, f
        if f in attendu:
            assert [e for _, e, _, _ in xi] == attendu[f], (f, [e for _, e, _, _ in xi])


def test_cotes_au_meilleur_centreur():
    """Latéraux et ailiers = les meilleurs en Centres parmi les retenus ; les axiaux au milieu."""
    p = plan()
    rows = {r["Empl."]: r["Joueur"] for r in compo(p, "Cows")}
    assert {rows["1"], rows["4"]} == {"CowDef3 105", "CowDef4 106"}
    assert {rows["2"], rows["3"]} == {"CowDef1 103", "CowDef2 104"}


def test_consignes_format_valide():
    """R-12 (31/10, 04/11) : GB dégager partout ; Ultra déf. dégager, Défensive passer → milieux, Finition tirer ; chaque
    « Passer » porte sa cible ; les centraux ne centrent ni ne dribblent ; « Centrer » vise les attaquants."""
    p = plan()
    for club in ("Cows", "Donkey"):
        for r in compo(p, club):
            cases = [r[c] for c in ("Ultra déf.", "Défensive", "Médiane", "Offensive", "Finition")]
            if r["Poste"] == "GB":
                assert cases == ["Dégager"] * 5
                continue
            assert cases[0] == "Dégager" and cases[1] == "Passer → milieux" and cases[4] == "Tirer", cases
            assert all("→" in c for c in cases if c.startswith("Passer"))
            assert all(c == "Centrer → attaquants" for c in cases if c.startswith("Centrer"))
            if r["Poste"] == "DC":
                assert not any(c.startswith(("Centrer", "Dribbler")) for c in cases)


def test_egalite_de_competences_donne_passer():
    """Fiche tactique : Passe = Conduite = Centres → passer."""
    j = {"passing": 60, "crosses": 60, "dribbling": 60}
    for e in ("DL", "ML", "MC", "MR"):
        assert not any(c.startswith(("Centrer", "Dribbler")) for c in ts.consignes(e, j)), e


def test_banc_de_six_qui_couvre_chaque_ligne():
    """Fiche : banc de 6 couvrant GB, DC, MC, AC, sans titulaire."""
    p = plan()
    for club in ("Cows", "Donkey"):
        b = banc(p, club)
        assert len(b) == 6 and {r for _, _, r in b} == {"GB", "DC", "MC", "AC"}
        assert not set(n for _, n, _ in b) & set(noms(compo(p, club)))


def test_remplacements_programmes_dits():
    """R-12 : la ligne « Remplacements programmés » finit chaque composition."""
    p = plan()
    assert p["fiche"].count("**Remplacements programmés** : aucun") == p["fiche"].count("| Banc |") >= 2


def test_blesses_suspendus_vendus_exclus():
    """Blessé, suspendu ou en vente : ni titulaire ni remplaçant, et cité comme absent."""
    d = donnees()
    joueur(d, "CowDef1 103")["injury_days"] = 4
    joueur(d, "CowMil1 109")["suspended"] = True
    next(b for b in d["bilan"] if b["player_id"] == 116)["on_sale"] = True
    p = plan(d)
    alignes = noms(compo(p, "Cows")) + [n for _, n, _ in banc(p, "Cows")]
    for nom in ("CowDef1 103", "CowMil1 109", "CowAtt1 116"):
        assert nom not in alignes and nom in section(p["fiche"], "Cows – "), nom


def test_forme_sous_60_cede_sa_place():
    """Fiche tactique : un remplaçant en forme avant un titulaire sous 60 de Forme."""
    d = donnees()
    joueur(d, "CowDef1 103")["forme"] = 45
    assert "CowDef1 103" not in noms(compo(plan(d), "Cows"))


def test_bot_on_repose_les_deux_jaunes():
    """Fiche tactique : contre un bot on repose les 2 jaunes ; contre un humain on les garde."""
    d = donnees()
    joueur(d, "DonkDef1 203")["yellow_cards"] = 2
    joueur(d, "CowDef1 103")["yellow_cards"] = 2
    p = plan(d)
    assert "DonkDef1 203" not in noms(compo(p, "Donkey"))
    assert "CowDef1 103 (2 jaunes)" in noms(compo(p, "Cows"))


def test_deux_defaites_changent_la_formation():
    """A-1 : série de défaites = changement fort, jamais « ne rien changer » ; une seule défaite ne change rien."""
    d = donnees()
    for m in d["matchs"]:
        if m["match_id"] == 8002:
            m["home_score"], m["away_score"] = 3, 1  # Cows à l'extérieur : défaite
    assert "1-4-4-2" in texte(plan(d), "Composition", "Cows")
    for m in d["matchs"]:
        if m["match_id"] == 8001:
            m["home_score"], m["away_score"] = 0, 1
    p = plan(d)
    assert "1-3-5-2" in texte(p, "Composition", "Cows") and "défaites de suite" in texte(p, "Composition", "Cows")
    assert [r["Poste"] for r in compo(p, "Cows")].count("MC") == 3


def test_on_garde_les_places_et_on_ne_redonne_que_les_changements():
    """u 28/12 (compo) : la saisie du jeu est gardée ; une composition identique à la mienne n'est pas redemandée (R-7)."""
    base = plan()
    d = donnees()
    ids = {j["name"]: j["player_id"] for j in d["joueurs"]}
    positions = {str(r["Empl."]): ids[r["Joueur"]] for r in compo(base, "Cows")}
    d["compos"].append({"team_id": COWS, "match_id": 8003, "formation": "1-4-4-2", "play_style": "neutral",
                        "player_positions": positions, "bench": {"changes": []},
                        "updated_at": essai.utc(MAINTENANT), "day": "2026-12-28"})
    p = plan(d)
    assert "rien — composition contre Rival FC déjà saisie" in texte(p, "Composition", "Cows")
    assert noms(compo(p, "Cows")) == noms(compo(base, "Cows"))  # même 11, mêmes cases : rien à ressaisir
    d2 = copy.deepcopy(d)
    saisie = d2["compos"][-1]["player_positions"]
    saisie["1"], saisie["9"] = saisie["9"], saisie["1"]  # un défenseur saisi en attaque et l'inverse
    q = texte(plan(d2), "Composition", "Cows")
    assert "changent de place" in q and "déjà saisie" not in q, q
    joueur(d, "CowDef1 103")["injury_days"] = 3
    q = texte(plan(d), "Composition", "Cows")
    assert "saisis les changements" in q and "sortent : CowDef1 103" in q and "entrent : CowDef5 107" in q, q


def test_remplacements_programmes_a_vider():
    """Leçon du 30/10 : des remplacements enregistrés dans le jeu = « vide l'onglet »."""
    d = donnees()
    d["compos"].append({"team_id": COWS, "match_id": 8003, "formation": "1-4-4-2", "play_style": "neutral",
                        "player_positions": None, "bench": {"changes": [{"minute": 60}]},
                        "updated_at": essai.utc(MAINTENANT), "day": "2026-12-28"})
    assert "vide l'onglet Remplacements" in texte(plan(d), "Composition", "Cows")


def test_verrou_deux_heures_avant():
    """Match calculé 2 h avant : après la limite, plus de composition pour ce match."""
    soir = MAINTENANT.replace(hour=18)
    d = donnees()  # Donkey à 19:30, il est 18:00
    p = plan(d, soir)
    assert "verrouillé" in texte(p, "Composition", "Donkey") and section(p["fiche"], "Donkey – ") is None


def test_heures_de_paris_ete_comme_hiver():
    """R-9 : limite = coup d'envoi − 2 h, à l'heure de Paris, en hiver (UTC+1) comme en été (UTC+2)."""
    assert "avant 17:30 aujourd'hui" in texte(plan(), "Composition", "Donkey")
    ete = dt.datetime(2027, 6, 28, 15, 0, tzinfo=PARIS)
    p = plan(essai.vues(ete), ete)
    assert "avant 17:30 aujourd'hui" in texte(p, "Composition", "Donkey"), texte(p, "Composition", "Donkey")


def test_meme_onze_que_la_derniere_fois_est_dit():
    """u 28/12 : garder la composition enregistrée et ne donner que les changements ; aucun changement se dit."""
    d = donnees()
    p = plan(d)
    places = {r["Empl."]: next(j["player_id"] for j in d["joueurs"] if r["Joueur"].startswith(j["name"])) for r in compo(p, "Cows")}
    etiquettes = {r["Empl."]: r["Poste"] for r in compo(p, "Cows")}
    for c in d["compos"]:
        if c["team_id"] == COWS:
            c["player_positions"] = {e: {"player_id": i, "position": etiquettes[e]} for e, i in places.items()}
    d["compos"] = [c for c in d["compos"] if c["team_id"] == COWS]
    assert "même onze et mêmes places que la dernière fois" in texte(plan(d), "Composition", "Cows")


def test_match_lointain_rien_a_saisir_mais_compo_dans_la_fiche():
    """R-1 : rien à faire au-delà de demain ; u 28/12 : toutes les compos sont quand même dans la fiche."""
    d = donnees()
    for m in d["matchs"]:
        if m["status"] == "scheduled":
            m["match_date"] = essai.utc(MAINTENANT + dt.timedelta(days=4))
    p = plan(d)
    assert "rien — prochain match le 01/01" in texte(p, "Composition", "Cows") and len(compo(p, "Cows")) == 11


def test_toutes_les_compos_des_prochains_jours():
    """u 28/12 et 29/12 : chaque match des 2 prochains jours est nommé dans la fiche ; des cases identiques ne sont écrites qu'une fois."""
    d = donnees()
    suivant = dict(next(m for m in d["matchs"] if m["match_id"] == 8003), match_id=8004,
                   match_date=essai.utc(MAINTENANT + dt.timedelta(days=1, hours=3)), competition="coupe")
    d["matchs"].append(suivant)
    p = plan(d)
    assert "(coupe, " in p["fiche"] and p["fiche"].count("## Cows – Rival FC") == 2, p["fiche"]  # une couleur par compétition
    d["matchs"].append(dict(suivant, match_id=8005, match_date=essai.utc(MAINTENANT + dt.timedelta(days=2))))
    assert "Mêmes cases pour : " in plan(d)["fiche"]


def test_composition_de_l_amical_avec_les_remplacants():
    """u 28/12, R-10 : l'amical a sa composition complète, les non-titulaires d'abord."""
    p = plan()
    bloc = section(p["fiche"], "Cows – Amical")
    assert bloc and len(re.findall(r"(?m)^\| \d+ \| (?:GB|D[LCR]|M[LCR]|A[LCR]) \|", bloc)) == 11, p["fiche"]
    assert "CowGardien2" in bloc.split("| Banc |")[0]


def enregistrer(d, club, p):
    """La composition du jeu, avec les consignes que la fiche propose (au format exporté par le site)."""
    mots = {v: k for k, v in ts.ACTIONS_JEU.items()}
    cibles = {v: k for k, v in ts.CIBLES_JEU.items()}
    ordres = []
    for r in compo(p, club):
        e = {"playerId": joueur(d, r["Joueur"].split(" (")[0])["player_id"], "zones": {}, "targets": {}}
        for z, colonne in zip(ts.ZONES_JEU, COLONNES_COMPO[5:]):
            action, _, cible_ = r[colonne].partition(" → ")
            e["zones"][z] = [mots[action]]
            if cible_:
                e["targets"][f"{z}_{mots[action]}"] = cibles[cible_]
        ordres.append(e)
    next(c for c in d["compos"] if c["team_id"] == club_id(club))["tactical_orders"] = ordres
    return ordres


def club_id(club):
    return COWS if club == "Cows" else DONKEY


def test_consignes_differentes_en_rouge_une_par_une():
    """u 28/12 : « tous les changements » : seule la case qui diffère de l'enregistré est marquée, et le plan la compte."""
    d = donnees()
    ordres = enregistrer(d, "Cows", plan(d))
    p = plan(d)
    assert "consignes à changer" not in texte(p, "Composition", "Cows")
    assert "🔁" not in section(p["fiche"], "Cows – Rival").split("| Banc |")[0]
    ordres[1]["zones"]["finalizacion"] = ["despejar"]
    p = plan(d)
    assert "1 consignes à changer" in texte(p, "Composition", "Cows")
    assert section(p["fiche"], "Cows – Rival").split("| Banc |")[0].count("🔁") == 1


def test_fiche_porte_toutes_les_actions():
    """u 28/12 : la fiche seule suffit : chaque ligne du plan y est, club par club."""
    p = plan()
    bloc = section(p["fiche"], "À faire")
    assert all(a.replace("|", "/") in bloc for a in actions(p)), bloc


# ---- Exports ----------------------------------------------------------------------------------------------------------------

def test_tout_frais_aucun_export():
    """u 09/12 : aucune demande d'export sans besoin."""
    assert actions(plan(), "Export") == []


def test_marche_chaque_jour_par_club():
    """u 17/11 : le marché de plus de 24 h est redemandé, club par club, et aucune cible n'est proposée dessus."""
    d = donnees()
    capture(d, "transfer_listings", MAINTENANT - dt.timedelta(hours=30), marche="masculin")
    d["cibles"] = [cible()]
    p = plan(d)
    assert [a for a in actions(p, "Export") if a.startswith("Exporte Transferts")] == \
        ["Exporte Transferts — Chomelix Cows : le marché se regarde chaque jour"]
    assert "en attente" in texte(p, "Transferts", "Cows") and "Cible Une" not in p["rendu"]


def test_finances_une_fois_par_semaine():
    """u 25/12 : la page Finances une fois par semaine (après la clôture du lundi), pas tous les jours."""
    d = donnees()
    lundi_matin = MAINTENANT.replace(hour=9)
    capture(d, "team_finances", lundi_matin, team=COWS)
    jeudi = MAINTENANT + dt.timedelta(days=3)
    pages = [(club, page) for _, club, page, _, _ in ts.exports(d, jeudi)]
    assert ("Chomelix Cows", "Finances") not in pages
    capture(d, "team_finances", MAINTENANT - dt.timedelta(days=1), team=COWS)  # dimanche, avant la clôture
    assert ("Chomelix Cows", "Finances") in [(c, pg) for _, c, pg, _, _ in ts.exports(d, MAINTENANT)]


def test_effectif_redemande_seulement_apres_un_changement():
    """Match joué, entraînement du vendredi ou 7 jours : sinon l'effectif en base sert."""
    assert ts.effectif_perime(donnees(), COWS, MAINTENANT) is None
    d = donnees()
    capture(d, "players", MAINTENANT - dt.timedelta(days=3), team=COWS)  # avant le match de samedi
    assert "match a été joué" in ts.effectif_perime(d, COWS, MAINTENANT)
    d = donnees()
    d["matchs"] = []
    capture(d, "players", dt.datetime(2026, 12, 24, 12, 0, tzinfo=PARIS), team=COWS)
    assert "vendredi" in ts.effectif_perime(d, COWS, MAINTENANT)


def test_effectif_perime_arrete_ce_club_seulement():
    """u 30/11 : « il doit s'arrêter à la liste d'exports » — pas de décision sur un effectif périmé ; l'autre club continue."""
    d = donnees()
    capture(d, "players", None, team=COWS)
    p = plan(d)
    assert "Exporte Effectif — Chomelix Cows : jamais reçu" in texte(p, "Export")
    assert "j'attends les exports" in texte(p, "Question", "Chomelix Cows")
    assert section(p["fiche"], "Cows – ") is None and compo(p, "Donkey")


def test_matchs_perimes_arretent_tout():
    """Sans calendrier à jour : aucune décision, seulement la liste."""
    d = donnees()
    capture(d, "matches", MAINTENANT - dt.timedelta(hours=40))
    p = plan(d)
    assert p["fiche"] is None and {c for _, c, _ in p["lignes"]} <= {"Export", "Question"}


def ts_vide():
    return {k: [] for k in ts.REQUETES}


def test_base_videe_par_la_purge():
    """Après la purge du 26/12 (base vide) : la liste complète des exports, pour les deux clubs, sans erreur."""
    p = plan(ts_vide())
    t = texte(p, "Export")
    for page in ("Matchs", "Effectif", "Composition", "Finances", "Stade", "Scout jeunes", "Transferts", "Gymnase", "Ligue", "Forum"):
        assert f"Exporte {page}" in t, page
    assert "Chomelix Cows et Ben Ahmed Donkey" in t
    assert forme.fautes_de(p["rendu"], "teamsoccer") == []


def test_page_de_match_manquante_nommee():
    """u 15/12 : une page manquante est dite avec le match et à quoi elle sert."""
    d = donnees()
    d["detailles"] = [x for x in d["detailles"] if x["match_id"] != 8002]
    for m in d["matchs"]:
        if m["match_id"] == 8002:
            m["home_score"], m["away_score"] = 3, 1  # Cows à l'extérieur : défaite
    assert "Exporte Page du match — Chomelix Cows : Rival FC du 26/12 : sans elle, pas d'analyse" in texte(plan(d), "Export")


def test_pas_de_page_de_match_pour_une_victoire_ou_un_nul():
    """u 04/12 : aucun export sans besoin ; seule une défaite s'analyse."""
    d = donnees()
    d["detailles"] = []
    assert "Page du match" not in " ".join(a for _, _, a in plan(d)["lignes"])


def test_lecture_en_echec_aucune_decision():
    """R-9 : une lecture en échec = aucune décision sur des données partielles."""
    p = plan(erreurs={"matchs": "délai"})
    assert p["fiche"] is None and len(p["lignes"]) == 1 and "relance" in p["lignes"][0][2]


# ---- Registre ---------------------------------------------------------------------------------------------------------------

def test_jamais_redemander_ce_qui_est_fait():
    """R-7 : composition, révélation, gymnase, achat et export déclarés au registre du jour ne ressortent pas."""
    d = donnees()
    d["cibles"] = [cible()]
    capture(d, "transfer_listings", MAINTENANT - dt.timedelta(hours=30), marche="feminin")
    fait = ("- composition enregistrée pour les cows\n- révélation faite pour les deux clubs\n"
            "- gymnase saisi (chomelix)\n- achat : enchéri pour les cows\n- export transferts donkey fait\n")
    p = plan(d, fait=fait)
    assert "déjà saisie (registre du jour)" in texte(p, "Composition", "Cows")
    assert "saisis" in texte(p, "Composition", "Donkey")
    assert all("rien — révélation du jour déjà faite" in a for a in actions(p, "Académie/Draft") if "révél" in a)
    assert not any("révèle" in a for a in actions(p))
    assert "achat de la semaine est fait" in texte(p, "Transferts", "Cows")
    assert "Exporte Transferts" not in texte(p, "Export")


def test_registre_ignore_ce_qui_n_est_pas_fait():
    """Une ligne « pas encore » ou d'un autre club ne compte pas."""
    assert not ts.fait_pour("- composition pas encore enregistrée (cows)", COWS, ("compo",), ("enregistr",))
    assert not ts.fait_pour("- composition enregistrée donkey", COWS, ("compo",), ("enregistr",))


def test_un_export_au_registre_ne_vaut_pas_saisie():
    """« Export Composition — fait » dit que la page est arrivée, pas que la compo ou le gymnase sont saisis dans le jeu."""
    for ligne in ("- export composition des cows fait", "- [21:24 utc] exports gymnase, composition — vérifié en base",
                  "- nouveaux exports composition : fait"):
        assert not ts.fait_pour(ligne, COWS, ("compo",), ("enregistr", "saisi", "fait")), ligne
        assert ts.fait_pour(ligne, COWS, ("composition", "gymnase"), ("export",)), ligne
    assert ts.fait_pour("- composition des cows saisie puis exportée", COWS, ("compo",), ("saisi",))
    p = plan(donnees(), fait="- export composition fait\n")
    assert "déjà saisie" not in texte(p, "Composition")


# ---- Argent et transferts ---------------------------------------------------------------------------------------------------

def test_reserve_d_une_semaine():
    """u 02/12 et 21/12 : « une semaine de charge semble correct »."""
    solde, disponible, charges, _ = ts.capacite(donnees(), COWS)
    assert (solde, charges, disponible) == (1000000, 250000, 750000)


def test_depense_ancienne_deja_dans_le_solde():
    """Une dépense décidée il y a plus d'une semaine est dans le relevé : elle n'est pas retirée deux fois."""
    d = donnees()
    d["depenses"] = [{"team_id": COWS, "decided_on": "2026-11-02", "label": "places", "amount": 585280},
                     {"team_id": COWS, "decided_on": "2026-12-28", "label": "enchère", "amount": 100000}]
    assert ts.capacite(d, COWS)[1] == 650000


def test_achat_finançable_nomme_avec_plafond_et_sans_mise_automatique():
    """T3, A-4 : cible nommée, meilleure que le plus faible titulaire, plafond dans le budget, « c'est toi qui mises »."""
    d = donnees()
    d["cibles"] = [cible(asking_price=200000), cible(name="Trop Chère", listing_id=2, asking_price=900000, gain_key=13)]
    t = texte(plan(d), "Transferts", "Cows")
    assert "enchéris sur Cible Une" in t and "99 contre 87 pour CowDef4" in t and "maximum 256 000 $" in t, t
    assert "c'est toi qui mises" in t and "revente bloquée 7 semaines" in t and "Trop Chère" not in t


def test_aucune_cible_raison_chiffree():
    """A-4 : sans achat, la raison chiffrée."""
    d = donnees()
    d["cibles"] = [cible(asking_price=900000)]
    t = texte(plan(d), "Transferts", "Cows")
    assert "rien — marché du 28/12 14:00 regardé, un seul joueur meilleur que nos titulaires, trop cher" in t and "750 000 $" in t, t


def test_un_achat_par_semaine_et_effectif_plein():
    """Règle du jeu : 1 achat par semaine ; 24 joueurs au plus."""
    d = donnees()
    d["cibles"] = [cible()]
    next(f for f in d["finances"] if f["team_id"] == COWS)["new_signings"] = 90000
    assert "achat de la semaine est fait" in texte(plan(d), "Transferts", "Cows")
    d = donnees()
    d["cibles"] = [cible()]
    d["joueurs"] += [essai.joueur(900 + i, COWS, "Plein", "DEF", 10) for i in range(4)]
    assert "effectif plein (24)" in texte(plan(d), "Transferts", "Cows")


def test_enchere_en_cours_qui_finit():
    """A-13 : une enchère qui finit dans moins de 2 h passe en urgent."""
    d = donnees()
    d["encheres"] = [{"team_id": COWS, "listing_id": 5, "name": "Cible Cinq", "asking_price": 1,
                      "deadline": essai.utc(MAINTENANT + dt.timedelta(minutes=70))}]
    p = plan(d)
    assert any(x == ts.URGENT and "Cible Cinq finit à 16:10" in a for x, _, a in p["lignes"]), texte(p, "Transferts")


def test_vente_seulement_en_surnombre_et_avec_accord():
    """A-4 : vente nommée d'un joueur en surnombre de 24 ans et plus, jamais sous 19 joueurs, jamais sans accord."""
    d = donnees()
    next(b for b in d["bilan"] if b["player_id"] == 108)["statut"] = "surplus"  # CowDef6, 25 ans
    t = texte(plan(d), "Transferts", "Cows")
    assert "vente possible de CowDef6 108" in t and "seulement avec ton accord" in t, t
    d["joueurs"] = [j for j in d["joueurs"] if j["team_id"] != COWS or j["player_id"] > 102]
    assert "vente possible" not in texte(plan(d), "Transferts", "Cows")


def test_solde_negatif_aucun_achat():
    """Règle du jeu : solde négatif = ni achat ni stade."""
    d = donnees()
    d["cibles"] = [cible()]
    next(f for f in d["finances"] if f["team_id"] == COWS)["balance"] = -5000
    p = plan(d)
    assert "aucun achat possible" in texte(p, "Transferts", "Cows")
    assert any(x == ts.URGENT and "solde est négatif" in a for x, _, a in p["lignes"])


def test_argent_libre_va_au_stade_rentable():
    """A-3, u 29/12 « dis-moi les places à acheter » : des places chiffrées si remboursées en 21 matchs à domicile."""
    p = plan()
    assert "achète 5000 places basique (750 000 $, remboursées en 12 matchs à domicile)" in texte(p, "Finances", "Cows")
    d = donnees()
    for s in d["stade"]:
        s["home_matches_to_repay"] = 22.0
    assert "aucune place remboursée en 21 matchs ou moins" in texte(plan(d), "Finances", "Cows")
    d["stade"] = []
    assert "stade plein, aucune place à ajouter" in texte(plan(d), "Finances", "Cows")


def test_argent_de_la_cible_n_est_pas_depense_deux_fois():
    """L'argent d'une cible proposée n'est pas redonné au stade."""
    d = donnees()
    d["cibles"] = [cible(asking_price=200000)]
    assert "achète 3293 places" in texte(plan(d), "Finances", "Cows"), texte(plan(d), "Finances", "Cows")


# ---- Gymnase, académie, analyse ---------------------------------------------------------------------------------------------

def test_regles_du_gymnase():
    """Règles du jeu : Endurance ≤ 30 seule, 28 ans et plus à 40 %, intensité selon la Forme, compétence clé pleine → Contrôle."""
    j = essai.joueur(1, COWS, "J", "DEF", 80)
    assert ts.reglage(dict(j, forme=94)) == ("defense", 70)
    assert ts.reglage(dict(j, forme=75)) == ("defense", 60)
    assert ts.reglage(dict(j, forme=60)) == ("defense", 40)
    assert ts.reglage(dict(j, stamina=28))[0] == "stamina"
    assert ts.reglage(dict(j, age=29))[1] == 40
    assert ts.reglage(dict(j, defense=100))[0] == "ball_control"


def test_gymnase_seulement_les_changements():
    """Format commun : « Joueur | Actuel | À mettre », seulement ceux qui changent."""
    d = donnees()
    d["gymnase"] = [{"player_id": j["player_id"], "training_type": ts.reglage(j)[0], "intensity": ts.reglage(j)[1]}
                    for j in d["joueurs"]]
    p = plan(d)
    assert "rien — 20 réglages vérifiés" in texte(p, "Entraînement", "Cows") and section(p["fiche"], "Gymnase Cows") is None
    d["gymnase"][0]["intensity"] = 100
    p = plan(d)
    assert "change 1 réglages" in texte(p, "Entraînement", "Cows")
    bloc = section(p["fiche"], "Gymnase Cows")
    assert "| CowGardien1 101 | Contrôle 100 % | Contrôle 70 % 🔁 |" in bloc and bloc.count("\n| Cow") == 1, bloc


def test_academie_une_revelation_par_club_et_jeune_complet():
    """Règle du jeu (04/11) : une révélation par jour, sur le jeune prometteur ; jeune complet meilleur qu'un titulaire = monter."""
    p = plan()
    assert [a for a in actions(p, "Académie/Draft", "Cows") if "révèle" in a] == \
        ["Cows : révèle la compétence Contrôle chez Espoir 18 (15 ans, 3/10 révélées)"]
    d = donnees()
    y = next(y for y in d["academie"] if y["team_id"] == COWS and y["name"].startswith("Espoir"))
    y.update(revealed_count=10, key_skill=93, verdict="MONTER")
    assert "monte Espoir 18 (Défense 93 contre 87 pour Def 4)" in texte(plan(d), "Académie/Draft", "Cows")


def test_haute_performance_seulement_avec_des_tsc_et_avec_accord():
    """Ancien agenda : le Centre de Haute Performance reste signalé ; rien sans TSC au compte, jamais sans accord."""
    d = donnees()
    ligne = {"team_id": COWS, "total_tsc": 20, "account_tsc": 100, "tsc_needed": 30, "as_of": MAINTENANT.date().isoformat()}
    d["hpc"] = [ligne]
    t = texte(plan(d), "Finances", "Cows")
    assert "il manque 30 TSC pour 50 ; tu peux en verser 30 (compte : 100), seulement avec ton accord" in t, t
    d["hpc"] = [dict(ligne, total_tsc=60, tsc_needed=0)]
    assert "rien d'obligatoire — 60 TSC versés (seuil de 50 atteint)" in texte(plan(d), "Finances", "Cows")
    for change in ({"account_tsc": 0}, {"as_of": "2026-11-01"}):
        d["hpc"] = [dict(ligne, **change)]
        assert "Haute Performance" not in texte(plan(d)), change


def test_defaite_analysee_avec_chiffres():
    """A-2 : défaite chiffrée contre la moyenne de la saison."""
    d = donnees()
    for m in d["matchs"]:
        if m["match_id"] == 8002:
            m["home_score"], m["away_score"] = 3, 1
    d["rapports"] = [{"match_id": 8002, "my_team_id": COWS, "result": "D", "my_shots": 4, "opp_shots": 9, "my_lost": 14,
                      "my_attacks": 20},
                     {"match_id": 8001, "my_team_id": COWS, "result": "N", "my_shots": 6, "opp_shots": 6, "my_lost": 10,
                      "my_attacks": 20}]
    assert "défaite 1-3 contre Rival FC le 26/12, tirs 4 contre 9, ballons perdus 70 % (moyenne 50 %)" in \
        texte(plan(d), "Analyse", "Cows")


def test_amical_de_la_semaine_sauf_en_coupe():
    """A-12 adapté : un amical par semaine, bloqué en coupe."""
    assert "amical de la semaine" in texte(plan(), "Composition", "Cows")
    d = donnees()
    next(m for m in d["matchs"] if m["match_id"] == 8003)["competition"] = "coupe"
    assert "amical de la semaine" not in texte(plan(d), "Composition", "Cows")


def test_gymnase_dans_l_ordre_de_l_ecran():
    """u 29/12 : « donne-moi dans le même ordre que l'export » : poste (DEF, FWD, GK, MID) puis nom de famille."""
    d = donnees()
    d["gymnase"] = [{"player_id": j["player_id"], "training_type": "pace", "intensity": 100} for j in d["joueurs"]]
    bloc = section(plan(d)["fiche"], "Gymnase Cows")
    lus = re.findall(r"(?m)^\| (Cow\w+ \d+) \|", bloc)
    attendu = [j["name"] for j in sorted((j for j in d["joueurs"] if j["team_id"] == COWS), key=ts.ordre_ecran)]
    assert lus == attendu and lus[0].startswith("CowDef") and lus[-1].startswith("CowMil"), lus


def test_une_section_de_couleur_par_competition():
    """u 29/12 : ligue en vert, coupe en bleu, amical en jaune, chacune avec ses cases."""
    import fiche_html_teamsoccer as page
    d = donnees()
    d["matchs"].append(dict(next(m for m in d["matchs"] if m["match_id"] == 8003), match_id=8004,
                            match_date=essai.utc(MAINTENANT + dt.timedelta(days=1, hours=3)), competition="coupe"))
    d["matchs"].append(dict(d["matchs"][-1], match_id=8006, cup_id=1446,
                            match_date=essai.utc(MAINTENANT + dt.timedelta(days=2))))
    d["consolations"] = [{"cup_id": 1446}]
    assert "(consolation" in texte(plan(d), "Composition", "Cows")
    h = page.page(plan(d)["fiche"])[0]
    for classe in ("ligue", "coupe", "consolation", "amical"):
        assert f'<h2 class="{classe}">' in h and f'<div class="tw {classe}">' in h, classe


def test_entraineur_monte_avec_l_argent_libre():
    """u 29/12 « comment dépenser mon argent » : le niveau suivant si l'argent libre le paie, jamais sans accord."""
    d = donnees()
    d["entraineur"] = [{"titre": "Chomelix Cows > Entraînement", "niveau": "1"}]
    for c in d["finances"]:
        c["balance"] = 9_000_000
    t = texte(plan(d), "Finances", "Cows")
    assert "monte l'entraîneur du niveau 1 au niveau 3 (4 000 000 $)" in t and "c'est toi qui achètes" in t, t
    d["entraineur"] = []
    assert "entraîneur" not in texte(plan(d), "Finances", "Cows")


def test_amical_a_venir_la_ligne_et_la_fiche_disent_le_meme_onze():
    """29/12 : l'amical du 30/12 annonçait « sort X » alors que la fiche alignait X."""
    d = donnees()
    next(m for m in d["matchs"] if m["match_id"] == 8003)["competition"] = "amical"
    p = plan(d)
    ligne = texte(p, "Composition", "Cows")
    alignes = section(p["fiche"], "Cows – Rival FC")
    assert "(amical)" in ligne, ligne
    sortent = re.search(r"sortent : ([^;]+)", ligne)
    for nom in (sortent.group(1).strip().split(", ") if sortent else []):
        assert f"| {nom}" not in alignes.split("| Banc |")[0], (nom, ligne)


def test_un_joueur_en_vente_ne_s_entraine_plus():
    d = donnees()
    j = next(j for j in d["joueurs"] if j["team_id"] == COWS)
    next(b for b in d["bilan"] if b["player_id"] == j["player_id"])["on_sale"] = True
    d["gymnase"] = [{"player_id": x["player_id"], "training_type": "pace", "intensity": 100} for x in d["joueurs"]]
    assert f"| {j['name']} |" not in section(plan(d)["fiche"], "Gymnase Cows")


def test_un_seul_renfort_de_formation_par_serie_de_defaites():
    """u 29/12 « pour les femmes tu as changé complètement les formations » : 1-4-4-2 perdu → 1-3-5-2, et pas 1-4-5-1 ensuite."""
    d = donnees()
    passes = [dict(next(m for m in d["matchs"] if m["match_id"] == 8003), match_id=i, status="finished", competition="ligue",
                   match_date=essai.utc(MAINTENANT - dt.timedelta(days=j)), venue="domicile", home_score=0, away_score=1)
              for i, j in ((9001, 6), (9002, 4), (9003, 2))]
    d["matchs"] = [m for m in d["matchs"] if m["status"] != "finished" or m["my_team_id"] != COWS] + passes
    base = {"team_id": COWS, "play_style": "neutral", "player_positions": {}, "bench": {}, "tactical_orders": None, "day": "2026-12-28"}
    d["compos"] = [dict(base, match_id=i, formation="1-4-4-2", updated_at=essai.utc(MAINTENANT - dt.timedelta(days=j)))
                   for i, j in ((9001, 6), (9002, 4), (9003, 2))]
    d["compos"].append(dict(base, match_id=8003, formation="1-3-5-2", updated_at=essai.utc(MAINTENANT)))
    fiche = plan(d)["fiche"]
    assert "**1-3-5-2," in section(fiche, "Cows – Rival FC") and "1-4-5-1" not in section(fiche, "Cows – Rival FC")


def test_pas_de_composition_a_plus_de_deux_jours():
    """u 29/12 : « les compos à 1 ou 2 jours maximum, sinon ça fait trop en avance »."""
    d = donnees()
    d["matchs"].append(dict(next(m for m in d["matchs"] if m["match_id"] == 8003), match_id=8007, home_team="Loin FC",
                            away_team="Loin FC", match_date=essai.utc(MAINTENANT + dt.timedelta(days=4))))
    assert "Loin FC" not in "".join(l for l in plan(d)["fiche"].splitlines() if l.startswith("## "))


def test_jeune_qui_depasse_nettement_le_remplacant_on_le_monte():
    """29/12 : Celeste Mehta 80 contre 81 (titulaire) mais 59 au remplaçant : la monter."""
    d = donnees()
    y = dict(next(y for y in d["academie"] if y["team_id"] == COWS), name="Jeune Milieu", position="MID", revealed_count=10,
             verdict="VENDRE", key_skill=80, key_col="dribbling", weakest_starter_key=81, weakest_starter="X")
    d["academie"] = [y]
    remplacant = next(j for j in d["joueurs"] if j["team_id"] == COWS and j["zone"] == "MIL")
    remplacant["dribbling"] = 59
    for j in d["joueurs"]:
        if j["team_id"] == COWS and j["zone"] == "MIL":
            next(b for b in d["bilan"] if b["player_id"] == j["player_id"])["statut"] = (
                "remplaçant" if j is remplacant else "titulaire")
    assert "monte Jeune Milieu" in texte(plan(d), "Académie/Draft", "Cows")


def test_argent_jeunes_et_recrutement_dans_la_fiche():
    """u 29/12 : où dépenser, quels jeunes regarder, qui recruter, comment les consignes sont choisies."""
    d = donnees()
    d["marche"] = [{"listing_id": 1, "market": "masculin", "name": "Recrue Une", "age": 17, "position": "MID", "forme": 96,
                    "asking_price": 800000, "fin": "2026-12-31T05:12:00", "cle": 98}]
    d["academie"] = [dict(y, weakest_starter_key=87) for y in d["academie"]]
    p = plan(d)
    assert "| basique |" in section(p["fiche"], "Argent – Cows")
    assert "Recrue Une" in section(p["fiche"], "Recrutement (marché) – Cows")
    assert "Espoir 18" in section(p["fiche"], "Jeunes les plus prometteurs – Cows")
    assert "aucun jeune à monter ; les plus proches : Espoir 18 (80 contre 87)" in texte(p, "Académie/Draft", "Cows")
    assert section(p["fiche"], "Comment les consignes")


def test_demain_annonce_les_matchs_et_les_routines():
    """u 29/12 : « demain je dois faire quoi ? important dans le que faire »."""
    p = plan()
    t = ts.rendre(p, MAINTENANT)
    t = t.split("## 🗓️ Demain et après")[1].split("## ")[0]
    assert "- **mardi 29/12, " in t and "Export Transferts" in t, t
    assert any("composition avant" in q for _, q in p["demain"]), p["demain"]


def test_transferts_chaque_jour_et_gymnase_le_jeudi():
    """u 29/12 : le marché chaque jour, l'entraînement chaque semaine avant la mise à jour du vendredi."""
    d = donnees()
    hier = essai.utc(MAINTENANT - dt.timedelta(hours=16))
    for c in d["captures"]:
        if c["endpoint"] in ("transfer_listings", "player_training_assignments"):
            c["quand"] = hier
    assert any("chaque jour" in x for x in (e[3] for e in ts.exports(d, MAINTENANT)))
    jeudi = MAINTENANT + dt.timedelta(days=3)
    assert jeudi.weekday() == 3
    assert any("mise à jour du vendredi" in e[3] for e in ts.exports(essai.vues(jeudi - dt.timedelta(days=1)), jeudi))


def test_achat_declare_pas_repropose_et_page_introuvable_pas_redemandee():
    """u 29/12 : « j'ai acheté les 7509 basiques » ; « je ne trouve pas Ladies' Angels »."""
    mardi = MAINTENANT + dt.timedelta(days=1)
    d = essai.vues(mardi)
    for c in d["captures"]:
        if c["endpoint"] == "team_finances":
            c["quand"] = essai.utc(MAINTENANT)
    p = plan(d, mardi, fait="- [29/12] Chomelix Cows : places basiques achetées\n")
    assert "achat déclaré" in texte(p, "Export", "Cows") and "achète" not in texte(p, "Finances", "Cows")
    passe = dict(next(m for m in d["matchs"] if m["match_id"] == 8003), match_id=9101, status="finished", competition="coupe",
                 venue="domicile", home_score=0, away_score=1, match_date=essai.utc(mardi - dt.timedelta(days=2)))
    d["matchs"].append(passe)
    ancien = ts.INTROUVABLES
    try:
        with tempfile.TemporaryDirectory() as tmp:
            ts.INTROUVABLES = Path(tmp) / "x.txt"
            assert ts.matchs_sans_page(d, COWS, mardi)
            ts.INTROUVABLES.write_text(f"{ts.local(passe['match_date']):%d/%m} {ts.adversaire_de(passe)}\n", encoding="utf-8")
            assert not [m for m in ts.matchs_sans_page(d, COWS, mardi) if m["match_id"] == 9101]
    finally:
        ts.INTROUVABLES = ancien


def test_declarations_de_stade_et_d_entraineur():
    """29/12 : « 7509 basiques achetées » prise pour l'achat de joueur ; entraîneur monté reproposé."""
    d = donnees()
    d["entraineur"] = [{"titre": "Chomelix Cows > Entraînement", "niveau": "1"}]
    for c in d["finances"]:
        c["balance"] = 9_000_000
    fait = "- [28/12] Chomelix Cows : 7509 places basiques achetées ; entraîneur monté au niveau 3\n"
    p = plan(d, fait=fait)
    assert "monte l'entraîneur" not in texte(p, "Finances", "Cows")
    assert "l'achat de la semaine est fait" not in texte(p, "Transferts", "Cows"), texte(p, "Transferts", "Cows")


def test_un_appel_team_finances_ne_vaut_pas_releve():
    """29/12 : la page du club recharge team_finances ; seul le relevé en base dit que l'export Finances est fait."""
    d = donnees()
    for f in d["finances"]:
        f["captured_at"] = essai.utc(MAINTENANT - dt.timedelta(days=5))
    assert any(e[2] == "Finances" for e in ts.exports(d, MAINTENANT))


def test_moteur_de_match_au_calendrier():
    """u 29/12 : « rajoute dans le calendrier le match engine »."""
    ancien = ts.AGENDA
    try:
        with tempfile.TemporaryDirectory() as tmp:
            ts.AGENDA = Path(tmp) / "a.txt"
            ts.AGENDA.write_text("2026-12-29 Moteur de match : choisir quoi mesurer\n", encoding="utf-8")
            assert "choisir quoi mesurer" in plan()["rendu"].split("## 🗓️ Demain et après")[1]
            mardi = MAINTENANT + dt.timedelta(days=1)
            assert "choisir quoi mesurer" in texte(plan(essai.vues(mardi), mardi), "Analyse")
            samedi = MAINTENANT + dt.timedelta(days=5)
            assert "bilan de la semaine" in plan(essai.vues(samedi), samedi)["rendu"].split("## 🗓️ Demain et après")[1]
            dimanche = MAINTENANT + dt.timedelta(days=6)
            assert "bilan de la semaine" in texte(plan(essai.vues(dimanche), dimanche), "Analyse")
    finally:
        ts.AGENDA = ancien


def test_centre_de_haute_performance_detaille_dans_la_fiche():
    d = donnees()
    d["hpc"] = [{"team_id": COWS, "total_tsc": 60, "account_tsc": 78, "tsc_needed": 0, "as_of": MAINTENANT.date().isoformat()}]
    d["hpc_paiements"] = [{"team_id": COWS, "semaine": 4, "tsc": 10, "competences": '["passing"]'}]
    bloc = section(plan(d)["fiche"], "Centre de Haute Performance – Cows")
    assert "| 4 | 10 | Passe |" in bloc and "compte : 78 TSC" in bloc, bloc


# ---- Commande et documentation ----------------------------------------------------------------------------------------------

def test_commande_ecrit_le_plan_et_la_fiche():
    """La commande du skill lit la base par la fonction donnée, écrit le que-faire et la fiche, code 0."""
    d = donnees()
    requetes = {sql: nom for nom, sql in ts.REQUETES.items()}
    with tempfile.TemporaryDirectory() as tmp:
        sortie = io.StringIO()
        sortie.reconfigure = lambda **_: None
        with contextlib.redirect_stdout(sortie):
            code = ts.main(["--jour", "2026-12-28", "--heure", "15:00"],
                           executer=lambda sql: (["v"], [(x,) for x in d[requetes[sql]]]), base=Path(tmp))
        assert code == 0 and (Path(tmp) / "que-faire-2026-12-28.md").exists() and (Path(tmp) / "fiche-2026-12-28.md").exists()
        assert "outputs/teamsoccer/fiche-2026-12-28.md" in sortie.getvalue()
        sortie = io.StringIO()
        sortie.reconfigure = lambda **_: None
        with contextlib.redirect_stdout(sortie):
            ts.main(["--exports", "--jour", "2026-12-28", "--heure", "15:00"],
                    executer=lambda sql: (["v"], []), base=Path(tmp))
        assert "Exports à faire" in sortie.getvalue() and "| Effectif" in sortie.getvalue(), sortie.getvalue()


def test_la_documentation_dit_la_meme_chose_que_le_code():
    """u 09/12 « corriger toutes les copies » : le skill lance la commande ; plus d'ancienne règle contraire."""
    skill = (RACINE / ".claude/skills/teamsoccer-aujourdhui/SKILL.md").read_text(encoding="utf-8")
    assert "pipelines/aujourdhui_teamsoccer.py" in skill
    textes = [skill] + [(RACINE / p).read_text(encoding="utf-8") for p in
                        ("docs/fiches/teamsoccer/tactique.md", "docs/fiches/teamsoccer/resume.md",
                         "docs/attentes/jeux/teamsoccer.yaml")]
    for t in textes:
        assert not re.search(r"aucune consigne (en|de) (zone de )?Finition", t, re.I)
        assert "après 19:00" not in t and "le soir (après" not in t


def main() -> int:
    cas = [f for nom, f in globals().items() if nom.startswith("test_")]
    ko = 0
    for f in cas:
        try:
            f()
            print("OK   ", f.__name__)
        except Exception as x:  # noqa: BLE001
            ko += 1
            print("ECHEC", f.__name__, ":", type(x).__name__, str(x)[:700])
    print(f"{len(cas) - ko}/{len(cas)}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

"""Que faire Team Soccer : un cas par règle, sans base (données de jeu_essai/teamsoccer.py).

  python -I pipelines/test_aujourdhui_teamsoccer.py   (code 1 si un cas se trompe)

Chaque fonction cite la règle qu'elle garde (R-, A- = docs/attentes/attentes.md ; « u JJ/MM » = docs/regles-utilisateur.md ou
consigne Team Soccer). Une remarque de l'utilisateur sur Team Soccer = un cas ajouté ici dans le même commit.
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
from zoneinfo import ZoneInfo

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ICI / "jeu_essai"))
import aujourdhui_teamsoccer as ts  # noqa: E402
import forme  # noqa: E402
import teamsoccer as essai  # noqa: E402

PARIS = ZoneInfo("Europe/Paris")
# ni le calendrier ni les registres réels : les cas qui en ont besoin écrivent les leurs
ts.AGENDA = ts.REGISTRES = Path(tempfile.gettempdir()) / "teamsoccer-aucun"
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


def stade_plein(d, team=COWS):
    for s in d["stade"]:
        if s["team_id"] == team:
            s.update(seats=20000, room_left=0)
    return d


def cible(team=COWS, **autres):
    c = {"team_id": team, "zone": "DEF", "listing_id": 1, "name": "Cible Une", "age": 19, "key_skill": 99, "forme": 100,
         "weakest_starter": "CowDef4", "weakest_starter_key": 87, "gain_key": 12, "asking_price": 200000, "bids": 0,
         "deadline_paris": "2026-12-30T21:15:00", "seen_at": essai.utc(MAINTENANT - dt.timedelta(hours=1))}
    c.update(autres)
    return c


def test_chomelix_puis_ben_ahmed():
    """u 31/12 : « d'abord toutes les actions Chomelix Cows et ensuite toutes les actions Ben Ahmed »."""
    d = donnees()
    for endpoint in ("players", "youth_academies"):
        capture(d, endpoint, None, COWS)
    p = plan(d)
    a_faire = (p["fiche"] or "").split("## À faire")[-1].split("\n## ")[0]
    for bloc in (p["rendu"], a_faire, ts.rendre(p, MAINTENANT, None, exports_seuls=True)):
        for partie in re.split(r"(?m)^### ", bloc):
            if partie.startswith("Ensuite"):
                continue
            clubs = ["Donkey" in l for l in partie.splitlines() if ("Cows" in l) != ("Donkey" in l) and l.startswith(("|", "- "))]
            assert clubs == sorted(clubs), partie
            assert not any("Cows" in l and "Donkey" in l for l in partie.splitlines() if l.startswith("| **")), partie


def test_rappel_du_match_suivant_la_veille_seulement():
    """u 31/12 : « pour US Orléans avant le 02 on a largement le temps » : pas de « remplis aussi » plus tôt que la veille."""
    p = plan()
    for a in actions(p, "Composition"):
        if "remplis aussi" in a:
            jour, mois = map(int, re.search(r"avant le (\d\d)/(\d\d)", a).groups())
            assert (dt.date(2026, mois, jour) - MAINTENANT.date()).days <= 1, a


def test_achat_declare_a_l_heure_seule_est_retire_de_l_argent():
    """u 01/01 : « j'ai acheté les places » : la ligne « [09:50] » du registre, après le relevé, retire la dépense."""
    releve = dt.datetime(2027, 1, 1, 9, 48, tzinfo=PARIS)
    jour = releve.date()
    assert ts.apres_releve(jour, "- [09:50] stade : 5 304 places debout achetées, donkey", releve)
    assert ts.apres_releve(jour, "- [01/01 09:50] stade : 5 304 places debout achetées, donkey", releve)
    assert not ts.apres_releve(jour, "- [09:40] stade : 5 304 places debout achetées, donkey", releve)


# ---- Format et socle --------------------------------------------------------------------------------------------------------

def test_format_accepte_par_le_controle_commun():
    """R-3, R-12 : le plan et la fiche passent forme.py (le même contrôle que les autres jeux)."""
    p = plan()
    assert forme.fautes_de(p["rendu"], "teamsoccer") == [], forme.fautes_de(p["rendu"], "teamsoccer")
    assert forme.fautes_de(p["fiche"], "teamsoccer") == [], forme.fautes_de(p["fiche"], "teamsoccer")


def test_les_deux_clubs_toujours():
    """T1, R-3 : un seul tableau, les deux clubs ; chaque domaine a sa ligne pour chacun (u 15/12)."""
    p = plan()
    assert p["rendu"].count("| Sujet | Action |") == 1 and "|---|---|---|" not in p["rendu"]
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
        t = p["rendu"].split("### Ensuite")[0] + (p["fiche"] or "")  # u 29/12 : la partie « Demain » est demandée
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
    assert not re.search("consignes? à changer", texte(p, "Composition", "Cows"))
    assert "🔁" not in section(p["fiche"], "Cows – Rival").split("| Banc |")[0]
    ordres[1]["zones"]["finalizacion"] = ["despejar"]
    p = plan(d)
    assert "1 consigne à changer" in texte(p, "Composition", "Cows")
    assert section(p["fiche"], "Cows – Rival").split("| Banc |")[0].count("🔁") == 1


def test_fiche_porte_toutes_les_actions():
    """u 28/12 : la fiche seule suffit : chaque action du plan y est, club par club ; u 30/12 « répétitif » : les « rien » n'y sont pas."""
    p = plan()
    bloc = section(p["fiche"], "À faire")
    assert all(a.replace("|", "/") in bloc for a in actions(p) if " : rien" not in a), bloc
    assert " : rien" not in bloc and any(" : rien" in a for a in actions(p)), bloc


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
        ["Exporte Transferts, Chomelix Cows : le marché se regarde chaque jour"]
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
    assert ts.effectif_perime(d, COWS, MAINTENANT) == "Rival FC joué le 26/12 : blessés et forme"
    d = donnees()
    d["matchs"] = []
    capture(d, "players", dt.datetime(2026, 12, 24, 12, 0, tzinfo=PARIS), team=COWS)
    assert "vendredi" in ts.effectif_perime(d, COWS, MAINTENANT)


def test_effectif_perime_arrete_ce_club_seulement():
    """u 30/11 : « il doit s'arrêter à la liste d'exports » — pas de décision sur un effectif périmé ; l'autre club continue."""
    d = donnees()
    capture(d, "players", None, team=COWS)
    p = plan(d)
    assert "Exporte Effectif, Chomelix Cows : jamais reçu" in texte(p, "Export")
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
    for club in ("Chomelix Cows", "Ben Ahmed Donkey"):   # u 31/12 : une ligne par club
        assert f"Exporte Effectif, {club}" in t, club
    assert forme.fautes_de(p["rendu"], "teamsoccer") == []


def test_page_de_match_manquante_nommee():
    """u 15/12 : une page manquante est dite avec le match et à quoi elle sert."""
    d = donnees()
    d["detailles"] = [x for x in d["detailles"] if x["match_id"] != 8002]
    for m in d["matchs"]:
        if m["match_id"] == 8002:
            m["home_score"], m["away_score"] = 3, 1  # Cows à l'extérieur : défaite
    assert "Exporte Page du match, Chomelix Cows : Rival FC (26/12)" in texte(plan(d), "Export")


def pages_demandees(p):
    return [a for a in actions(p, "Export") if "du match" in a or "de match" in a]


def test_une_page_par_match_joue_cinq_par_jour():
    """u 29/12 « code l'étude du moteur » : chaque match joué, victoires et amicaux compris, du plus récent au plus ancien, une ligne
    par club, 5 par jour en tout ; un match des 2 derniers jours passe toujours. Remplace « seule une défaite s'analyse » (04/12)."""
    d = donnees()
    d["detailles"] = []
    p = plan(d)
    assert pages_demandees(p) == [
        "Exporte Pages de match, Chomelix Cows : Rival FC (26/12), Rival FC (23/12)",
        "Exporte Pages de match, Ben Ahmed Donkey : BOT (26/12), BOT (24/12)"], pages_demandees(p)
    assert all(x == ts.IMPORTANT for x, c, a in p["lignes"] if a in pages_demandees(p))
    modele = next(m for m in d["matchs"] if m["match_id"] == 8001)
    d["matchs"] += [dict(modele, match_id=7000 + i, competition="amical", away_team=f"Ancien {i}",
                         match_date=essai.utc(MAINTENANT - dt.timedelta(days=10 + i))) for i in range(9)]
    t = pages_demandees(plan(d))
    assert len(t) == 2 and "Ancien 0 (18/12)" in t[0] and "Ancien 1" not in t[0] and "encore 8 les jours suivants" in t[0], t
    d["detailles"] = [{"match_id": i, "quand": essai.utc(MAINTENANT)} for i in (8001, 8002, 9001, 9002, 7000)]
    assert pages_demandees(plan(d)) == [], "cinq pages reçues aujourd'hui : rien de plus"
    d["matchs"].append(dict(modele, match_id=8100, away_team="Tout Frais", match_date=essai.utc(MAINTENANT - dt.timedelta(hours=9))))
    capture(d, "players", MAINTENANT)
    assert "Tout Frais (28/12)" in pages_demandees(plan(d))[0]


def test_match_joue_que_la_base_ne_sait_pas_encore_fini():
    """u 30/12 : « un match a été joué, tu devrais savoir lequel, ça aurait dû être SO Marseille » : l'heure du match suffit."""
    d = donnees()
    modele = next(m for m in d["matchs"] if m["match_id"] == 8001)
    hier = dict(modele, match_id=8200, status="scheduled", home_score=None, away_score=None, away_team="SO Marseille")
    d["matchs"].append(dict(hier, match_date=essai.utc(MAINTENANT - dt.timedelta(hours=10))))
    assert pages_demandees(plan(d))[0].startswith("Exporte Page du match, Chomelix Cows : SO Marseille (28/12)"), pages_demandees(plan(d))
    d["matchs"][-1]["match_date"] = essai.utc(MAINTENANT - dt.timedelta(hours=1))
    assert not any("SO Marseille" in a for a in pages_demandees(plan(d))), "match en cours"
    d["matchs"][-1].update(status="cancelled", match_date=essai.utc(MAINTENANT - dt.timedelta(hours=10)))
    assert not any("SO Marseille" in a for a in pages_demandees(plan(d))), "match annulé"


def test_page_recue_deux_jours_sans_deroule_n_est_plus_demandee():
    """Une page exportée deux jours de suite sans déroulé ne le donnera pas : plus de demande, le rapport d'étude le dit."""
    d = donnees()
    d["detailles"] = [x for x in d["detailles"] if x["match_id"] != 8002]
    d["pages"] = [{"match_id": 8002, "quand": essai.utc(MAINTENANT - dt.timedelta(days=j))} for j in (3, 0)]  # l'une d'avant le match
    assert "Rival FC (26/12)" in texte(plan(d), "Export")
    d["pages"].append({"match_id": 8002, "quand": essai.utc(MAINTENANT - dt.timedelta(days=1))})
    p = plan(d)
    assert pages_demandees(p) == [] and ts.compte_pages(d, MAINTENANT)["illisibles"] == 1


def test_lecture_en_echec_aucune_decision():
    """R-9 : une lecture en échec = aucune décision sur des données partielles."""
    p = plan(erreurs={"matchs": "délai"})
    assert p["fiche"] is None and len(p["lignes"]) == 1 and "relance" in p["lignes"][0][2]


# ---- Registre ---------------------------------------------------------------------------------------------------------------

def test_jamais_redemander_ce_qui_est_fait():
    """R-7 : composition, révélation, gymnase, achat et export déclarés au registre du jour ne ressortent pas."""
    d = stade_plein(donnees())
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


def declaration(relevé, fait, change=True, maintenant=MAINTENANT, match_id=8003):
    """Plan des Cows : composition de la fiche enregistrée dans le jeu (un joueur blessé ensuite si `change`), relevée à `relevé`."""
    d = donnees()
    ids = {j["name"]: j["player_id"] for j in d["joueurs"]}
    d["compos"].append({"team_id": COWS, "match_id": match_id, "formation": "1-4-4-2", "play_style": "neutral",
                        "player_positions": {r["Empl."]: ids[r["Joueur"]] for r in compo(plan(), "Cows")}, "bench": {"changes": []},
                        "tactical_orders": None, "updated_at": essai.utc(relevé), "day": relevé.date().isoformat()})
    capture(d, "match_lineups", relevé, team=COWS)
    if change:
        joueur(d, "CowDef1 103")["injury_days"] = 3
    return plan(d, maintenant, fait)


def test_composition_declaree_saisie_dit_ce_que_la_fiche_demande_encore():
    """u 30/12 : « si je te dis saisie tu me crois donc enlève-moi toutes ces vérifications »."""
    fait = "- [28/12 11:00] chomelix cows : composition saisie\n"
    for q in (declaration(MAINTENANT - dt.timedelta(hours=1), fait), declaration(MAINTENANT - dt.timedelta(hours=6), fait),
              plan(donnees(), fait=fait)):
        t = texte(q, "Composition", "Cows")
        assert "rien — composition contre Rival FC déjà saisie" in t and "à vérifier" not in t and "montre encore" not in t, t
        assert "Exporte Composition" not in texte(q), texte(q)
        s = section(q["fiche"], "Cows – Rival FC")
        assert "Tu l'as saisie" in s and "🔁" not in s, s
        assert forme.fautes_de(q["rendu"], "teamsoccer") == [], forme.fautes_de(q["rendu"], "teamsoccer")


def test_heure_de_la_declaration_lue_dans_le_registre():
    """Sans heure sur sa ligne, une déclaration est au moins aussi tardive que la dernière heure écrite avant elle."""
    d, soir = donnees(), MAINTENANT.replace(hour=22)
    for fait, attendu in (("- [28/12] cows : composition saisie", "00:00"), ("- fiche remplie (11:55)\n- cows : composition saisie", "11:55"),
                          ("- [12:00 utc] composition saisie, avant 17:30", "13:00"), ("- [28/12 14:49] cows : composition saisie", "14:49")):
        assert f"{ts.saisie_declaree(d, COWS, soir, fait):%d/%m %H:%M}" == f"28/12 {attendu}", fait
    assert ts.saisie_declaree(d, COWS, soir, "- donkey : composition saisie") is None
    next(m for m in d["matchs"] if m["match_id"] == 8002)["match_date"] = essai.utc(MAINTENANT)  # joué à 15:00
    assert ts.saisie_declaree(d, COWS, soir, "- [28/12 11:00] cows : composition saisie") is None, "elle valait pour le match de 15:00"
    assert ts.saisie_declaree(d, COWS, soir, "- [28/12 16:00] cows : composition saisie") is not None


def test_composition_declaree_la_veille_compte_encore():
    """Saisie le 28 pour le match du 29 : le plan du 29 à 00:16 ne la redemande pas comme neuve ; un match joué depuis l'efface."""
    nuit = dt.datetime(2026, 12, 29, 0, 16, tzinfo=PARIS)
    ancien = ts.REGISTRES
    try:
        with tempfile.TemporaryDirectory() as tmp:
            ts.REGISTRES = Path(tmp)
            (Path(tmp) / "fait-2026-12-28.md").write_text("- Chomelix Cows : composition saisie\n", encoding="utf-8")
            p = declaration(MAINTENANT - dt.timedelta(days=1), "", maintenant=nuit)
            assert "déjà saisie" in texte(p, "Composition", "Cows"), texte(p, "Composition", "Cows")
            d = donnees()
            next(m for m in d["matchs"] if m["match_id"] == 8002)["match_date"] = essai.utc(MAINTENANT + dt.timedelta(hours=3))
            assert ts.saisie_declaree(d, COWS, nuit, "") is None
    finally:
        ts.REGISTRES = ancien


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
    d = stade_plein(donnees())
    d["cibles"] = [cible(asking_price=200000), cible(name="Trop Chère", listing_id=2, asking_price=900000, gain_key=13)]
    t = texte(plan(d), "Transferts", "Cows")
    assert "enchéris sur Cible Une" in t and "99 contre 87 pour CowDef4" in t and "maximum 256 000 $" in t, t
    assert "c'est toi qui mises" in t and "revente bloquée 7 semaines" in t and "Trop Chère" not in t


def test_aucune_cible_raison_chiffree():
    """A-4 : sans achat, la raison chiffrée."""
    d = stade_plein(donnees())
    d["cibles"] = [cible(asking_price=900000)]
    t = texte(plan(d), "Transferts", "Cows")
    assert "rien — marché du 28/12 14:00 regardé, un seul joueur meilleur que nos titulaires, trop cher" in t and "750 000 $" in t, t


def test_un_achat_par_semaine_et_effectif_plein():
    """Règle du jeu : 1 achat par semaine ; 24 joueurs au plus."""
    d = stade_plein(donnees())
    d["cibles"] = [cible()]
    next(f for f in d["finances"] if f["team_id"] == COWS)["new_signings"] = 90000
    assert "achat de la semaine est fait" in texte(plan(d), "Transferts", "Cows")
    d = stade_plein(donnees())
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


def surplus(d):
    """CowDef4 à 6 hors des titulaires : les deux meilleurs restent sur le banc, CowDef6 (25 ans) est en trop."""
    for b in d["bilan"]:
        if b["player_id"] in (106, 107, 108):
            b["statut"] = "surplus"
    return d


def test_vente_seulement_en_surnombre_et_avec_accord():
    """A-4, u 30/12 « j'ai besoin d'argent pour le stade, donc vendre » : un joueur en surnombre de 24 ans et plus, jamais un titulaire ni un
    remplaçant du banc, jamais sous 18 joueurs, jamais sans accord ; ce qu'il manque pour l'étape et ce que la vente paie."""
    t = texte(plan(surplus(donnees())), "Transferts", "Cows")
    assert "il manque 1 500 000 $ pour 10 000 places basiques ; vends à la banque CowDef6 108 (25 ans, 100 108 $), en surnombre : " \
           "100 108 $, soit 667 places — seulement avec ton accord" in t, t
    assert "vends" not in texte(plan(donnees()), "Transferts")                       # personne en trop
    assert "vends" not in texte(plan(stade_plein(surplus(donnees()))), "Transferts")  # rien à payer
    d = surplus(donnees())
    d["joueurs"] = [j for j in d["joueurs"] if j["team_id"] != COWS or j["player_id"] > 102]
    assert "vends" not in texte(plan(d), "Transferts", "Cows")


def test_joueur_declare_vendu_ou_garde():
    """R-7, 30/12 (Suki Ibe) : un joueur vendu disparaît du plan et de la fiche jusqu'à l'export suivant ; un joueur gardé n'est plus proposé."""
    d = surplus(donnees())
    p = plan(d, fait="- Chomelix Cows : CowDef6 108 vendu à la banque\n")
    assert "CowDef6" not in p["fiche"] + p["rendu"] and "19 joueurs" in " ".join(p["notes"]), p["notes"]
    p = plan(surplus(donnees()), fait="- CowDef6 108 : gardé, pas vendu\n")
    assert "vends" not in texte(p, "Transferts", "Cows") and "20 joueurs" in p["notes"][0], p["notes"]
    ancien = ts.REGISTRES
    try:
        with tempfile.TemporaryDirectory() as tmp:
            ts.REGISTRES = Path(tmp)
            (Path(tmp) / "fait-2026-12-28.md").write_text("- Chomelix Cows : CowDef6 108 vendu\n", encoding="utf-8")
            mardi, d = MAINTENANT + dt.timedelta(days=1), surplus(donnees())
            assert "CowDef6" not in (plan(d, mardi)["fiche"] or ""), "vendu hier, effectif exporté avant"
            assert "20 joueurs" in plan(surplus(essai.vues(mardi)), mardi)["notes"][0]  # l'export d'après la vente reprend la main
    finally:
        ts.REGISTRES = ancien


def test_solde_negatif_aucun_achat():
    """Règle du jeu : solde négatif = ni achat ni stade."""
    d = donnees()
    d["cibles"] = [cible()]
    next(f for f in d["finances"] if f["team_id"] == COWS)["balance"] = -5000
    p = plan(d)
    assert "aucun achat possible" in texte(p, "Transferts", "Cows")
    assert any(x == ts.URGENT and "solde est négatif" in a for x, _, a in p["lignes"])


def test_argent_libre_va_au_stade_rentable():
    """u 30/12 « le stade faut le monter, pas de réflexion » : tout l'argent libre va aux places, quel que soit le remboursement ; pas de
    joueur acheté avant ; stade plein = plus rien à dire."""
    p = plan()
    t = texte(p, "Finances", "Cows")
    assert "achète des places de stade, 5 000 places basiques (750 000 $) — c'est toi qui achètes" in t, t
    assert "prochaine étape : 10 000 places basiques (1 500 000 $), il manque 1 500 000 $" in t and "rembours" not in p["rendu"] + p["fiche"], t
    d = donnees()
    for s in d["stade"]:
        s["home_matches_to_repay"] = 60.0
    assert "achète des places de stade, 5 000 places basiques" in texte(plan(d), "Finances", "Cows")
    # un petit reste ne fait pas un achat par jour, sauf pour finir le stade
    next(f for f in d["finances"] if f["team_id"] == COWS)["balance"] = 250000 + 150 * 900
    assert "achète" not in texte(plan(d), "Finances", "Cows")
    for s in d["stade"]:
        s["room_left"] = 800
    assert "achète des places de stade, 800 places basiques (120 000 $)" in texte(plan(d), "Finances", "Cows"), texte(plan(d), "Finances", "Cows")
    assert "achète" not in texte(plan(stade_plein(donnees())), "Finances", "Cows")
    d["stade"] = []
    assert "en attente de l'export Stade" in texte(plan(d), "Finances", "Cows")


def test_argent_de_la_cible_n_est_pas_depense_deux_fois():
    """L'argent va d'abord au stade : aucun joueur proposé avec le même argent."""
    d = donnees()
    d["cibles"] = [cible(asking_price=200000)]
    p = plan(d)
    assert "achète des places" in texte(p, "Finances", "Cows") and "tout l'argent va au stade" in texte(p, "Transferts", "Cows")
    assert "enchéris" not in texte(p)


def test_types_de_places_dans_l_ordre():
    """Le plus vite remboursé d'abord, un reste de quelques places à la fin ; la fiche dit la suite."""
    d = donnees()
    d["stade"] = [{"team_id": COWS, "seat_type": n, "seats": 100, "room_left": r, "price": p_, "home_matches_to_repay": m}
                  for n, r, p_, m in (("basique", 1, 150, 12.0), ("debout", 6000, 80, 13.0), ("couverte", 5000, 300, 14.0), ("VIP", 0, 1500, 25.0))]
    e = ts.etape_du_club(dict(d, niveaux={}), COWS)
    assert e["achat"] == [(6000, "debout", 80.0), (900, "couverte", 300.0)], e  # 750 000 $ : 480 000 $, puis 900 places à 300 $
    assert (e["etape"], e["ensuite"], e["manque"]) == ("4 100 places couvertes", [(1, "basique", 150.0)], 1230000), e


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
    assert "rien — 20 réglages vérifiés" in texte(p, "Entraînement", "Cows")
    bloc = section(p["fiche"], "Gymnase Cows")   # 30/12 « onglets … entraînement » : la partie existe, sans tableau
    assert "Rien — 20 réglages vérifiés, tous bons." in bloc and "|" not in bloc, bloc
    d["gymnase"][0]["intensity"] = 100
    p = plan(d)
    assert "change 1 réglage au Gymnase" in texte(p, "Entraînement", "Cows")
    bloc = section(p["fiche"], "Gymnase Cows")
    assert "| CowGardien1 101 | Contrôle 100 % | Contrôle 70 % 🔁 |" in bloc and bloc.count("\n| Cow") == 1, bloc


def jeune(d, prenom, team=COWS):
    return next(y for y in d["academie"] if y["team_id"] == team and y["name"].startswith(prenom))


def reveler(d, y, n, stamina=None, **autres):
    """`n` compétences révélées, celle du poste et l'Endurance comprises dès 2."""
    y.update(revealed_count=n, **autres)
    r = next(r for r in d["revelees"] if r["youth_id"] == y["youth_id"])
    r.update(competences=["defense", "stamina", "ball_control", "heading", "passing", "pace", "dribbling", "crosses", "finishing", "goalkeeper"][:n],
             stamina=stamina if n >= 2 else None)


def test_academie_une_revelation_par_club_et_jeune_complet():
    """Règle du jeu (04/11) : une révélation par jour et par club. u 30/12 « finir tous les relevés, les promouvoir ou virer » : le jeune à
    qui il manque le moins de compétences, même moyen, et la ligne dit pourquoi lui."""
    d = donnees()
    revele = lambda p: [a for a in actions(p, "Académie/Draft", "Cows") if "révèle" in a]  # noqa: E731
    assert revele(plan(d)) == ["Cows : révèle Endurance chez Faible 18 (17 ans, 4/10) : il ne lui manque que 6 compétences"], revele(plan(d))
    reveler(d, jeune(d, "Espoir"), 9, stamina=60)
    p = plan(d)
    assert revele(p) == ["Cows : révèle Gardien chez Espoir 18 (15 ans, 9/10) : il ne lui manque qu'une compétence"], revele(p)
    bloc = section(p["fiche"], "Jeunes – Cows")
    lignes = [l for l in bloc.splitlines() if l.startswith("| ") and "/10" in l]
    assert [l.split(" | ")[0] for l in lignes] == ["| Espoir 18", "| Faible 18", "| Cache 18"], lignes
    assert "révéler Gardien 🔁" in lignes[0] and sum("🔁" in l for l in lignes) == 1 and "| ⬜ | ⬜ | à finir, 8 à révéler |" in lignes[2], lignes
    # 0/10 : seulement quand tous les autres sont finis (Adrien Leroy, 30/12)
    for y, n in ((jeune(d, "Espoir"), 10), (jeune(d, "Faible"), 10), (jeune(d, "Cache"), 0)):
        reveler(d, y, n, stamina=60, key_skill=30 if n else None)
    p = plan(d)
    assert revele(p) == ["Cows : révèle Défense chez Cache 18 (16 ans, 0/10) : tous les jeunes commencés sont finis"], revele(p)
    assert "Pas encore commencés : Cache 18." in section(p["fiche"], "Jeunes – Cows")
    assert revele(plan(d, fait="- Cows : compétence révélée\n")) == []


def test_chaque_jeune_complet_a_son_verdict():
    """u 30/12 : « on peut vendre des pros s'il n'y a plus de places et que les jeunes sont meilleurs après »."""
    def verdict(cle_, fait="", pro=None, effectif=20, **autres):
        d = donnees()
        for b in d["bilan"]:
            if b["player_id"] in (107, 108):
                b["statut"] = "remplaçant"
        joueur(d, "CowDef6 108").update(pro or {})
        d["joueurs"] += [essai.joueur(900 + i, COWS, "Plein", "ATT", 90) for i in range(effectif - 20)]
        reveler(d, jeune(d, "Espoir"), 10, stamina=60, key_skill=cle_, **autres)
        p = plan(d, fait=fait)
        return p, texte(p, "Académie/Draft", "Cows")
    # CowDef6 : 79 à 25 ans, progresse encore ; à 30 ans il ne progresse plus
    _, t = verdict(72)
    assert "laisse partir Espoir 18 (Défense 72, environ 99 dans une saison ; CowDef6 108, 25 ans : 79, environ 100)" in t \
        and "seulement avec ton accord" in t and "fais monter" not in t, t
    p, t = verdict(60, pro={"age": 30})
    assert "fais monter Espoir 18 dans l'effectif (Défense 60, environ 87 dans une saison ; CowDef6 108, 30 ans : 79) ; il reste 4 places" in t, t
    assert "faire monter 🔁" in section(p["fiche"], "Jeunes – Cows")
    _, t = verdict(60, pro={"age": 30}, effectif=24)
    assert "effectif plein, vends d'abord CowDef6 108 (100 108 $) — seulement avec ton accord" in t, t


def test_endurance_trop_basse_ni_entrainement_ni_revelation():
    """u 30/12 : « que si endurance pourrie on les vire ??? fais une étude » : non, l'Endurance se remonte ; ni vente ni départ."""
    d = donnees()
    reveler(d, jeune(d, "Espoir"), 9, stamina=25)
    p = plan(d)
    t = texte(p, "Académie/Draft", "Cows")
    assert "chez Espoir" in t and "laisse partir" not in t and "trop basse" not in t, t
    d = donnees()
    d["gymnase"] = [{"player_id": x["player_id"], "training_type": "pace", "intensity": 100} for x in d["joueurs"]]
    joueur(d, "CowMil1 109").update(stamina=25, age=17)
    p = plan(d)
    assert "vends CowMil1" not in texte(p) and "trop basse" not in texte(p) + p["fiche"], texte(p)
    assert "| CowMil1 109 | Vitesse 100 % | Endurance 70 % 🔁 |" in section(p["fiche"], "Gymnase Cows"), section(p["fiche"], "Gymnase Cows")
    s = section(p["fiche"], "Jeunes – Cows")
    assert "Endurance à 30 ou moins : CowMil1 109 (25)" in s and "Aucune vente pour ça" in s and "À vendre" not in s, s


def test_haute_performance_seulement_avec_des_tsc_et_avec_accord():
    """Le minimum de 50 TSC, puis (u 30/12 « on doit vraiment le faire ») le nombre visé chez un seul club ; jamais sans accord."""
    d = donnees()
    ligne = {"team_id": COWS, "total_tsc": 20, "account_tsc": 100, "tsc_needed": 30, "as_of": MAINTENANT.date().isoformat()}
    d["hpc"] = [ligne]
    t = texte(plan(d), "Finances", "Cows")
    assert "Centre de Haute Performance, verse 50 TSC lundi 28/12 : 20 versés sur 50, 100 sur le compte — seulement avec ton accord" in t, t
    d["hpc"] = [dict(ligne, total_tsc=60, tsc_needed=0)]
    assert "Haute Performance" not in texte(plan(d))
    for change in ({"account_tsc": 0}, {"as_of": "2026-11-01"}):
        d["hpc"] = [dict(ligne, **change)]
        assert "Haute Performance" not in texte(plan(d)), change


def donnees_hpc(maintenant=MAINTENANT):
    """Le compte du 30/12 : 78 TSC, 60 versés chez les Cows, 75 chez les Donkey."""
    d = essai.vues(maintenant)
    commun = {"account_tsc": 78, "tsc_needed": 0, "as_of": maintenant.date().isoformat()}
    d["hpc"] = [dict(commun, team_id=COWS, total_tsc=60), dict(commun, team_id=DONKEY, total_tsc=75)]
    d["hpc_paiements"] = [{"team_id": COWS, "semaine": 4, "tsc": 10, "competences": '["passing"]'}]
    return d


def test_vente_declaree_paie_les_places():
    """30/12 « je vends shimizu, action liée à cette vente ? » : le prix banque s'ajoute au disponible tant que Finances n'est pas réexporté,
    et l'achat de places est dit ; un joueur déjà sorti de l'effectif compte aussi ; une vente d'avant le relevé n'est pas comptée."""
    mardi = MAINTENANT + dt.timedelta(days=1)      # relevé Finances du lundi, ventes déclarées le mardi
    parti = {"team_id": COWS, "player_id": 999999, "name": "Parti Depuis", "value": 150000}
    d = donnees()
    j = next(x for x in d["joueurs"] if x["team_id"] == COWS)
    d["anciens"] = [parti]
    fait = f"- [29/12] Chomelix Cows : {j['name']} vendu\n- [29/12] Chomelix Cows : Parti Depuis vendu\n"
    ts.appliquer_registre(d, ts.registre_recent(mardi, fait), mardi)
    libre = 750000 + j["value"] + 150000
    assert ts.capacite(d, COWS)[1] == libre, (ts.capacite(d, COWS), d["ventes"])
    ligne = ts.finances(d, COWS, "Cows", mardi, ts.etape_du_club(d, COWS))[-1][2]
    assert f"achète des places de stade, {ts.nombre(int(libre // 150))} places basiques" in ligne, ligne
    d = donnees()
    d["anciens"] = [parti]
    for f in d["finances"]:
        f["day"], f["captured_at"] = mardi.date().isoformat(), mardi.isoformat()
    d["captures"] = [dict(c, quand=mardi.isoformat()) if c["endpoint"] == "team_finances" else c for c in d["captures"]]
    ts.appliquer_registre(d, ts.registre_recent(mardi, "- [29/12] Chomelix Cows : Parti Depuis vendu\n"), mardi)
    assert ts.capacite(d, COWS)[1] == 750000, ts.capacite(d, COWS)


def test_places_declarees_malgre_un_export_sans_detail():
    """30/12 « je peux acheter que 1 place basique » : un export du stade sans le détail des places n'efface pas l'achat déclaré après les places lues."""
    d = donnees()
    s = next(s for s in d["stade"] if s["team_id"] == COWS)
    s.update(seats=12490, room_left=7510, day="2026-12-26")   # les places viennent du 26/12 ; la capture « stadiums » est du 28/12, sans détail
    ligne = [(dt.date(2026, 12, 27), "- [27/12] chomelix cows : 7509 places basiques achetées")]
    ts.appliquer_registre(d, ligne, MAINTENANT)
    s = next(s for s in d["stade"] if s["team_id"] == COWS)
    assert (s["seats"], s["room_left"]) == (19999, 1), s
    s.update(seats=19999, room_left=1, day="2026-12-28")      # places relues après l'achat : pas comptées deux fois
    ts.appliquer_registre(d, ligne, MAINTENANT)
    assert next(s for s in d["stade"] if s["team_id"] == COWS)["room_left"] == 1


def test_le_solde_exporte_apres_le_releve_fait_foi():
    """30/12 « tu as fait nawak » : un export qui ne donne que la caisse, plus récent que le relevé détaillé, donne le solde ; les ventes et
    achats déclarés avant lui y sont déjà."""
    d = donnees()
    mardi = MAINTENANT + dt.timedelta(days=1)
    j = next(x for x in d["joueurs"] if x["team_id"] == COWS)
    d["caisse"] = [{"team_id": COWS, "balance": 1_120_796, "captured_at": mardi.isoformat()}]
    d["captures"] = [dict(c, quand=mardi.isoformat()) if c["endpoint"] == "team_finances" else c for c in d["captures"]]
    ts.appliquer_registre(d, ts.registre_recent(mardi, f"- [29/12] Chomelix Cows : {j['name']} vendu\n"), mardi)
    solde, capacite, charges, _ = ts.capacite(d, COWS)
    assert (solde, capacite) == (1_120_796, 1_120_796 - ts.RESERVE_SEMAINES * charges), (solde, capacite, charges)


def test_un_achat_declare_apres_la_caisse_du_jour_est_paye():
    """30/12 « j'ai acheté les 11861 places » : déclaré après la caisse exportée le même jour, l'argent est déjà dépensé ; on ne le repropose pas."""
    mardi = MAINTENANT + dt.timedelta(days=1)                               # 29/12 15:00, heure de la caisse
    for heure, paye in (("16:58", 150_000), ("14:55", 150_000), ("14:00", 0)):   # 14:55 : la page lue juste avant le clic ne montre pas l'achat
        d = donnees()
        d["caisse"] = [{"team_id": COWS, "balance": 1_120_796, "captured_at": mardi.isoformat()}]
        d["captures"] = [dict(c, quand=mardi.isoformat()) if c["endpoint"] == "team_finances" else c for c in d["captures"]]
        ts.appliquer_registre(d, ts.registre_recent(mardi, f"- [29/12 {heure}] Chomelix Cows : 1000 places basiques achetées\n"), mardi)
        _, capacite, charges, _ = ts.capacite(d, COWS)
        assert capacite == 1_120_796 - ts.RESERVE_SEMAINES * charges - paye, (heure, capacite)


def test_les_analyses_se_lancent_toutes_seules():
    """30/12 « analyse, lance-les tout seuls » : la commande demande l'analyse d'un match de ligue dont la page est lue ; écrite, elle est dans la fiche."""
    d = donnees()
    d["rapports"] = [{"match_id": i, "my_team_id": COWS, "result": "W", "my_shots": 8, "opp_shots": 4, "my_lost": 5, "my_attacks": 10}
                     for i in (8001, 8002)]
    assert [m["match_id"] for m in plan(d)["a_analyser"]] == [8002]          # le dernier seulement, pas les anciens
    p = ts.construire(d, MAINTENANT, analyses={"8002": ["Tirer plus tôt : 8 tirs contre 4"]})
    assert p["a_analyser"] == [] and "Tirer plus tôt : 8 tirs contre 4" in section(p["fiche"], "Analyse – Cows"), p["a_analyser"]
    for m in d["matchs"]:
        m["competition"] = "amical"
    assert plan(d)["a_analyser"] == []
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "analyses").mkdir()
        (Path(tmp) / "analyses" / "match-8002.md").write_text("# x\n\n## À retenir\n- a\n- b\n\n## Détail\n- c\n", encoding="utf-8")
        assert ts.lire_analyses(tmp) == {"8002": ["a", "b"]}


def test_page_hpc_lue_le_plan_tranche():
    """30/12 « corrige ce tsc » : la page est lue, sans barème chiffré ; le plan vise le maximum et ne dit plus « pas lue »."""
    mercredi = MAINTENANT + dt.timedelta(days=2)
    bareme = ts.lire_bareme()
    assert bareme.get("tsc_vises") == 150, bareme
    p = ts.construire(donnees_hpc(mercredi), mercredi, bareme=bareme)
    # 30/12 « tu dois me dire ça lundi, pas maintenant » : le versement ne se dit que le lundi
    assert "Haute Performance" not in texte(p, "Finances"), texte(p, "Finances")
    lundi = MAINTENANT + dt.timedelta(days=7)
    dit = ts.haute_performance(donnees_hpc(lundi), DONKEY, "Donkey", lundi, bareme)
    assert len(dit) == 1 and "verse 50 TSC lundi 04/01" in dit[0][2], dit
    assert "pas encore lu" not in " ".join(p["etude"]) and "pas lue" not in p["fiche"], p["etude"]
    academie = (RACINE / "docs/fiches/teamsoccer/academie.md").read_text(encoding="utf-8")
    assert "aucun remboursement" in academie and "sinon remboursés" not in academie


def test_haute_performance_page_pas_lue_puis_bareme():
    """u 30/12 : page exportée. Pas encore lue : une phrase honnête, aucun versement. Lue : combien, quel club, quand."""
    mercredi = MAINTENANT + dt.timedelta(days=2)
    p = ts.construire(donnees_hpc(mercredi), mercredi)
    assert "c'est oui" in p["etude"][1] and "75 TSC versés, 78 sur le compte" in p["etude"][1] and "ne verse rien avant ma réponse" in p["etude"][1], p["etude"]
    assert "Haute Performance" not in texte(p)
    bloc = section(p["fiche"], "Club – Donkey")
    assert "| Centre de Haute Performance | 75 TSC versés cette saison, minimum de 50 atteint | un jeune à 90 ou 100 | ⬜ | ⬜ |" in bloc, bloc
    p = ts.construire(donnees_hpc(mercredi), mercredi, bareme={"tsc_vises": 150, "donne": "un jeune à 90"})
    assert "Haute Performance" not in texte(p, "Finances") + " ".join(p["etude"]), texte(p, "Finances")   # mercredi : rien à faire
    assert "| 150 TSC : un jeune à 90 | 75 TSC | 0 TSC | rien aujourd'hui |" in section(p["fiche"], "Club – Donkey")
    lundi = MAINTENANT + dt.timedelta(days=7)
    dit = ts.haute_performance(donnees_hpc(lundi), DONKEY, "Donkey", lundi, {"tsc_vises": 150, "donne": "un jeune à 90"})
    assert "Donkey : Centre de Haute Performance, verse 50 TSC lundi 04/01 : 75 versés sur 150 pour un jeune à 90, 78 sur le compte — seulement " \
           "avec ton accord" in dit[0][2], dit
    assert ts.lire_bareme(Path(tempfile.gettempdir()) / "teamsoccer-aucun") == {}


def test_page_manual_hpc_se_lit_en_une_commande():
    """La première session qui a la base lit la page d'une commande : texte brut, sans adresse de courriel ni doublon."""
    import manuel_hpc_teamsoccer as manuel
    page = ("30/12 10:30", "dom", "https://teamsoccer.org/x", "Manual HPC", "150 TSC : 90. Écris à aide" + "@" + "exemple.org")
    for lignes, code, mots in (([page, page], 0, "150 TSC : 90"), ([], 1, "à exporter")):
        sortie = io.StringIO()
        sortie.reconfigure = lambda **_: None
        with contextlib.redirect_stdout(sortie):
            assert manuel.main(lambda sql, l=lignes: ([], l)) == code
        assert sortie.getvalue().count(mots) == 1 and "@" not in sortie.getvalue(), sortie.getvalue()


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
    assert "(consolation, " in plan(d)["fiche"]   # u 31/12 : plus de rappel à 2 jours, la composition reste dans la fiche
    h = page.page(plan(d)["fiche"])[0]
    for classe in ("ligue", "coupe", "consolation", "amical"):
        assert f'<h2 class="{classe}">' in h and f'<div class="tw {classe}">' in h, classe


def test_entraineur_monte_avec_l_argent_libre():
    """u 30/12 : le stade au maximum d'abord, l'entraîneur ensuite, avec l'argent libre ; jamais sans accord."""
    d = donnees()
    d["entraineur"] = [{"titre": "Chomelix Cows > Entraînement", "niveau": "1"}]
    for c in d["finances"]:
        c["balance"] = 2_600_000
    assert "monte l'entraîneur" not in texte(plan(d), "Finances", "Cows")  # 2 250 000 $ de places encore à acheter
    for c in stade_plein(d)["finances"]:
        c["balance"] = 9_000_000
    p = plan(d)
    t = texte(p, "Finances", "Cows")
    assert "stade au maximum, monte l'entraîneur du niveau 1 au niveau 3 (4 000 000 $)" in t and "c'est toi qui achètes" in t, t
    assert "| Entraîneur | niveau 1 (entraînement +8 %) | niveau 3 (+22 %) | 4 000 000 $ | – | monter au niveau 3 🔁 |" in section(p["fiche"], "Club – Cows")
    d["entraineur"] = []
    assert "monte l'entraîneur" not in texte(plan(d), "Finances", "Cows")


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
    y = jeune(d, "Espoir")
    reveler(d, y, 10, stamina=60, name="Jeune Milieu", position="MID", verdict="VENDRE", key_skill=80, key_col="dribbling")
    remplacant = next(j for j in d["joueurs"] if j["team_id"] == COWS and j["zone"] == "MIL")
    remplacant["dribbling"] = 59
    next(b for b in d["bilan"] if b["player_id"] == remplacant["player_id"])["statut"] = "remplaçant"
    assert "fais monter Jeune Milieu" in texte(plan(d), "Académie/Draft", "Cows")


def test_argent_jeunes_et_recrutement_dans_la_fiche():
    """u 29/12 et 30/12 « à rajouter dans la fiche » : le club (stade, entraîneur), les jeunes, qui recruter, comment les consignes sont choisies."""
    d = donnees()
    d["marche"] = [{"listing_id": 1, "market": "masculin", "name": "Recrue Une", "age": 17, "position": "MID", "forme": 96,
                    "asking_price": 800000, "fin": "2026-12-31T05:12:00", "cle": 98}]
    p = plan(d, fait="- Chomelix Cows : entraîneur niveau 3\n")
    club = section(p["fiche"], "Club – Cows")
    assert "Solde 1 000 000 $ le 28/12" in club, club
    assert "| Stade | 5 000 places sur 20 000 | 5 000 places basiques | 750 000 $ | – | acheter 5 000 places basiques 🔁 |" in club, club
    assert "| Entraîneur | niveau 3 (entraînement +22 %) | niveau 4 (+33 %) | 6 000 000 $ | après le stade | rien : le stade d'abord |" in club, club
    assert "Ensuite pour le stade : 10 000 places basiques." in club
    assert "| Entraîneur | ⬜ |" in section(p["fiche"], "Club – Donkey")
    assert "Recrue Une" in section(p["fiche"], "Recrutement (marché) – Cows")
    assert "Espoir 18" in section(p["fiche"], "Jeunes – Cows")
    assert section(p["fiche"], "Comment les consignes")


def test_demain_annonce_les_matchs_et_les_routines():
    """u 29/12 : « demain je dois faire quoi ? important dans le que faire »."""
    p = plan()
    t = ts.rendre(p, MAINTENANT)
    t = t.split("### Ensuite")[1].split("### ")[0]
    assert "- **mardi 29/12** : 13:50 " in t and "Export Transferts" in t, t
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
    assert any("entraînement de vendredi" in e[3] for e in ts.exports(essai.vues(jeudi - dt.timedelta(days=1)), jeudi))


def test_achat_declare_pas_repropose_et_page_introuvable_pas_redemandee():
    """u 29/12 : « j'ai acheté les 7509 basiques » ; « je ne trouve pas Ladies' Angels »."""
    mardi = MAINTENANT + dt.timedelta(days=1)
    d = essai.vues(mardi)
    for c in d["captures"]:
        if c["endpoint"] == "team_finances":
            c["quand"] = essai.utc(MAINTENANT)
    p = plan(d, mardi, fait="- [29/12] Chomelix Cows : 4900 places basiques achetées\n")
    assert "achat ou vente déclaré" not in texte(p) and "achète" not in texte(p, "Finances", "Cows")  # u 30/12 : cru, vérifié au relevé de la semaine
    assert "5 000 places sur" not in section(p["fiche"], "Club – Cows") and "disponible 15 000 $" in section(p["fiche"], "Club – Cows"), \
        section(p["fiche"], "Club – Cows")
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
    """29/12 : « 7509 basiques achetées » prise pour l'achat de joueur ; entraîneur monté reproposé, le 30/12 encore."""
    d = stade_plein(donnees())
    d["entraineur"] = [{"titre": "Chomelix Cows > Entraînement", "niveau": "1", "quand": essai.utc(MAINTENANT - dt.timedelta(days=3))}]
    for c in d["finances"]:
        c["balance"] = 5_000_000
    fait = "- [28/12] Chomelix Cows : 7509 places basiques achetées ; entraîneur monté au niveau 3\n"
    p = plan(copy.deepcopy(d), fait=fait)
    assert "monte l'entraîneur" not in texte(p, "Finances", "Cows")
    assert "l'achat de la semaine est fait" not in texte(p, "Transferts", "Cows"), texte(p, "Transferts", "Cows")
    ancien = ts.REGISTRES
    try:
        with tempfile.TemporaryDirectory() as tmp:
            ts.REGISTRES, mercredi = Path(tmp), MAINTENANT + dt.timedelta(days=2)
            (Path(tmp) / "fait-2026-12-29.md").write_text("- [29/12] Chomelix Cows : entraîneur monté au niveau 3\n", encoding="utf-8")
            d = stade_plein(essai.vues(mercredi))
            d["entraineur"] = [{"titre": "Chomelix Cows > Entraînement", "niveau": "1", "quand": essai.utc(MAINTENANT)}]
            for c in d["finances"]:
                c["balance"] = 5_000_000
            for c in d["captures"]:
                if c["endpoint"] == "team_finances":
                    c["quand"] = essai.utc(MAINTENANT)
            club = section(plan(copy.deepcopy(d), mercredi)["fiche"], "Club – Cows")
            assert "| niveau 3 (entraînement +22 %) | niveau 4 (+33 %) | 6 000 000 $ |" in club, club
            assert "disponible 750 000 $ après une semaine de charges et tes achats déclarés" in club, club
            # déjà dans les dépenses décidées de la base : pas compté deux fois
            d["depenses"] = [{"team_id": COWS, "decided_on": "2026-12-29", "label": "entraîneur niveau 3", "amount": 4_000_000}]
            assert "disponible 750 000 $" in section(plan(copy.deepcopy(d), mercredi)["fiche"], "Club – Cows")
            # la page Entraînement exportée après la déclaration reprend la main ; la dépense reste comptée, le solde est d'avant
            d["depenses"] = []
            d["entraineur"][0].update(niveau="3", quand=essai.utc(mercredi))
            assert "disponible 750 000 $" in section(plan(copy.deepcopy(d), mercredi)["fiche"], "Club – Cows")
            d["entraineur"][0].update(niveau="4")
            assert "| niveau 4 (entraînement +33 %) |" in section(plan(d, mercredi)["fiche"], "Club – Cows")
    finally:
        ts.REGISTRES = ancien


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
            assert "choisir quoi mesurer" in plan()["rendu"].split("### Ensuite")[1]
            mardi = MAINTENANT + dt.timedelta(days=1)
            assert "choisir quoi mesurer" in texte(plan(essai.vues(mardi), mardi), "Analyse")
            samedi = MAINTENANT + dt.timedelta(days=5)
            assert "bilan de la semaine" in plan(essai.vues(samedi), samedi)["rendu"].split("### Ensuite")[1]
            dimanche = MAINTENANT + dt.timedelta(days=6)
            assert "bilan de la semaine" in texte(plan(essai.vues(dimanche), dimanche), "Analyse")
    finally:
        ts.AGENDA = ancien


def test_question_ouverte_reste_jusqu_a_sa_reponse():
    """u 29/12 « pour 60 dis-le-moi dans le que faire de demain » : une question posée revient chaque jour jusqu'à une ligne du registre."""
    anciens = ts.AGENDA, ts.REGISTRES
    jour = lambda n: MAINTENANT + dt.timedelta(days=n)  # noqa: E731
    try:
        with tempfile.TemporaryDirectory() as tmp:
            ts.AGENDA, ts.REGISTRES = Path(tmp) / "agenda.txt", Path(tmp)
            ts.AGENDA.write_text("2026-12-29 ? [cowdef6|vente du surplus] Vendre CowDef6 ou le garder ?\n"
                                 "2026-12-29 ? [manual hpc] Page Manual HPC à exporter\n2026-12-29 Rappel simple\n", encoding="utf-8")
            questions = lambda n, fait="": actions(plan(essai.vues(jour(n)), jour(n), fait), "Question")  # noqa: E731
            assert questions(0) == [] and "Vendre CowDef6 ou le garder ?" in plan()["rendu"].split("### Ensuite")[1].split("### ")[0]
            for n in (1, 2, 9):  # le jour même, le lendemain et la semaine d'après
                assert questions(n) == ["Vendre CowDef6 ou le garder ?", "Page Manual HPC à exporter"], (n, questions(n))
            p = plan(essai.vues(jour(1)), jour(1))
            assert "Rappel simple" in texte(p, "Analyse") and "Vendre CowDef6" not in p["rendu"].split("### Ensuite")[1].split("### ")[0]
            assert "Rappel simple" not in texte(plan(essai.vues(jour(2)), jour(2)))
            assert "[" not in "".join(questions(1)), "les mots de la réponse ne s'affichent pas"
            # réponses : aujourd'hui, puis au registre d'un jour passé
            assert questions(1, "- cowdef6 : gardé\n") == ["Page Manual HPC à exporter"]
            (Path(tmp) / "fait-2026-12-29.md").write_text("- Export page Manual HPC — vérifié en base\n", encoding="utf-8")
            assert questions(2) == ["Vendre CowDef6 ou le garder ?"]
            # la question remplace la ligne de vente du même joueur
            d = surplus(essai.vues(jour(1)))
            joueur(d, "CowDef6 108")["name"] = "CowDef6"
            assert "vends" not in texte(plan(d, jour(1)), "Transferts", "Cows")
    finally:
        ts.AGENDA, ts.REGISTRES = anciens


def test_les_questions_du_30_12_sont_au_calendrier():
    """u 29/12 : « pour toutes les autres différences pour teamsoccer tu les mets dans le plan de demain » ; u 30/12 : il a répondu aux
    quatre, le registre du 30/12 les ferme et aucune ne revient."""
    anciens = ts.AGENDA, ts.REGISTRES
    try:
        ts.AGENDA = RACINE / "outputs/teamsoccer/agenda.txt"
        t = " | ".join(ts.questions_ouvertes(dt.date(2026, 12, 30), ""))
        for mot in ("Suki Ibe", "304 225 $", "de 14 à 21 matchs", "Manual HPC", "mesurer en premier"):
            assert mot in t, (mot, t)
        assert forme.fautes_de("\n".join(["| Priorité | Catégorie | Action |", "|---|---|---|"]
                                         + [f"| {ts.IMPORTANT} | Question | {q} |" for q in ts.questions_ouvertes(dt.date(2026, 12, 30), "")])) == []
        ts.REGISTRES = RACINE / "outputs/teamsoccer"
        for jour in (dt.date(2026, 12, 31), dt.date(2027, 1, 4)):
            assert ts.questions_ouvertes(jour, "") == [], (jour, ts.questions_ouvertes(jour, ""))
    finally:
        ts.AGENDA, ts.REGISTRES = anciens


def test_le_registre_reel_du_30_12_change_le_plan():
    """30/12 : entraîneur des Cows au niveau 3 et places des Donkey achetées, lus dans le vrai registre."""
    ancien, jeudi = ts.REGISTRES, dt.datetime(2026, 12, 31, 9, 0, tzinfo=PARIS)
    try:
        ts.REGISTRES = RACINE / "outputs/teamsoccer"
        d = {k: [] for k in ts.REQUETES}
        d["stade"] = [{"team_id": DONKEY, "seat_type": "basique", "seats": 12490, "room_left": 7510, "price": 150, "home_matches_to_repay": 12.0}]
        d["captures"] = [{"endpoint": "stadiums", "q_team_id": DONKEY, "marche": None, "quand": "2026-12-28T10:00:00+00:00"}]
        ts.appliquer_registre(d, ts.registre_recent(jeudi, ""), jeudi)
        assert d["niveaux"] == {COWS: 3, DONKEY: None} and d["stade"][0]["room_left"] == 1, (d["niveaux"], d["stade"])
    finally:
        ts.REGISTRES = ancien


# ---- Étude du moteur --------------------------------------------------------------------------------------------------------

def deroules(d, consigne=None, formation=None, n=12):
    """`n` paires de matchs des Donkey contre BOT, avec déroulé et composition ; dans le second de chaque paire, la consigne ou la
    formation est changée et donne plus de tirs ou de buts."""
    milieu = joueur(d, "DonkMil1 209")
    lu = {"matchs": [], "actions": []}
    for i in range(2 * n):
        change, tirs = i % 2, 2 + (4 if i % 2 and consigne else 0) + (i // 2) % 2
        mid = 5000 + i
        lu["matchs"].append({"match_id": mid, "my_team_id": DONKEY, "match_date": essai.utc(MAINTENANT - dt.timedelta(days=60 + i)),
                             "competition": "ligue", "venue": "domicile", "home_team": "Ben Ahmed Donkey", "away_team": "BOT",
                             "home_score": 1 + (i // 2) % 2 + (2 if change and formation else 0), "away_score": 0, "is_bot": True,
                             "note_adv": 60, "note_nous": 70})
        evts = []
        for a in range(10):
            fin = "save" if a < tirs else "play_lost_intercept"
            for type_ in ("play_buildup", *(["play_resolution"] if a < tirs else []), fin):
                evts.append([str(len(evts) + 1), type_, "local", f"p{a}", str(milieu["player_id"]), None, None, None, "0", "0"])
        lu["actions"].append({"match_id": mid, "version": "v3", "evts": evts})
        cases = {z: ["pasar"] for z in ts.ZONES_JEU} | {"ultradef": ["despejar"], "finalizacion": ["disparar"]}
        if change and consigne:
            cases["media"] = ["regatear"]
        d["compos"].append({"team_id": DONKEY, "match_id": mid, "formation": formation if change and formation else "1-4-4-2",
                            "play_style": "neutral", "player_positions": {"6": milieu["player_id"]}, "bench": None,
                            "tactical_orders": [{"playerId": milieu["player_id"], "zones": cases, "targets": {
                                "def_pasar": "mediocentros", "media_pasar": "mediocentros", "ofensiva_pasar": "delanteros"}}],
                            "updated_at": "2026-10-01T00:00:00+00:00", "day": "2026-10-01"})
    d["etude"] = lu
    return d


def donnees_amical():
    d = donnees()
    next(m for m in d["matchs"] if m["match_id"] == 9003)["competition"] = "amical"
    return d


def test_etude_illisible_le_plan_sort_en_entier():
    """29/12 : l'étude se lit à part ; en échec, vide ou étrange, le plan est le même, avec sa phrase « lecture impossible »."""
    d = donnees()
    d["matchs"] = [m for m in d["matchs"] if m["match_id"] != 8003] + [next(m for m in d["matchs"] if m["match_id"] == 8003)]
    attendu = plan(d)
    assert len(attendu["lignes"]) > 10 and attendu["fiche"]
    for etude_ in (None, {}, {"matchs": [], "actions": []}, {"matchs": [{"match_id": 1}], "actions": [{"match_id": 1, "evts": [["x"]]}]}):
        p = plan(dict(d, etude=etude_))
        assert p["lignes"] == attendu["lignes"] and len(p["etude"]) == 1, p["etude"]
        assert p["etude"][0].startswith("étude : lecture impossible aujourd'hui"), p["etude"]
        appris = p["rendu"].split("### Ce que j'apprends")[1].split("### ")[0]
        assert "lecture impossible aujourd'hui" in appris and "lecture impossible" not in p["rendu"].replace(appris, ""), p["rendu"]

    def executer(sql):  # tout répond sauf l'étude
        nom = next((n for n, q in ts.REQUETES.items() if q == sql), None)
        if nom is None:
            raise SystemExit("erreur SQL (https 500) : canceling statement due to statement timeout")
        return ["v"], [(x,) for x in d.get(nom) or []]
    lues, erreurs = ts.lire(executer)
    assert erreurs == {} and plan(lues)["lignes"] == attendu["lignes"]
    assert "Règle fixe" in section(attendu["fiche"], "Comment les consignes")


def test_consigne_et_formation_mesurees_entrent_dans_la_fiche():
    """u 29/12 : une mesure sûre remplace la règle fixe ; sinon la fiche dit « pas encore mesuré : N sur M »."""
    d = donnees()
    joueur(d, "DonkMil2 210").update(passing=95, dribbling=94)
    mediane = lambda p: {r["Joueur"].split(" 🔁")[0]: r["Médiane"].split(" 🔁")[0] for r in compo(p, "Donkey")}  # noqa: E731
    avant = mediane(plan(d))
    d1 = deroules(copy.deepcopy(d), consigne=True)
    joueur(d1, "DonkMil1 209").update(passing=99)  # il a servi à mesurer : Passe et Conduite proches
    p = plan(d1)
    apres = mediane(p)
    assert avant["DonkMil2 210"] == "Passer → milieux" and apres["DonkMil2 210"] == "Dribbler", (avant, apres)
    assert "mesuré et appliqué" in section(p["fiche"], "Comment les consignes"), section(p["fiche"], "Comment les consignes")
    p = plan(deroules(copy.deepcopy(d), formation="1-3-5-2"))
    assert "1-3-5-2" in texte(p, "Composition", "Donkey") and "mesuré : formation 1-3-5-2 mieux que 1-4-4-2" in texte(p, "Composition", "Donkey"), \
        texte(p, "Composition", "Donkey")
    p = plan(deroules(copy.deepcopy(d), consigne=True, n=2))
    t = section(p["fiche"], "Comment les consignes")
    assert "Règle fixe" in t and "pas encore mesuré : 20 actions sur 80" in t and "pas encore mesuré : 0 match sur 10" in t, t
    assert forme.fautes_de(p["fiche"], "teamsoccer") == [], forme.fautes_de(p["fiche"], "teamsoccer")


def test_le_test_du_moteur_est_dans_la_fiche_de_l_amical():
    """Amical contre un BOT : une seule case diffère de la règle, la fiche et le plan disent la même ; jamais en ligue."""
    d = deroules(donnees_amical(), consigne=True, n=1)
    sans = plan(dict(copy.deepcopy(d), etude=None))
    p = plan(d)
    a, b = compo(sans, "Donkey"), compo(p, "Donkey")
    ecarts = [(x["Joueur"], c, x[c], y[c]) for x, y in zip(a, b) for c in COLONNES_COMPO if x[c] != y[c]]
    assert len(ecarts) == 1 and ecarts[0][1] == "Médiane", ecarts
    joueur_, _, avant, valeur = (x.split(" 🔁")[0] for x in ecarts[0])
    assert any(t.startswith(f"Test du moteur, Donkey, amical contre BOT du 28/12 19:30 : {joueur_}, réglage dans la fiche") for t in p["etude"]), p["etude"]
    assert f"La case Médiane de {joueur_} sert au test du moteur" in section(p["fiche"], "Donkey – BOT")
    # u 30/12 « test en rouge pourri » : qui, où, réglage habituel, réglage du test en rouge, quel match, pourquoi
    bloc = section(p["fiche"], "Test du moteur")
    assert f"| {joueur_} | Médiane | {avant} | {valeur} 🔁 | Donkey, amical contre BOT du 28/12 19:30 |" in bloc, bloc
    assert "Pourquoi : " in bloc and "sur 80 avec" in bloc and "matchs pour un premier verdict" in bloc, bloc
    lignes = "\n".join(["Chomelix Cows et Ben Ahmed Donkey", "", "| Priorité | Catégorie | Action |", "|---|---|---|"] + [f"| {ts.SUIVI} | Analyse | {t} |" for t in p["etude"]])
    assert forme.fautes_de(lignes, "teamsoccer") == [] and not re.search(r"\bsi\b|(?i:demain)|\bNone\b|\.py\b", lignes), \
        (forme.fautes_de(lignes, "teamsoccer"), lignes)
    ligue = plan(deroules(donnees(), consigne=True, n=1))
    assert "test du moteur" not in section(ligue["fiche"], "Donkey – BOT") and "BOT du 28/12" not in section(ligue["fiche"], "Test du moteur")
    assert forme.fautes_de(p["fiche"], "teamsoccer") == [], forme.fautes_de(p["fiche"], "teamsoccer")


def test_centre_de_haute_performance_detaille_dans_la_fiche():
    bloc = section(plan(donnees_hpc())["fiche"], "Club – Cows")
    assert "versé cette saison : semaine 4, 10 TSC (Passe)." in bloc and "| 60 TSC versés cette saison, minimum de 50 atteint |" in bloc, bloc
    assert "rien : les 78 TSC du compte vont à Donkey" in bloc, bloc


# ---- Commande et documentation ----------------------------------------------------------------------------------------------

def test_commande_ecrit_le_plan_et_la_fiche():
    """La commande du skill lit la base par la fonction donnée, écrit le que-faire et la fiche, code 0."""
    d = donnees_hpc()
    requetes = {sql: nom for nom, sql in ts.REQUETES.items()}

    def lancer(tmp, *options, executer=lambda sql: (["v"], [(x,) for x in d[requetes[sql]]])):
        sortie, consignes = io.StringIO(), io.StringIO()
        sortie.reconfigure = lambda **_: None
        with contextlib.redirect_stdout(sortie), contextlib.redirect_stderr(consignes):
            code = ts.main([*options, "--jour", "2026-12-28", "--heure", "15:00"], executer=executer, base=Path(tmp))
        return code, sortie.getvalue(), consignes.getvalue()
    with tempfile.TemporaryDirectory() as tmp:
        code, sortie, consignes = lancer(tmp)
        assert code == 0 and (Path(tmp) / "que-faire-2026-12-28.md").exists() and (Path(tmp) / "fiche-2026-12-28.md").exists()
        assert "outputs/teamsoccer/fiche-2026-12-28.md" in sortie
        assert "étude du moteur" in (Path(tmp) / "etude-me.md").read_text(encoding="utf-8")  # refaite à chaque passage
        assert "Manual HPC absente de la base" in consignes and "manuel_hpc" not in sortie
        # u 30/12 « très très long » : la page a une adresse fixe, citée tout de suite ; publier ne demande plus de relancer la commande
        adresse = "https://claude.ai/artifact/abc123"
        (Path(tmp) / "page.json").write_text(json.dumps({"url": adresse, "empreinte": "ancienne"}), encoding="utf-8")
        (Path(tmp) / ts.HPC_BAREME).write_text('{"tsc_vises": 150, "donne": "un jeune à 90"}', encoding="utf-8")
        _, sortie, consignes = lancer(tmp)
        assert adresse in sortie and "à publier avant de répondre" in consignes and "ne relance pas" in consignes, (sortie, consignes)
        assert "Manual HPC" not in consignes and "75 versés sur 150" in sortie, sortie
        _, sortie, _ = lancer(tmp, "--exports", executer=lambda sql: (["v"], []))
        assert "à exporter**" in sortie and "| **Effectif**" in sortie, sortie


def test_la_documentation_dit_la_meme_chose_que_le_code():
    """u 09/12 « corriger toutes les copies » : le skill lance la commande ; plus d'ancienne règle contraire."""
    skill = (RACINE / ".claude/skills/teamsoccer-aujourdhui/SKILL.md").read_text(encoding="utf-8")
    assert "pipelines/aujourdhui_teamsoccer.py" in skill and "etude-me.md" in skill
    assert "seulement après une défaite" not in skill and "aucune mesure n'est encore codée" not in skill
    finances, academie = ((RACINE / f"docs/fiches/teamsoccer/{n}.md").read_text(encoding="utf-8") for n in ("finances", "academie"))
    assert "21 matchs" not in skill + finances and "relance la commande : elle cite" not in skill  # u 30/12
    assert "hpc-bareme.json" in skill and "jamais un motif de vente" in skill and "pas un motif de vente" in academie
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

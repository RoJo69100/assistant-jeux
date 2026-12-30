"""Jeu d'essai Team Soccer (noms et identifiants inventés) pour les deux familles de tests :

- `vues(maintenant)` : les lignes telles que aujourdhui_teamsoccer.lire les rend (tests de règles, sans base) ;
- `captures(maintenant)` : les mêmes données sous forme de réponses brutes du site (test du vrai SQL sur un Postgres jetable).

Scénario : lundi soir ligue pour Donkey (bot), mardi ligue pour Cows (humain), tout exporté il y a une heure.
"""
import datetime as dt

COWS, DONKEY, MANAGER = 18, 15858, 999
COMPETENCES = ("goalkeeper", "defense", "ball_control", "passing", "crosses", "dribbling", "heading", "finishing", "stamina", "pace")
ZONE_API = {"GB": "GK", "DEF": "DEF", "MIL": "MID", "ATT": "FWD"}
CLE = {"GB": "goalkeeper", "DEF": "defense", "MIL": "dribbling", "ATT": "finishing"}


def joueur(pid, team_id, prenom, zone, cle, age=22, forme=94, **autres):
    j = {"player_id": pid, "team_id": team_id, "name": f"{prenom} {pid}", "first_name": prenom, "last_name": str(pid), "zone": zone,
         "position": ZONE_API[zone], "age": age, "forme": forme, "value": 100000 + pid, "wage": 1000, "injury_days": 0,
         "suspended": False, "yellow_cards": 0, "ovr": 60}
    j.update({c: 40 for c in COMPETENCES})
    j.update({"ball_control": 70, "stamina": 60, CLE[zone]: cle})
    j.update(autres)
    return j


def effectif(team_id):
    """2 gardiens, 6 défenseurs, 7 milieux, 5 attaquants."""
    base = 100 if team_id == COWS else 200
    prefixe = "Cow" if team_id == COWS else "Donk"
    res, pid = [], base
    for zone, n, nom, haut in (("GB", 2, "Gardien", 100), ("DEF", 6, "Def", 99), ("MIL", 7, "Mil", 98), ("ATT", 5, "Att", 97)):
        for i in range(n):
            pid += 1
            res.append(joueur(pid, team_id, f"{prefixe}{nom}{i + 1}", zone, haut - 4 * i, age=20 + i,
                              crosses=40 + 7 * i, passing=60, dribbling=(haut - 4 * i) if zone == "MIL" else 55))
    return res


def utc(x):
    return x.astimezone(dt.timezone.utc).isoformat()


def matchs(maintenant):
    """(id, club, coup d'envoi, statut, domicile, adversaire id, buts pour, buts contre)."""
    jour = dt.timedelta(days=1)
    return [(9001, DONKEY, maintenant - 4 * jour, "finished", True, 501, 2, 0),
            (9002, DONKEY, maintenant - 2 * jour, "finished", False, 501, 1, 0),
            (9003, DONKEY, maintenant + dt.timedelta(hours=4, minutes=30), "scheduled", True, 501, None, None),
            (8001, COWS, maintenant - 5 * jour, "finished", True, 502, 1, 1),
            (8002, COWS, maintenant - 2 * jour, "finished", False, 502, 3, 1),
            (8003, COWS, maintenant + dt.timedelta(hours=22, minutes=50), "scheduled", False, 502, None, None)]


ADVERSAIRES = {501: ("BOT", True, 58), 502: ("Rival FC", False, 80)}


def vues(maintenant):
    """Données de aujourdhui_teamsoccer (mêmes clés que ses requêtes)."""
    frais = utc(maintenant - dt.timedelta(hours=1))
    d = {}
    d["captures"] = [{"endpoint": e, "q_team_id": t, "marche": None, "quand": frais}
                     for t in (COWS, DONKEY) for e in ("players", "team_finances", "stadiums", "youth_academies", "match_lineups")]
    d["captures"] += [{"endpoint": e, "q_team_id": None, "marche": None, "quand": frais}
                      for e in ("matches", "series", "forum_posts", "player_training_assignments")]
    d["captures"] += [{"endpoint": "transfer_listings", "q_team_id": None, "marche": m, "quand": frais} for m in ("masculin", "feminin")]
    d["joueurs"] = effectif(COWS) + effectif(DONKEY)
    d["bilan"] = [{"team_id": j["team_id"], "player_id": j["player_id"], "statut": "titulaire", "on_sale": False} for j in d["joueurs"]]
    d["matchs"], d["adversaires"], d["detailles"], d["rapports"], d["pages"] = [], [], [], [], []
    for mid, club, coup, statut, dom, adv, pour, contre in matchs(maintenant):
        nom, bot, note = ADVERSAIRES[adv]
        moi = "Chomelix Cows" if club == COWS else "Ben Ahmed Donkey"
        d["matchs"].append({"match_id": mid, "my_team_id": club, "match_date": utc(coup), "status": statut, "competition": "ligue",
                            "venue": "domicile" if dom else "extérieur", "home_team": moi if dom else nom,
                            "away_team": nom if dom else moi, "home_score": pour if dom else contre,
                            "away_score": contre if dom else pour})
        if statut == "scheduled":
            d["adversaires"].append({"team_id": club, "match_id": mid, "opponent": nom, "opponent_is_bot": bot,
                                     "opponent_rating": note, "my_rating": 70})
        else:
            d["detailles"].append({"match_id": mid})
    d["compos"] = [{"team_id": t, "match_id": mid, "formation": "1-4-4-2", "play_style": "neutral", "player_positions": None,
                    "bench": None, "tactical_orders": None, "updated_at": frais, "day": frais[:10]} for t, mid in ((COWS, 8002), (DONKEY, 9002))]
    releve = maintenant.date().isoformat()
    d["finances"] = [{"team_id": t, "day": releve, "balance": s, "new_signings": 0, "stadium_maintenance": 50000,
                      "total_wages": 200000, "captured_at": frais} for t, s in ((COWS, 1000000), (DONKEY, 100000))]
    d["controle"] = [{"team_id": t, "wage_bill": 200000, "maintenance_gap": 0, "attendance_rate": 0.85} for t in (COWS, DONKEY)]
    d["depenses"], d["encheres"], d["hpc"], d["anciens"], d["caisse"] = [], [], [], [], []
    d["stade"] = [{"team_id": t, "seat_type": "basique", "seats": 5000, "room_left": 15000, "price": 150,
                   "home_matches_to_repay": 12.5} for t in (COWS, DONKEY)]
    d["cibles"] = []
    d["academie"], d["revelees"] = [], []
    for t in (COWS, DONKEY):
        for i, (nom, revele, cle_) in enumerate((("Espoir", 3, 80), ("Cache", 2, None), ("Faible", 4, 30))):
            d["academie"].append({"team_id": t, "youth_id": t * 10 + i, "name": f"{nom} {t}", "age": 15 + i, "position": "DEF",
                                  "talent": None, "revealed_count": revele, "key_col": "defense", "key_skill": cle_,
                                  "weakest_starter": "Def 4", "weakest_starter_key": 87, "squad_size": 20,
                                  "verdict": "RÉVÉLER defense" if cle_ is None else "RÉVÉLER ball_control" if cle_ >= 80 else "VENDRE",
                                  "team_reveals_left_today": 1})
            montrees = (["defense"] if cle_ is not None else []) + ["pace", "crosses", "heading"]
            d["revelees"].append({"youth_id": t * 10 + i, "competences": montrees[:revele], "stamina": None})
    d["gymnase"], d["marche"], d["entraineur"], d["consolations"], d["hpc_paiements"] = [], [], [], [], []
    return d


def deroule(club, dom, pour, contre):
    """Réponse match_replays (forme lue par silver.ts_match_events) : nos buts, les leurs, une perte de chaque côté ; la leur porte
    l'interception de notre côté."""
    nous, eux = ("local", "visitor") if dom else ("visitor", "local")
    joueur_, evts, score = effectif(club)[8]["player_id"], [], [0, 0]

    def ajoute(type_, equipe, action, acteur=None):
        evts.append({"sequence": len(evts) + 1, "minute": len(evts), "type": type_, "team": equipe, "playId": action, "phase": 1,
                     "phaseTotal": 3, "actorPlayerId": acteur, "homeScoreAfter": score[0], "awayScoreAfter": score[1]})
    for equipe, n in ((nous, pour), (eux, contre)):
        acteur = joueur_ if equipe == nous else 77777
        for i in range(n):
            ajoute("play_buildup", equipe, f"{equipe}{i}", acteur)
            ajoute("play_resolution", equipe, f"{equipe}{i}", acteur)
            score[equipe == "visitor"] += 1
            ajoute("goal", equipe, f"{equipe}{i}", acteur)
        ajoute("play_buildup", equipe, f"{equipe}perte", acteur)
        ajoute("play_lost_intercept", nous, f"{equipe}perte", acteur)
    return {"engine_version": "v3", "events": evts}


def captures(maintenant):
    """Réponses brutes du site : (page_type, url de la requête, corps, capturé le)."""
    quand = maintenant - dt.timedelta(hours=1)
    res = []

    def api(page, requete, corps):
        res.append((page, f"https://x.supabase.co/rest/v1/{requete}", corps, quand))

    api("dashboard", f"manager_preferences?select=*&manager_id=eq.{MANAGER}", [{"manager_id": MANAGER}])
    api("dashboard", f"teams?select=*&manager_id=eq.{MANAGER}",
        [{"team_id": COWS, "name": "Chomelix Cows", "series_id": 119, "manager_id": MANAGER, "team_rating": 70},
         {"team_id": DONKEY, "name": "Ben Ahmed Donkey", "series_id": 1956, "manager_id": MANAGER, "team_rating": 70}])
    api("dashboard_league", "teams?select=*&team_id=in.(501,502)",
        [{"team_id": i, "name": n, "is_bot": 1 if b else 0, "team_rating": r, "series_id": 119} for i, (n, b, r) in ADVERSAIRES.items()])
    api("dashboard_league", "series?select=*", [{"series_id": 119, "division": 1}, {"series_id": 1956, "division": 3}])
    lignes = []
    for mid, club, coup, statut, dom, adv, pour, contre in matchs(maintenant):
        lignes.append({"match_id_int": mid, "match_date": utc(coup), "status": statut, "series_id": 119 if club == COWS else 1956,
                       "home_team_id": club if dom else adv, "away_team_id": adv if dom else club,
                       "home_score": pour if dom else contre, "away_score": contre if dom else pour, "is_friendly": False})
    api("dashboard_matches", "matches?select=*", lignes)
    for mid, club, coup, statut, dom, adv, pour, contre in matchs(maintenant):
        if statut == "finished":
            api(f"dashboard_match-viewer_{mid}", f"match_replays?select=*&match_id=eq.{mid}", [deroule(club, dom, pour, contre)])
    for t in (COWS, DONKEY):
        js = effectif(t)
        api("dashboard_squad", f"players?select=*&team_id=eq.{t}",
            [{**{k: j[k] for k in ("player_id", "first_name", "last_name", "position", "age", "value", "wage", *COMPETENCES)},
              "rating": j["ovr"], "fitness": j["forme"], "injury_days_remaining": 0, "is_suspended": False,
              "season_yellow_cards": 0} for j in js])
        precedent = 8002 if t == COWS else 9002
        api("dashboard_team", f"match_lineups?select=*&team_id=eq.{t}&match_id=eq.{precedent}",
            [{"match_id": precedent, "formation": "1-4-4-2", "play_style": "neutral",
              "player_positions": {str(i): js[n]["player_id"] for i, n in enumerate((0, 2, 3, 4, 5, 8, 9, 10, 11, 15, 16))},
              "bench": {"changes": []}, "substitutes": {}, "updated_at": utc(maintenant - dt.timedelta(days=2))}])
        api("dashboard_finances", f"team_finances?select=*&team_id=eq.{t}",
            [{"team_id": t, "cash_balance": 1000000 if t == COWS else 100000, "weekly_income": 300000, "weekly_expenses": 250000,
              "stadium_maintenance_expenses": 58425 if t == COWS else 50000, "new_signings_expenses": 0, "total_wages": 200000}])
        api("dashboard_stadium", f"stadiums?select=*&team_id=eq.{t}",
            [{"name": "Stade", "capacity": 15000, **({"seats_standing": 50000, "seats_basic": 20000, "seats_covered": 9500, "seats_vip": 500} if t == COWS else
                {"seats_standing": 10000, "seats_basic": 5000, "seats_covered": 0, "seats_vip": 0})}])
        api("dashboard_youth-scout", f"youth_academies?select=*&team_id=eq.{t}",
            [{"id": t + 1, "daily_reveal_date": "2000-01-01", "daily_reveal_count": 0, "fully_revealed_count": 0}])
        api("dashboard_youth-scout", f"youth_academy_players?select=*&academy_id=eq.{t + 1}",
            [{"academy_id": t + 1, "id": t * 10, "first_name": "Espoir", "last_name": str(t), "age": 15, "position": "DEF",
              "revealed_skills": ["defense", "ball_control"], "is_high_performance": False,
              **{c: 40 for c in COMPETENCES}, "defense": 92}])
        api("dashboard_transfers", f"transfer_bids?select=*&bidder_team_id=eq.{t}", [])
    for region, i, nom in (("neq.200", 1, "Cible"), ("eq.200", 2, "Ciblette")):
        api("dashboard_transfers", f"transfer_listings?select=*&region_id={region}",
            [{"id": i, "listing_type": "bank", "asking_price": 50000, "bids": 0,
              "deadline": utc(maintenant + dt.timedelta(days=2)), "seller_team": {"name": "Banque"},
              "player": {"player_id": 7000 + i, "first_name": nom, "last_name": str(i), "position": "DEF", "age": 19, "rating": 70,
                         "fitness": 100, "value": 49000, **{c: 40 for c in COMPETENCES}, "defense": 99}}])
    api("dashboard_training", "player_training_assignments?select=*",
        [{"player_id": j["player_id"], "training_type": "pace", "training_intensity": 100}
         for t in (COWS, DONKEY) for j in effectif(t)])
    api("dashboard_forums", "forum_posts?select=*", [])
    api("dashboard", f"managers?select=ts_credits&manager_id=eq.{MANAGER}", [{"manager_id": MANAGER, "ts_credits": 100}])
    api("dashboard_high-performance", f"high_performance_scouts?select=*&team_id=eq.{COWS}",
        [{"team_id": COWS, "season": 3, "status": "active", "total_tsc": 20, "last_payment_week": 5}])
    return res

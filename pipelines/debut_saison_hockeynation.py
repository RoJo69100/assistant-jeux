"""Routine de début de saison Hockey Nation, jusqu'au jour 35 (28/12, utilisateur : « code tout ça pour que la prochaine fois on fasse comme ça »).

Une décision finale par ligne, sans le raisonnement : offres aux agents libres, prolongations (accepter ou relancer), joueurs à repérer par scout
avec leur numéro de draft. Lecture seule : aucune offre n'est faite.

Seuils des prolongations (l'agent propose, on accepte ou on relance) :
- moins de l'âge de départ l'an prochain et potentiel max au niveau d'un titulaire : accepter jusqu'à sa première demande, 5 ans au plus ;
- potentiel max sous la note des remplaçants : ne pas prolonger ;
- sinon (vétéran ou joueur plafonné) : au plus le salaire actuel (ou sa première demande si elle est plus basse), 2 ans au plus ;
  négociation pas commencée : la lancer seulement si la fiche de saison le garde faute de jeune prêt.
Recrues : 21 ans au plus, ELC possible, d'abord les postes à renforcer, puis note + potentiel max ; 5 offres au plus.
"""
import datetime as dt
import json
import re
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import projection_hockeynation as ph  # noqa: E402
import sql as sqlmod  # noqa: E402

DERNIER_JOUR = 35
MAX_OFFRES = 5
AGE_RECRUE = 21
NOTE_ELC = 69
ANS_JEUNE, ANS_AUTRE = 5, 2

Q_OFFRES = """select x.releve, e->'player'->>'lastname' as nom, (e->'player'->>'age')::int as age, e->'player'->>'id' as id,
 (e->>'salary')::bigint as salaire, coalesce((e->>'elc')::boolean, false) as elc, coalesce((e->'player'->>'goalie')::boolean, false) as gardien
 from (select body, captured_at at time zone 'Europe/Paris' as releve from silver.hn_api where route = '/free-agent-center/free-agent-offers'
 order by captured_at desc limit 1) x left join lateral jsonb_array_elements(x.body) e on true"""
Q_LIBRES = """select distinct on (player_id) player_id::text as id, name as nom, age, rating as note, positions::text as postes,
 gold.hn_potential(skills, talents, rating)::text as pot from silver.hn_market_players
 where source = 'free_agent' and day >= current_date - 4 and age <= 21 order by player_id, day desc"""
Q_ELC = """select distinct on (endpoint) split_part(endpoint, '/', 3) as id, (body->>'salary')::bigint as salaire,
 (body->>'eligible')::boolean as possible from silver.hn_api where route = '/player/:id/free-agent-elc'
 and captured_at > now() - interval '4 days' order by endpoint, captured_at desc"""
Q_NEGOS = """select x.releve, (e->>'firstname') || ' ' || (e->>'lastname') as nom, (e->>'age')::int as age,
 coalesce((e->>'goalie')::boolean, false) as gardien, (e->'contracts'->0->>'salary')::bigint as actuel,
 e->'contractTalk'->>'status' as statut, e->'contractTalk'->>'mood' as humeur,
 (e->'contractTalk'->'logs'->0->>'salary')::bigint as premiere
 from (select body, captured_at at time zone 'Europe/Paris' as releve from silver.hn_api where route = '/club/:id/expiring-players'
 order by captured_at desc limit 1) x, jsonb_array_elements(x.body) e order by (e->>'rating')::int desc, 2"""
Q_CHOIX = """select round as tour, overall_rank as rang from silver.hn_draft_picks
 where day = (select max(day) from silver.hn_draft_picks) order by overall_rank"""
Q_POTENTIEL = "select name as nom, pot_max from gold.hn_player_potential"
Q_SCOUTS = """select scout, rang, joueur from gold.hn_scout_targets where categorie = 'A poste + nation' and coalesce(rapports, 0) = 0
 order by scout, rang"""
Q_MARGE = "select cap_space from silver.hn_cap_now order by captured_at desc limit 1"


def _lire(requete):
    cols, rows = sqlmod.executer(f"select * from ({requete}) q")
    return [dict(zip(cols, r)) for r in rows]


Q_REFUS = """select x->>'content' as contenu, (select jsonb_object_agg(l->>'name', l->>'text') from jsonb_array_elements(x->'links') l)::text as liens
 from (select body from silver.hn_api where route = '/club/:id/news' order by captured_at desc limit 1) n,
 jsonb_array_elements(case when jsonb_typeof(n.body) = 'array' then n.body else n.body->'news' end) x
 where x->>'content' like '%rejected your offer%' and (x->>'date')::timestamptz > now() - interval '2 days'"""


def lire_refus():
    return _lire(Q_REFUS)


def lignes_refus(refus):
    """29/12 (utilisateur : « corrige ta grossière erreur ») : une offre refusée se dit, avec où la personne est partie."""
    rangs = []
    for r in refus:
        liens = r["liens"] if isinstance(r["liens"], dict) else json.loads(r["liens"] or "{}")
        role = re.search(r"rejected your offer(?: as (Head Coach|Assistant Coach))?", r["contenu"] or "")
        poste = {"Head Coach": "Head coach", "Assistant Coach": "Assistant"}.get(role.group(1) if role else None, "Joueur")
        rangs.append(f"| {liens.get('coach') or liens.get('player') or 'inconnu'} | {poste} des {liens.get('team1', '?')} | {liens.get('team2', '?')} |")
    if not rangs:
        return []
    return ["### Offres refusées", "", "| Qui | Ton offre | Parti chez |", "|---|---|---|"] + rangs + [""]


def banniere_refus(refus):
    return [f"🟥 {len(refus)} offre(s) refusée(s) : nouvelles propositions plus bas, rien n'est pris.", ""] if refus else []


def huaraz_fait(texte, deja, nom):
    """« Tout fait pour <équipe> » au registre : ni programme ni page de match redemandés."""
    return deja(texte.lower(), "equipe", {"equipe": ((nom.lower(), "tout fait"),)})  # le registre est lu en minuscules


def lire():
    """Données de la routine, lues en base."""
    R = ph.reglages()
    joueurs = ph.effectif_base()
    annees = [ph.annee(joueurs, n, R) for n in range(R["saisons"] + 1)]
    marge = _lire(Q_MARGE)
    return {"R": R, "annees": annees, "joueurs": joueurs, "marge": marge[0]["cap_space"] if marge else None,
            "offres": _lire(Q_OFFRES), "libres": _lire(Q_LIBRES), "elc": {x["id"]: x for x in _lire(Q_ELC)},
            "choix": _lire(Q_CHOIX), "tournoi": _lire(Q_TOURNOI), "negos": _lire(Q_NEGOS), "potentiel": {x["nom"]: x["pot_max"] for x in _lire(Q_POTENTIEL)}, "scouts": _lire(Q_SCOUTS)}


# relevés à refaire chaque jour jusqu'au jour 35 : ils changent à chaque échéance du jeu (réponses, Frenzy), quel que soit leur âge
EXPORTS_JOUR = [("Free Agent Center", "/free-agent-center/free-agent-offers", "onglet de tes offres, et les places libres"),
                ("Coach Center", "/coach-center/search", "réponses des coachs"),
                ("Contract talks", "/club/:id/expiring-players", "prolongations : accepter ou relancer"),
                ("News du club", "/club/:id/news", "réponses et scouting, parus à 09:00"),
                ("Roster", "/team/:id/roster", "les 4 équipes"),
                ("Salary cap", "/office/salary-cap-overview", "marge après signatures")]
POURQUOI = [("programme", "matchs passés sans résultat"), ("page du match", "bilan du match"), ("Matchs", "résultats des matchs"),
            ("Lineups", "lineup en place"), ("Draft class", "cibles des scouts"), ("Scouting staff", "scouts en poste"),
            ("Scouting budget", "nombre de scouts"), ("Club finances", "salaires et plafond"), ("Coaching staff", "coachs en poste"),
            ("Training", "entraînement saisi"), ("Roster", "effectif")]
COACH = re.compile(r"^((?:Head coach|Assistant) \S+) : (.+?) \((\d+) ans[^)]*\) à la place de (.+?) \(\d+\) : gain ([+−-]?\d+)(.*)$")


def tableau_exports(a_faire, releves, today):
    """29/12 (utilisateur : « les exports propres, avec une belle mise en forme ») : un tableau, l'échéance la plus proche devant.
    releves : {route: date-heure de Paris} ; today : ligne de gold.hn_today."""
    if not a_faire:
        return ["Exports à faire : aucun", ""]
    fin = None
    if today.get("next_event") == "frenzy" and today.get("next_event_paris"):
        fin = dt.datetime.fromisoformat(str(today["next_event_paris"])[:19]) - dt.timedelta(hours=1)
    ordre = [e for e, _, _ in EXPORTS_JOUR]
    infos = {e: (route, pourquoi) for e, route, pourquoi in EXPORTS_JOUR}
    out = ["## Exports à faire", "", "| Écran | Pourquoi | Avant | Dernier relevé |", "|---|---|---|---|"]
    pas_urgent = {"Contract talks"}  # 29/12 (utilisateur : « contract talks, c'est pas tout de suite »)
    for ecran in sorted(a_faire, key=lambda e: 100 if e in pas_urgent else ordre.index(e) if e in ordre else len(ordre)):
        route, pourquoi = infos.get(ecran, (None, next((p for mot, p in POURQUOI if mot.lower() in ecran.lower()), "")))
        r = releves.get(route) if route else None
        avant = f"**{fin:%H:%M}**" if fin and ecran == "Free Agent Center" else "pas urgent" if ecran in pas_urgent else "aujourd'hui"
        out.append(f"| {ecran[:1].upper() + ecran[1:]} | {pourquoi} | {avant} | {f'{r:%d/%m %H:%M}' if r else '—'} |")
    return out + [""]


def _etat(reste):
    return "offre faite" if "déclarée faite" in reste else "**à offrir**"


Q_TOURNOI = """select to_char(g.scheduled_at at time zone 'Europe/Paris', 'DD/MM HH24:MI') as quand,
 g.teams->'home'->>'id' = '18f5fa55-a9ae-4ece-ba1c-a2866ff8d280' as dom, g.home, g.away, g.home_score, g.away_score, g.my_result,
 (d.teams->'home'->'stats'->>'shots')::int as tirs_dom, (d.teams->'away'->'stats'->>'shots')::int as tirs_ext,
 (d.teams->'home'->'stats'->>'ppAttempts')::int as av_dom, (d.teams->'away'->'stats'->>'ppAttempts')::int as av_ext, b.bav_dom, b.bav_ext
 from silver.hn_games g left join silver.hn_game_detail d using (game_id)
 left join lateral (select count(*) filter (where s->>'teamId' = d.teams->'home'->>'id') as bav_dom, count(*) filter (where s->>'teamId' = d.teams->'away'->>'id') as bav_ext
 from jsonb_array_elements(case when jsonb_typeof(d.summary->'scoring') = 'array' then d.summary->'scoring' else '[]'::jsonb end) s where s->>'strength' = 'PP') b on true
 where g.my_result is not null and g.scheduled_at > now() - interval '7 days'
 and '18f5fa55-a9ae-4ece-ba1c-a2866ff8d280' in (g.teams->'home'->>'id', g.teams->'away'->>'id') order by g.scheduled_at"""
ECART_BUT = (0.5, 1.0)  # poids en buts contre la moyenne pour nommer la première cause, puis la deuxième


def moyennes_match(tous):
    """Réussite au tir, supériorité et infériorité moyennes de tous les matchs en base (requête « tous » : une ligne par équipe-match)."""
    tirs, avec = sum(m["tn"] or 0 for m in tous), [m for m in tous if m.get("ppn") is not None and m.get("ppe") is not None]
    sup, inf = sum(m["ppn"] for m in avec), sum(m["ppe"] for m in avec)
    if not tirs:
        return None
    return {"reussite": sum(m["bn"] or 0 for m in tous) / tirs, "sup": sum(m["ppgn"] for m in avec) / sup if sup else None,
            "inf": 1 - sum(m["ppge"] for m in avec) / inf if inf else None, "n": len(tous) // 2}


def lecture(gagne, buts, tirs, sup, inf, moy):
    """29/12 (utilisateur : « dominés aux tirs, ça n'explique rien ») : ce qui a fait gagner ou perdre, puis les chiffres du match.
    buts, tirs : (nous, eux) ; sup, inf : (buts, avantages) pour nous et contre nous. Le poids d'une cause se compte en buts contre la moyenne."""
    pct = lambda a, b: f"{round(100 * a / b)} %" if b else "—"  # noqa: E731
    causes = []
    if moy:
        r = moy["reussite"]
        causes = [("à la finition", buts[0] - r * tirs[0]), ("par le gardien" if gagne else "dans le but", r * tirs[1] - buts[1]),
                  ("par le nombre de tirs" if gagne else "par trop de tirs laissés", r * (tirs[0] - tirs[1]))]
        if None not in (sup[1], moy["sup"]):
            causes.append(("en supériorité", sup[0] - moy["sup"] * sup[1]))
        if None not in (inf[1], moy["inf"]):
            causes.append(("en infériorité", (1 - moy["inf"]) * inf[1] - inf[0]))
        causes = sorted(((p if gagne else -p, c) for c, p in causes), reverse=True)[:2]
        causes = [c for (p, c), seuil in zip(causes, ECART_BUT) if p >= seuil]
    titre = " ".join(["gagné" if gagne else "perdu", " et ".join(causes) or ("sans écart net" if moy else "")]).strip()
    parts = [f"réussite au tir {pct(buts[0], tirs[0])} contre {pct(buts[1], tirs[1])}", f"gardien {pct(tirs[1] - buts[1], tirs[1])} d'arrêts"]
    if sup[1] is None or inf[1] is None:
        parts.append("supériorité et infériorité absentes de la page")
    else:
        parts += [f"supériorité {sup[0]} sur {sup[1]}"] if sup[1] else []
        parts += [f"infériorité tenue {inf[1] - inf[0]} sur {inf[1]}"] if inf[1] else []
    return f"{titre} : " + ", ".join(parts)


def ligne_moyennes(moy):
    """Repères de la colonne Lecture."""
    if not moy:
        return "Moyenne de tous les matchs non lue à ce passage."
    pct = lambda x: "—" if x is None else f"{round(100 * x)} %"  # noqa: E731
    return (f"Moyenne de {moy['n']} matchs : réussite au tir {pct(moy['reussite'])}, gardien {pct(1 - moy['reussite'])} d'arrêts, "
            f"supériorité {pct(moy['sup'])}, infériorité tenue {pct(moy['inf'])}.")


def tournoi(matchs, moy=None):
    """29/12 (utilisateur : « on n'analyse pas les défaites, les victoires ») : chaque match de Huaraz Lamas des 7 derniers jours."""
    if not matchs:
        return []
    out = [f"### Huaraz Lamas : {sum(m['my_result'] == 'W' for m in matchs)} V, {sum(m['my_result'] == 'L' for m in matchs)} D sur 7 jours",
           "", ligne_moyennes(moy), "", "| Match | Adversaire | Résultat | Tirs (nous - eux) | Lecture |", "|---|---|---|---|---|"]
    for m in matchs:
        n, e = ("dom", "ext") if m["dom"] else ("ext", "dom")
        nous, eux = (m["home_score"], m["away_score"]) if m["dom"] else (m["away_score"], m["home_score"])
        t = (m[f"tirs_{n}"], m[f"tirs_{e}"])
        res = "Victoire" if m["my_result"] == "W" else "Défaite"
        score = f" {nous}-{eux}" if nous is not None and eux is not None else ""
        if None in t or not score:
            tirs, dit = "—", "page du match absente : à exporter"
        else:
            tirs = f"{t[0]} - {t[1]}"
            dit = lecture(m["my_result"] == "W", (nous, eux), t, (m.get(f"bav_{n}"), m.get(f"av_{n}")), (m.get(f"bav_{e}"), m.get(f"av_{e}")), moy)
        out.append(f"| {m['quand']} | {m['away'] if m['dom'] else m['home']} | {res}{score} | {tirs} | {dit} |")
    return out + [""]


def tableau_coachs(lignes):
    """(tableau des lignes de coachs, les autres lignes)."""
    rangs, autres, releve = [], [], None
    for x in lignes:
        m = COACH.match(x)
        if not m:
            autres.append(x)
            continue
        poste, prendre, age, sortant, gain, reste = m.groups()
        releve = releve or (r.group(1) if (r := re.search(r"relevé du ([\d/ :]+)", reste)) else None)
        rangs.append(f"| {poste} | {prendre} | {age} | {sortant} | {gain} | {_etat(reste)} |")
    if not rangs:
        return [], autres
    return ([f"### Coachs" + (f" (relevé du {releve})" if releve else ""), "", "| Poste | Prendre | Âge | À la place de | Gain | État |",
             "|---|---|---|---|---|---|"] + rangs + [""]), autres


def au_mieux(executer, requete, delai):
    """Résultat de la requête, ou None si elle échoue ou dépasse delai secondes (information de confort)."""
    boite = []

    def lire_une():
        try:
            boite.append(executer(requete))
        except (Exception, SystemExit):  # noqa: BLE001 - l'absence se voit à la ligne manquante
            pass
    fil = threading.Thread(target=lire_une, daemon=True)
    fil.start()
    fil.join(delai)
    return boite[0] if boite else None


def en_morceaux(executer, grosse, n=3, ensemble=3, delai=15):
    """29/12 : à dix requêtes à la fois, chacune dépassait les 20 s de public.sql_ro (une à une : 1 à 9 s). Au plus `ensemble`
    requêtes en même temps, et « divers » part en paquets ; la taille de la base, lourde et non décisive, est lue en dernier,
    delai secondes au plus."""
    porte = threading.Semaphore(ensemble)

    def une(requete):
        with porte:
            return executer(requete)

    def lire_morceaux(requete):
        if requete != grosse:
            return une(requete)
        branches = grosse.split("\nunion all ")
        lourdes = [b for b in branches if "gold.base_taille" in b]
        autres = [b for b in branches if b not in lourdes]
        parts = [une(p) for p in ["\nunion all ".join(autres[i::n]) for i in range(n) if autres[i::n]]]
        parts += [r for b in lourdes if (r := au_mieux(executer, b, delai))]
        return parts[0][0], [r for _, rows in parts for r in rows]
    return lire_morceaux


def a_cote(executer, requetes, delai=15, ensemble=2):
    """29/12 : lectures nouvelles, lancées à côté de celles du plan (`ensemble` à la fois, `delai` secondes en tout). Rend une fonction
    qui attend la fin et donne {nom: résultat, ou None si la lecture a échoué ou traîné} : le plan sort dans tous les cas."""
    lire_une, boite, limite = en_morceaux(executer, None, ensemble=ensemble), {}, time.monotonic() + delai

    def une(nom, requete):
        boite[nom] = au_mieux(lire_une, requete, delai)
    fils = [threading.Thread(target=une, args=x, daemon=True) for x in requetes.items()]
    for f in fils:
        f.start()

    def attendre():
        for f in fils:
            f.join(max(0.0, limite - time.monotonic()) + 0.2)
        return {nom: boite.get(nom) for nom in requetes}
    return attendre


def non_fiable(donnees, jour):
    """29/12 : sans la requête « divers », le plan sortait « jour ? » et des tableaux faux : on le dit et on ne montre rien d'autre."""
    if donnees.get("divers") is not None:
        return None
    return (f"# Que faire — Hockey Nation — {jour:%d/%m/%Y}\n\n🟥 Plan non fiable : la base n'a pas répondu. "
            "Relance le passage, ne saisis rien d'après celui-ci.")


def resume_lineup(texte, cases, attend, jour_match, jour):
    """(texte, cases). Match lointain et mouvements en attente : une ligne avec le lien, jamais le tableau des cases
    (29/12 : il restait affiché, annoncé à tort « en une ligne »)."""
    if not (texte and attend and jour_match and (jour_match - jour).days > 1):
        return texte, cases
    lien = re.search(r"\[[^\]]*\]\([^)]*\)", texte.split("\n", 1)[0])
    return ("Rien à changer aujourd'hui : elle sera recalculée après les signatures." + (f" Fiche : {lien.group(0)}" if lien else "")), None


def exports_du_jour(releves, jour_saison, maintenant):
    """[(priorité, action, écran)] : écrans pas relevés aujourd'hui, jusqu'au jour 35. releves : {route: date-heure de Paris}."""
    if not releves or not isinstance(jour_saison, int) or jour_saison > DERNIER_JOUR:
        return []
    out = []
    for ecran, route, pourquoi in EXPORTS_JOUR:
        r = releves.get(route)
        if r is None or r.date() < maintenant.date():
            vu = f"relevé du {r:%d/%m %H:%M}" if r else "jamais relevé"
            out.append(("🟥 URGENT", f"Exporte {ecran} ({vu}) — {pourquoi}", ecran))
    return out


def mouvements_en_attente(offres):
    """Des offres aux agents libres sont en cours : l'effectif va changer, l'entraînement attend (utilisateur, 28/12)."""
    return any(o["nom"] for o in offres)


def faits_recents(lire, jour, jours=3):
    """Déclarations des derniers jours : une offre faite hier attend encore sa réponse aujourd'hui. lire(jour) rend le texte du registre."""
    return [x for n in range(jours) for x in lire(jour - dt.timedelta(days=n)).splitlines()]


def filtrer_decisions(lignes, debut):
    """Les tableaux de début de saison tranchent déjà agents libres et négociations : pas de seconde version sous « Décisions »."""
    return [x for x in lignes if not (debut and x.startswith(("Négociations", "Agent libre")))]


def quand(releve):
    """« 2026-12-28T22:54… » ou « 2026-12-28 22:54:00 » -> « 28/12 22:54 »."""
    s = str(releve)
    return f"{s[8:10]}/{s[5:7]} {s[11:16]}"


def argent(n):
    return f"{int(n):,}".replace(",", " ") + " $"


def _vrai(v):
    return str(v).lower() in ("t", "true")


def _pot_max(texte):
    m = re.search(r"(\d+)\)", str(texte or ""))
    return int(m.group(1)) if m else None


def postes_a_renforcer(annees, R):
    """Postes PRO où au moins la moitié des places manquent au bout de la projection."""
    return {p for p, par_an in ph.besoins(annees, R) if par_an[-1] * 2 >= ph.QUOTA[p]}


def candidats(d):
    """Agents libres à qui offrir un ELC, meilleurs d'abord."""
    deja = {o["id"] for o in d["offres"] if o["nom"]}
    besoin = postes_a_renforcer(d["annees"], d["R"])
    res = []
    for j in d["libres"]:
        pot, elc = _pot_max(j["pot"]), d["elc"].get(j["id"])
        if j["id"] in deja or j["age"] > AGE_RECRUE or pot is None or j["note"] is None or j["note"] > NOTE_ELC or pot < d["R"]["niveau_pro"]["titulaire"]:
            continue
        if elc and not _vrai(elc["possible"]):
            continue
        postes = re.findall(r"[A-Z]+", str(j["postes"]))
        res.append({**j, "pot_max": pot, "postes": postes, "salaire": elc["salaire"] if elc else None, "besoin": bool(besoin & set(postes))})
    res.sort(key=lambda j: (not j["besoin"], -(j["note"] + j["pot_max"]), j["age"], j["nom"]))
    return res


def recrues(d):
    """Les candidats qui tiennent dans les offres encore libres."""
    return candidats(d)[:max(0, MAX_OFFRES - len({o["id"] for o in d["offres"] if o["nom"]}))]


def _fiche_recrue(j):
    return f"{j['nom']} ({'/'.join(j['postes'])}, {j['age']} ans, {j['note']}, max {j['pot_max']})"


def ligne_choix(choix):
    """29/12 : « il me demande un 1er » : le 1er tour est le n° 2 de la draft, ça se dit."""
    if not choix:
        return []
    return ["Tes choix de draft : " + " · ".join(f"{'1er' if c['tour'] == 1 else str(c['tour']) + 'e'} tour = n° {c['rang']}" for c in choix), ""]


def lignes_offres(d):
    offres = [o for o in d["offres"] if o["nom"]]
    out = [f"### Agents libres : {len(offres)} offres sur {MAX_OFFRES} en cours"
           + (f" (relevé du {quand(d['offres'][0]['releve'])})" if d["offres"] else " (offres jamais relevées)"), "",
           "| État | Joueur | Montant |", "|---|---|---|"]
    out += [f"| faite | {o['nom']} | {'ELC ' if _vrai(o['elc']) else ''}{argent(o['salaire'])} |" for o in offres]
    libres = recrues(d)
    montant = lambda j: "ELC " + argent(j["salaire"]) if j["salaire"] else "ELC à lire à l’écran"  # noqa: E731
    out += [f"| à offrir | {_fiche_recrue(j)} | {montant(j)} |" for j in libres]
    # 29/12 (utilisateur : « c'est tout en même temps ») : jamais de relève « si une offre est refusée »
    out += ["", "Frenzy : toutes les offres se résolvent en même temps à la fin ; une offre faite n'est pas remplacée."]
    if d["marge"] is None:
        return out + ["", "Marge : absente de la base."]
    reste = d["marge"] - sum(o["salaire"] for o in offres)
    out += ["", f"Marge {argent(d['marge'])} ; les offres ne comptent qu'à la signature."]
    if reste < 0:
        bas = [o for o in offres if _vrai(o["elc"]) and o["age"] <= AGE_RECRUE]
        apres = reste + sum(o["salaire"] for o in bas)
        out.append(f"Si tout signe : {argent(reste)}. Descends en U21 avant le prochain match PRO : {', '.join(o['nom'] for o in bas) or 'aucun ELC à descendre'}"
                   f" (marge {argent(apres)}{'' if apres >= 0 else ', encore négative'}).")
    return out


def decision(n, d):
    """Décision finale pour une prolongation."""
    R = d["R"]
    pot = d["potentiel"].get(n["nom"])
    pot = None if pot in (None, "") else int(pot)
    jeune = n["age"] + 1 < R["age_depart"] and pot is not None and pot >= R["niveau_pro"]["titulaire"]
    if pot is not None and pot < R["niveau_pro"]["fond"]:
        return "ne pas prolonger"
    plafond, ans = (n["premiere"], ANS_JEUNE) if jeune else (min(x for x in (n["actuel"], n["premiere"]) if x) if n["actuel"] or n["premiere"] else None, ANS_AUTRE)
    if not n["statut"]:
        attente = [o["nom"] for o in d["offres"] if o["nom"] and _vrai(o["gardien"]) and not _vrai(o["elc"])]
        if _vrai(n["gardien"]) and attente:
            return f"attends la réponse de {attente[0]}"
        garder = {v["nom"] for v, _ in ph.a_garder(d["annees"], d["joueurs"], R)}
        if not (jeune or n["nom"] in garder):
            return "ne pas lancer"
        return "à lancer" + (f" : {argent(plafond)} au plus, {ans} ans au plus" if plafond else "")
    if plafond is None:
        return "montant pas lu : exporte Contract talks"
    suite = "arrête de relancer et demande-moi" if n["humeur"] not in (None, "", "happy") else "sinon relance"
    return f"accepte si {argent(plafond)} au plus et {ans} ans au plus, {suite}"


def lignes_negos(d):
    if not d["negos"]:
        return ["### Prolongations", "", "Jamais relevées : exporte Contract talks."]
    return [f"### Prolongations (relevé du {quand(d['negos'][0]['releve'])})", "", "| Joueur | Décision |", "|---|---|"] + [
        f"| {n['nom']} | {decision(n, d)} |" for n in d["negos"]]


def lignes_scouts(d):
    par = {}
    for x in d["scouts"]:
        par.setdefault(x["scout"], []).append(f"n° {x['rang']} {x['joueur']}")
    if not par:
        return ["### Scouts", "", "Plus aucun joueur du bon poste et du bon pays à voir."]
    return ["### Scouts : joueurs à voir, avec leur numéro de draft", "", "| Scout | Dans l'ordre |", "|---|---|"] + [
        f"| {s} | {', '.join(v)} |" for s, v in par.items()]


def section(d):
    """Lignes du que-faire, jusqu'au jour 35."""
    trop = ph.phrase_en_trop(d["annees"])
    return ["## Début de saison", ""] + lignes_offres(d) + [""] + lignes_negos(d) + [""] + ligne_choix(d.get("choix")) + lignes_scouts(d) + [""] + tournoi(d.get("tournoi"), d.get("moyennes")) + ([""] + [trop] if trop else []) + [""]

"""Routine de début de saison Hockey Nation, jusqu'au jour 35 (28/12, utilisateur : « code tout ça pour que la prochaine fois on fasse comme ça »).

Une décision finale par ligne, sans le raisonnement : offres aux agents libres, réponse à chaque contre-offre reçue (accepte, refuse ou relance à X).
30/12 (utilisateur) : tant qu'aucune contre-offre n'est en base, les prolongations restent au détail ; les scouts ont une seule liste, dans
aujourdhui_hockeynation. Lecture seule : aucune offre n'est faite.

Seuils des prolongations (l'agent demande, on accepte, on relance ou on refuse) :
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
import fraicheur  # noqa: E402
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
 gold.hn_potential(skills, talents, rating)::text as pot, day::text as vu from silver.hn_market_players
 where source = 'free_agent' and day >= current_date - 4 and age <= 21 order by player_id, day desc"""
Q_ELC = """select distinct on (endpoint) split_part(endpoint, '/', 3) as id, (body->>'salary')::bigint as salaire,
 (body->>'eligible')::boolean as possible from silver.hn_api where route = '/player/:id/free-agent-elc'
 and captured_at > now() - interval '4 days' order by endpoint, captured_at desc"""
Q_NEGOS = """select x.releve, (e->>'firstname') || ' ' || (e->>'lastname') as nom, (e->>'age')::int as age,
 coalesce((e->>'goalie')::boolean, false) as gardien, (e->'contracts'->0->>'salary')::bigint as actuel,
 e->'contractTalk'->>'status' as statut, e->'contractTalk'->>'mood' as humeur,
 (e->'contractTalk'->'logs'->0->>'salary')::bigint as premiere, (e->'contractTalk'->>'salary')::bigint as demande, (e->'contractTalk'->>'years')::int as ans,
 case when jsonb_typeof(e->'contractTalk'->'logs') = 'array' then jsonb_array_length(e->'contractTalk'->'logs') end as tours
 from (select body, captured_at at time zone 'Europe/Paris' as releve from silver.hn_api where route = '/club/:id/expiring-players'
 order by captured_at desc limit 1) x, jsonb_array_elements(x.body) e order by (e->>'rating')::int desc, 2"""
Q_CHOIX = """select round as tour, overall_rank as rang from silver.hn_draft_picks
 where day = (select max(day) from silver.hn_draft_picks) order by overall_rank"""
Q_POTENTIEL = "select name as nom, pot_max from gold.hn_player_potential"
Q_MARGE = "select cap_space from silver.hn_cap_now order by captured_at desc limit 1"


def _lire(requete):
    cols, rows = sqlmod.executer(f"select * from ({requete}) q")
    return [dict(zip(cols, r)) for r in rows]


_NEWS = """(select body from silver.hn_api where route = '/club/:id/news' order by captured_at desc limit 1) n,
 jsonb_array_elements(case when jsonb_typeof(n.body) = 'array' then n.body when jsonb_typeof(n.body->'data') = 'array' then n.body->'data' else n.body->'news' end) x"""
_DATE = """to_char((x->>'date')::timestamptz at time zone 'Europe/Paris', 'YYYY-MM-DD"T"HH24:MI:SS') as quand"""
Q_REFUS = f"""select x->>'content' as contenu, (select jsonb_object_agg(l->>'name', l->>'text') from jsonb_array_elements(x->'links') l)::text as liens, {_DATE}
 from {_NEWS} where x->>'content' like '%rejected your offer%' and (x->>'date')::timestamptz > now() - interval '2 days'"""
# 30/12 : une News de contrat qui cite un joueur ; reponses() ne garde que nos joueurs en fin de contrat
Q_REPONSES = f"""select x->>'content' as contenu, (x->'links')::text as liens, {_DATE}
 from {_NEWS} where (x->>'date')::timestamptz > now() - interval '10 days'"""


def lire_reponses():
    """[{joueur, quand}] des News de contrat. Le tri se fait ici : en SQL, le pare-feu refusait la requête (403) et tout le début de saison tombait."""
    return [{"joueur": " ; ".join(l["text"] for l in json.loads(r["liens"] or "[]") if str(l.get("name", "")).startswith("player")), "quand": r["quand"]}
            for r in _lire(Q_REPONSES) if re.search("contract|extension|your offer|agent", str(r["contenu"]), re.I)]


def lire_refus():
    """[{nom, role, de, vers, quand}] : les offres refusées dans les News des deux derniers jours."""
    return [refus_de(r) for r in _lire(Q_REFUS)]


def refus_de(r):
    liens = r["liens"] if isinstance(r["liens"], dict) else json.loads(r["liens"] or "{}")
    role = re.search(r"rejected your offer(?: as (Head Coach|Assistant Coach))?", r["contenu"] or "")
    return {"nom": liens.get("coach") or liens.get("player") or "inconnu", "role": {"Head Coach": "Head coach", "Assistant Coach": "Assistant"}.get(role.group(1) if role else None, "Joueur"),
            "de": liens.get("team1", "?"), "vers": liens.get("team2", "?"), "quand": r.get("quand")}


def lignes_refus(refus):
    """29/12 (utilisateur : « corrige ta grossière erreur ») : une offre refusée se dit, avec où la personne est partie."""
    if not refus:
        return []
    return ["### Offres refusées", "", "| Qui | Ton offre | Parti chez |", "|---|---|---|"] + [
        f"| {r['nom']} | {r['role']} des {r['de']} | {r['vers']} |" for r in refus] + [""]


def banniere_refus(refus):
    """30/12 : les refus reçus, en une ligne, dite une fois ; ce qu'il faut faire ensuite est dans les exports (Coach Center) ou les coachs proposés."""
    dit = [f"{mot} {', '.join(r['nom'].split()[-1] for r in v)}" for mot, v in (("coachs", [r for r in refus if r["role"] != "Joueur"]),
                                                                              ("agents libres", [r for r in refus if r["role"] == "Joueur"])) if v]
    return [f"Refus reçus : {' ; '.join(dit)}", ""] if dit else []


def reponses(negos, nouvelles):
    """30/12 (utilisateur : « dans les News il n'y a pas « le joueur a répondu à votre offre », donc tu ne demandes pas ») : nos joueurs en fin de
    contrat cités par une News de contrat plus récente que le dernier relevé de Contract talks."""
    return [n["nom"] for n in negos if any(x["joueur"] and n["nom"].split(" ", 1)[-1] in x["joueur"] and _heure(x["quand"]) > _heure(n["releve"]) for x in nouvelles or [])]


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
            "choix": _lire(Q_CHOIX), "tournoi": _lire(Q_TOURNOI), "negos": _lire(Q_NEGOS), "nouvelles": lire_reponses(), "potentiel": {x["nom"]: x["pot_max"] for x in _lire(Q_POTENTIEL)}}


# relevés du plan, dans l'ordre du tableau ; quand chacun se demande : exports_du_jour (30/12, utilisateur : « roster, est-ce nécessaire chaque jour ? »)
LIBRES, RECHERCHE = "Free Agent Center", "/free-agent-center/search"
CONTRATS = ("Contract talks", "Salary cap")
CONTRATS_PUIS = "Contract talks, puis Salary cap"  # 30/12 (utilisateur) : une seule ligne
EXPORTS_JOUR = [("News du club", "/club/:id/news", "réponses, scouting et entraînements"),
                ("Coach Center", "/coach-center/search", "coachs libres à choisir"),
                ("Contract talks", "/club/:id/expiring-players", "fins de contrat de la saison"),
                ("Salary cap", "/office/salary-cap-overview", "marge après signatures"),
                ("Roster", "/team/:id/roster", "les 4 équipes à jour"),
                (LIBRES, "/free-agent-center/free-agent-offers", "tes offres et les places libres")]
ROUTES = {e: r for e, r, _ in EXPORTS_JOUR}
POURQUOI = [("Roster Huaraz", "effectif de 30 jours ou plus"), ("Roster Islande", "effectif de la sélection"),
            ("page de joueur", "joueur demandé en échange"), ("page du match", "résultat et analyse, demandé une seule fois"), ("programme", "prochains matchs"), ("Matchs", "résultats des matchs"),
            ("Lineups", "lineup en place"), ("Draft class", "cibles des scouts"), ("Scouting staff", "scouts en poste"),
            ("Scouting budget", "nombre de scouts"), ("Club finances", "salaires et plafond"), ("Coaching staff", "coachs en poste"),
            ("Training", "entraînement saisi"), ("Roster", "effectif")]
COACH = re.compile(r"^((?:Head coach|Assistant) \S+) : (.+?) \((\d+) ans[^)]*\) à la place de (.+?) \(\d+\) : gain ([+−-]?\d+)(.*)$")


def _heure(x):
    return x.replace(tzinfo=None) if isinstance(x, dt.datetime) else dt.datetime.fromisoformat(str(x)[:19].replace(" ", "T"))


def frenzy(today):
    """(fermeture des offres, fin de la Frenzy) à l'heure de Paris, ou None. La base donne l'échéance tant qu'elle est devant ; ensuite elle se
    compte depuis le jour 1. 30/12 (utilisateur : « avant 20 h ? on est à minuit ») : c'est une date, pas une heure seule."""
    regle = fraicheur.config("hockeynation")["frenzy"]
    jour1 = _heure(f"{str(today['day1'])[:10]}T00:00:00") if today.get("day1") else None
    fin = _heure(today["next_event_paris"]) if today.get("next_event") == "frenzy" and today.get("next_event_paris") else None
    if jour1 and (fin is None or fin < jour1):
        fin = dt.datetime.combine(jour1.date() + dt.timedelta(days=regle["jour"] - 1), dt.time.fromisoformat(regle["heure"]))
    return (fin - dt.timedelta(hours=regle["offres_ferment_h"]), fin) if fin else None


def agents_libres_dus(releves, today, maintenant):
    """Pourquoi demander Free Agent Center maintenant ; None : pas maintenant. Chaque jour jusqu'à la fermeture des offres de la Frenzy, une fois
    après elle, puis une fois par semaine."""
    f, recherche = frenzy(today), releves.get(RECHERCHE)
    if f and maintenant < f[0]:
        offres = releves.get(ROUTES[LIBRES])
        return "tes offres et les places libres" if offres is None or offres.date() < maintenant.date() else None
    if f and maintenant < f[1]:
        return None
    if f and (recherche is None or recherche < f[1]):
        return "agents libres restants après la Frenzy"
    if recherche is None or (maintenant.date() - recherche.date()).days >= fraicheur.config("hockeynation")["agents_libres_tous_les_j"]:
        return "nouveaux agents libres et prix demandés"
    return None


def _infos(ecran, releves, today, maintenant, ouverts=None):
    """(pourquoi, échéance à venir ou None, dernier relevé ou None) d'un écran. « A, puis B » : le plus vieux des deux relevés."""
    if pourquoi := (ouverts or {}).get({"Coach Center": "coachs", CONTRATS_PUIS: "reponses"}.get(ecran)):  # 30/12 : la raison du jour
        _, limite, r = _infos(ecran, releves, today, maintenant)
        return pourquoi if isinstance(pourquoi, str) else f"{', '.join(n.split(' ', 1)[-1] for n in pourquoi)} : réponse à ton offre", limite, r
    f = frenzy(today)
    avant = bool(f and maintenant and maintenant < f[0])
    if ecran == LIBRES:
        pourquoi = maintenant and agents_libres_dus(releves, today, maintenant) or EXPORTS_JOUR[-1][2]
        return pourquoi, f[0] if avant else None, releves.get(ROUTES[LIBRES] if avant else RECHERCHE)
    if ecran == CONTRATS_PUIS:
        deux = [releves.get(ROUTES[e]) for e in CONTRATS]
        return _infos(CONTRATS[0], releves, today, maintenant)[0], None, None if None in deux else min(deux)
    pourquoi = next((p for e, _, p in EXPORTS_JOUR if e == ecran), None) or next((p for mot, p in POURQUOI if mot.lower() in ecran.lower()), "")
    return pourquoi, None, releves.get(ROUTES.get(ecran)) or next((r for k, r in releves.items() if k.startswith(ecran)), None)


def tableau_exports(a_faire, releves, today, maintenant=None, ouverts=None):
    """29/12 (utilisateur : « les exports propres, avec une belle mise en forme ») : un tableau, la seule vraie échéance devant.
    releves : {route ou écran: date-heure de Paris} ; today : ligne de gold.hn_today. « Avant » = « aujourd'hui », ou une échéance à venir avec sa
    date ; une échéance passée ne s'affiche jamais (30/12)."""
    if not a_faire:
        return ["Exports à faire : aucun", ""]
    ordre = [CONTRATS_PUIS if e == CONTRATS[0] else e for e in ROUTES]
    rangs = []
    for ecran in a_faire:
        pourquoi, limite, r = _infos(ecran, releves, today, maintenant, ouverts)
        place = -1 if limite else ordre.index(ecran) if ecran in ordre else ordre.index(CONTRATS_PUIS) if ecran in CONTRATS else len(ordre)
        avant = f"**{limite:%d/%m %H:%M}**" if limite else "aujourd'hui"
        rangs.append((place, f"| {ecran[:1].upper() + ecran[1:]} | {pourquoi} | {avant} | {f'{r:%d/%m %H:%M}' if r else '—'} |"))
    return ["## Exports à faire", "", "| Écran | Pourquoi | Avant | Dernier relevé |", "|---|---|---|---|"] + [
        l for _, l in sorted(rangs, key=lambda x: x[0])] + [""]


def _etat(reste):
    etat = "offre faite" if "déclarée faite" in reste else "**à offrir**"
    plus = re.findall(r"potentiel \d+ contre \d+|retraite dans \d+ saisons?|part à la retraite|repli : [^,]+? \(\d+ ans\)", reste)
    return etat + "".join(f" · {m}" for m in plus)


Q_TOURNOI = """select to_char(g.scheduled_at at time zone 'Europe/Paris', 'DD/MM HH24:MI') as quand,
 g.teams->'home'->>'id' = '18f5fa55-a9ae-4ece-ba1c-a2866ff8d280' as dom, g.home, g.away, coalesce(g.home_score, (d.result->>'homeScore')::int) as home_score,
 coalesce(g.away_score, (d.result->>'awayScore')::int) as away_score, case when (coalesce(g.home_score, (d.result->>'homeScore')::int) > coalesce(g.away_score, (d.result->>'awayScore')::int))
 = (g.teams->'home'->>'id' = '18f5fa55-a9ae-4ece-ba1c-a2866ff8d280') then 'W' else 'L' end as my_result, (d.teams->'home'->'stats'->>'shots')::int as tirs_dom, (d.teams->'away'->'stats'->>'shots')::int as tirs_ext,
 (d.teams->'home'->'stats'->>'ppAttempts')::int as av_dom, (d.teams->'away'->'stats'->>'ppAttempts')::int as av_ext, b.bav_dom, b.bav_ext
 from silver.hn_games g left join silver.hn_game_detail d using (game_id)
 left join lateral (select count(*) filter (where s->>'teamId' = d.teams->'home'->>'id') as bav_dom, count(*) filter (where s->>'teamId' = d.teams->'away'->>'id') as bav_ext
 from jsonb_array_elements(case when jsonb_typeof(d.summary->'scoring') = 'array' then d.summary->'scoring' else '[]'::jsonb end) s where s->>'strength' = 'PP') b on true
 where coalesce(g.home_score, (d.result->>'homeScore')::int) is not null and g.scheduled_at > now() - interval '7 days'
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
            tirs, dit = "—", "page du match pas en base"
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


def exports_du_jour(releves, today, maintenant, ouverts=None):
    """[(priorité, action, écran)] : écrans à relever aujourd'hui, seulement ce qui sert (30/12, utilisateur). releves : {route: date-heure de Paris}.
    - News du club : chaque jour de la saison ; les réponses des coachs et des joueurs y sont.
    Jusqu'au jour 35 seulement :
    - Coach Center : pour choisir de nouveaux coachs (ouverts["coachs"] : la raison), jamais pour lire une réponse ;
    - Contract talks, puis Salary cap (une ligne) : quand les News disent qu'un joueur a répondu (ouverts["reponses"] : ses noms) ;
    - Roster et Salary cap : tant qu'une offre à un agent libre attend ;
    - Free Agent Center : agents_libres_dus.
    Coach Center et Contract talks jamais relevés cette saison : demandés une fois. Un sujet pas lu ne se demande pas (« pas d'export sans preuve »).
    Roster et Lineups PRO d'un match à préparer viennent de la porte de fraîcheur, pas d'ici."""
    jour, ouverts = today.get("season_day"), ouverts or {}
    if not releves or maintenant is None or not isinstance(jour, int):
        return []
    lu = lambda e: releves.get(ROUTES[e])  # noqa: E731
    vieux = lambda e: lu(e) is None or lu(e).date() < maintenant.date()  # noqa: E731
    jour1 = _heure(f"{str(today['day1'])[:10]}T00:00:00") if today.get("day1") else None
    jamais = lambda e: lu(e) is None or jour1 and lu(e) < jour1  # noqa: E731
    debut = jour <= DERNIER_JOUR
    dus = [("News du club", vieux("News du club")), ("Coach Center", debut and (jamais("Coach Center") or ouverts.get("coachs"))),
           (CONTRATS_PUIS, debut and (jamais("Contract talks") or ouverts.get("reponses"))),
           *((e, debut and ouverts.get("agents_libres") and vieux(e)) for e in ("Roster", "Salary cap")),
           (LIBRES, debut and agents_libres_dus(releves, today, maintenant))]
    ecrans = [e for e, du in dus if du]
    out = []
    for e in (x for x in ecrans if not (x == "Salary cap" and CONTRATS_PUIS in ecrans)):
        pourquoi, _, r = _infos(e, releves, today, maintenant, ouverts)
        out.append(("🟥 URGENT", f"Exporte {e} (" + (f"relevé du {r:%d/%m %H:%M}" if r else "jamais relevé") + f") — {pourquoi}", e))
    return out


def pour_demain(releves, today, maintenant, ouverts=None):
    """Écrans que les mêmes règles demanderont demain, si ceux d'aujourd'hui sont faits. Une réponse ou un refus de demain n'est pas connu."""
    ouverts = {k: v for k, v in (ouverts or {}).items() if k == "agents_libres"}
    if not releves or maintenant is None or not isinstance(today.get("season_day"), int):
        return ["News du club"]
    faits = " ; ".join(e for _, _, e in exports_du_jour(releves, today, maintenant, ouverts))
    apres = {**releves, **{r: maintenant for e, r in ROUTES.items() if e in faits}, **({RECHERCHE: maintenant} if LIBRES in faits else {})}
    return [e for _, _, e in exports_du_jour(apres, {**today, "season_day": today["season_day"] + 1}, maintenant + dt.timedelta(days=1), ouverts)]


def _repondues(offres, fin, maintenant):
    """La Frenzy est finie et le relevé des offres date d'avant : elles ont toutes eu leur réponse en même temps."""
    return bool(fin and maintenant and offres and maintenant >= fin[1] and offres[0].get("releve") and _heure(offres[0]["releve"]) < fin[1])


def mouvements_en_attente(offres, fin=None, maintenant=None, roster=None):
    """Des offres aux agents libres sont en cours : l'effectif va changer, l'entraînement attend (utilisateur, 28/12). Offres tranchées par la
    Frenzy : on attend seulement le Roster d'après. fin : frenzy() ; roster : dernier relevé de nos équipes."""
    if not any(o["nom"] for o in offres):
        return False
    return (roster is None or roster < fin[1]) if _repondues(offres, fin, maintenant) else True


def apres_frenzy(d, fin, maintenant, recherche):
    """Offres tranchées par la Frenzy : plus aucune n'est « en cours » ; sans relevé des agents libres depuis, aucune recrue n'est proposée.
    30/12 : après la Frenzy, un agent libre n'est proposé que s'il a été revu depuis."""
    if fin and maintenant and maintenant >= fin[1]:
        d["apres_frenzy"] = fin[1]
        d["libres"] = [j for j in d["libres"] if str(j.get("vu") or "") > fin[1].date().isoformat()]
    if _repondues(d["offres"], fin, maintenant):
        if recherche is None or recherche < fin[1]:
            d["frenzy_finie"] = (fin[1], [o for o in d["offres"] if o["nom"]])
        d["offres"] = [{**d["offres"][0], "nom": None}]
    return d


def sujets_ouverts(d, releves, fin, maintenant):
    """{sujet: ce qui rend l'export utile} pour exports_du_jour."""
    return {"reponses": reponses(d["negos"], d.get("nouvelles")), "agents_libres": mouvements_en_attente(d["offres"], fin, maintenant, releves.get(ROUTES["Roster"]))}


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
    if d.get("frenzy_finie"):
        fin, faites = d["frenzy_finie"]
        return ["### Agents libres : Frenzy finie", "", f"Finie le {fin:%d/%m} à {fin:%H:%M} : {len(faites)} offre(s) faite(s), réponses dans les News. "
                "Nouvelles recrues après l'export Free Agent Center."]
    offres = [o for o in d["offres"] if o["nom"]]
    apres, releve = d.get("apres_frenzy"), d["offres"][0].get("releve") if d["offres"] else None
    if apres and not offres and not recrues(d):
        return ["### Agents libres : Frenzy finie", "", f"Finie le {apres:%d/%m} à {apres:%H:%M} : aucun agent libre à proposer dans les relevés faits depuis."]
    if releve:  # un relevé d'avant la Frenzy ne dit plus rien
        date = "" if apres and _heure(releve) < apres else f" (relevé du {quand(releve)})"
    else:
        date = "" if d["offres"] else " (offres jamais relevées)"
    out = [f"### Agents libres : {len(offres)} offres sur {MAX_OFFRES} en cours{date}", "",
           "| État | Joueur | Montant |", "|---|---|---|"]
    out += [f"| faite | {o['nom']} | {'ELC ' if _vrai(o['elc']) else ''}{argent(o['salaire'])} |" for o in offres]
    libres = recrues(d)
    montant = lambda j: "ELC " + argent(j["salaire"]) if j["salaire"] else "ELC à lire à l’écran"  # noqa: E731
    out += [f"| à offrir | {_fiche_recrue(j)} | {montant(j)} |" for j in libres]
    # 29/12 (utilisateur : « c'est tout en même temps ») : jamais de relève « si une offre est refusée »
    if not apres:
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


def limites(n, d):
    """(salaire au plus, saisons au plus, à garder pour la reconstruction ?) d'une prolongation ; None : on ne prolonge pas."""
    R, pot = d["R"], d["potentiel"].get(n["nom"])
    pot = None if pot in (None, "") else int(pot)
    if pot is not None and pot < R["niveau_pro"]["fond"]:
        return None
    jeune = n["age"] + 1 < R["age_depart"] and pot is not None and pot >= R["niveau_pro"]["titulaire"]
    if jeune:
        return n["premiere"], ANS_JEUNE, True
    return min((x for x in (n["actuel"], n["premiere"]) if x), default=None), ANS_AUTRE, False


def decision(n, d):
    """Décision finale pour une prolongation, au détail."""
    if (lim := limites(n, d)) is None:
        return "ne pas prolonger"
    plafond, ans, jeune = lim
    if not n["statut"]:
        attente = [o["nom"] for o in d["offres"] + (d.get("frenzy_finie") or (None, []))[1] if o["nom"] and _vrai(o["gardien"]) and not _vrai(o["elc"])]
        if _vrai(n["gardien"]) and attente:
            return f"attends la réponse de {attente[0]}"
        garder = {v["nom"] for v, _ in ph.a_garder(d["annees"], d["joueurs"], d["R"])}
        if not (jeune or n["nom"] in garder):
            return "ne pas lancer"
        return "à lancer" + (f" : {argent(plafond)} au plus, {ans} ans au plus" if plafond else "")
    if plafond is None:
        return "montant pas lu : exporte Contract talks"
    suite = "refuse" if n["humeur"] not in (None, "", "happy") else "relance"
    return f"accepte si {argent(plafond)} au plus et {ans} ans au plus, sinon {suite}"


def contre_offres(d, maintenant=None):
    """[(nom, réponse)] : « accepte », « refuse » ou « relance à X » (30/12, utilisateur : « pas besoin de me donner les chiffres, tu me diras simplement
    accepte ou refuse »). Contre-offre = l'agent a répondu à notre offre (deux tours ou plus) et attend le club ; relevé de moins d'un jour :
    plus vieux, on ne sait pas si l'utilisateur a déjà répondu."""
    out = []
    for n in d["negos"]:
        if n["statut"] != "waiting_for_gm" or (n.get("tours") or 0) < 2 or not n.get("demande") or \
                maintenant and maintenant - _heure(n["releve"]) > dt.timedelta(days=1):
            continue
        lim = limites(n, d)
        if lim is None or lim[0] is None:
            out.append((n["nom"], "refuse"))
        elif n["demande"] <= lim[0] and (n.get("ans") or 1) <= lim[1]:
            out.append((n["nom"], "accepte"))
        else:
            out.append((n["nom"], f"relance à {argent(lim[0])}, {lim[1]} ans au plus" if n["humeur"] in (None, "", "happy") else "refuse"))
    return out


def lignes_negos(d):
    if not d["negos"]:
        return ["### Prolongations", "", "Aucun joueur en fin de contrat dans le dernier relevé."]
    return [f"### Prolongations (relevé du {quand(d['negos'][0]['releve'])})", "", "| Joueur | Décision |", "|---|---|"] + [
        f"| {n['nom']} | {decision(n, d)} |" for n in d["negos"]]


def section(d, maintenant=None):
    """Lignes du que-faire, jusqu'au jour 35."""
    recues = [f"- Contre-offre de {nom} : {quoi}" for nom, quoi in contre_offres(d, maintenant)]
    return ["## Début de saison", ""] + (recues + [""] if recues else []) + lignes_offres(d) + [""] + lignes_negos(d) + [""] + ligne_choix(d.get("choix")) + \
        tournoi(d.get("tournoi"), d.get("moyennes")) + [""]

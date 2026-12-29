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
import re
import sys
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
Q_POTENTIEL = "select name as nom, pot_max from gold.hn_player_potential"
Q_SCOUTS = """select scout, rang, joueur from gold.hn_scout_targets where categorie = 'A poste + nation' and coalesce(rapports, 0) = 0
 order by scout, rang"""
Q_MARGE = "select cap_space from silver.hn_cap_now order by captured_at desc limit 1"


def _lire(requete):
    cols, rows = sqlmod.executer(f"select * from ({requete}) q")
    return [dict(zip(cols, r)) for r in rows]


def lire():
    """Données de la routine, lues en base."""
    R = ph.reglages()
    joueurs = ph.effectif_base()
    annees = [ph.annee(joueurs, n, R) for n in range(R["saisons"] + 1)]
    marge = _lire(Q_MARGE)
    return {"R": R, "annees": annees, "joueurs": joueurs, "marge": marge[0]["cap_space"] if marge else None,
            "offres": _lire(Q_OFFRES), "libres": _lire(Q_LIBRES), "elc": {x["id"]: x for x in _lire(Q_ELC)},
            "negos": _lire(Q_NEGOS), "potentiel": {x["nom"]: x["pot_max"] for x in _lire(Q_POTENTIEL)}, "scouts": _lire(Q_SCOUTS)}


# relevés à refaire chaque jour jusqu'au jour 35 : ils changent à chaque échéance du jeu (réponses, Frenzy), quel que soit leur âge
EXPORTS_JOUR = [("News du club", "/club/:id/news", "réponses et scouting, parus à 09:00"),
                ("Free Agent Center", "/free-agent-center/free-agent-offers", "tes offres et les agents libres"),
                ("Contract talks", "/club/:id/expiring-players", "prolongations à accepter ou relancer"),
                ("Coach Center", "/coach-center/search", "réponses des coachs"),
                ("Roster", "/team/:id/roster", "les 4 équipes, mouvements et recrues"),
                ("Salary cap", "/office/salary-cap-overview", "marge après signatures")]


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


def recrues(d):
    """Agents libres à qui offrir un ELC, meilleurs d'abord, autant que d'offres libres."""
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
    return res[:max(0, MAX_OFFRES - len(deja))]


def lignes_offres(d):
    offres = [o for o in d["offres"] if o["nom"]]
    out = [f"### Agents libres : {len(offres)} offres sur {MAX_OFFRES} en cours"
           + (f" (relevé du {quand(d['offres'][0]['releve'])})" if d["offres"] else " (offres jamais relevées)"), "",
           "| État | Joueur | Montant |", "|---|---|---|"]
    out += [f"| faite | {o['nom']} | {'ELC ' if _vrai(o['elc']) else ''}{argent(o['salaire'])} |" for o in offres]
    out += [f"| à offrir | {j['nom']} ({'/'.join(j['postes'])}, {j['age']} ans, {j['note']}, max {j['pot_max']}) | "
            f"{'ELC ' + argent(j['salaire']) if j['salaire'] else 'ELC à lire à l’écran'} |" for j in recrues(d)]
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
    return ["## Début de saison", ""] + lignes_offres(d) + [""] + lignes_negos(d) + [""] + lignes_scouts(d) + ([""] + [trop] if trop else []) + [""]

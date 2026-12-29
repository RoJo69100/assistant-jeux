"""Choix des recruteurs (scouts) Hockey Nation, refait à chaque plan : garder, remplacer, ajouter, retirer (29/12, utilisateur : « le choix
des recruteurs doit être automatique tous les jours » ; « est-ce qu'on a besoin d'autant de recruteurs, regarde le budget »).

Lit les recruteurs en poste, les candidatures, le budget, nos choix de draft et la classe de la saison ; essaie toutes les équipes possibles
et garde la meilleure. Lecture seule : aucune embauche, aucun renvoi n'est fait.

Joueur utile : jamais vu, pas de nos U17, à un rang que nos choix atteignent (de 3 rangs avant le choix à 30 après, sans limite après le
n° 28 : règle de draft_score_hockeynation.par_choix). Il pèse 1 si le poste nous manque dans 3 ans (projection_hockeynation.besoins), 0,5 sinon.
Simulation d'une équipe, jusqu'au jour 63 (skill hockeynation-draft-scouting) : une mission dure 2 jours (chef 1), +1 si le poste n'est pas
le sien, +1 si le pays n'est pas le sien ; un recruteur ne prend que des joueurs de son poste ou de son pays, chaque joueur une seule fois ;
le temps qui reste sert aux 2e et 3e rapports (25 finalistes et 10 pour 5 choix, brief Finances du 25/10).
Note d'une équipe = rapports utiles − salaires (chef 1 500 $ par jour, autres 1 000 $, 5 jours d'indemnité pour un renvoi) / PRIX_RAPPORT :
une équipe plus petite gagne quand elle voit autant de joueurs utiles, à 3 rapports près pour un recruteur (60 000 $ la saison).
Un changement n'est proposé que s'il rapporte SEUIL_CHANGEMENT rapports ou plus. Seuils fixés par Claude, à valider.
"""
import datetime as dt
import json
from itertools import combinations

DERNIER_JOUR, PREMIER_JOUR = 63, 4
PRIX_RAPPORT = 20000
SEUIL_CHANGEMENT = 1.5
INDEMNITE = 5       # jours de salaire
SUITES = 7          # 2e et 3e rapports par choix de draft
JOURS_CANDIDATS = 1  # 10 nouveaux candidats par jour : au-delà, ils ne sont plus là

Q_RECRUTEURS = """select 'scout' as k, to_jsonb(s) as v from (select name as nom, preferred_position as poste, nation as pays, head_scout as chef,
 daily_salary as salaire, day as jour from silver.hn_scouts where day = (select max(day) from silver.hn_scouts)) s
union all select 'candidat', to_jsonb(c) from (select name as nom, age, preferred_position as poste, nation as pays, can_hire as embauche, day as jour
 from silver.hn_scout_applications) c
union all select 'budget', to_jsonb(b) from (select * from silver.hn_scouting_budget order by day desc limit 1) b
union all select 'choix', to_jsonb(p) from (select round as tour, overall_rank as rang, league_id::text as ligue from silver.hn_draft_picks
 where day = (select max(day) from silver.hn_draft_picks)) p"""
# toute la classe en une lecture (aussi pour echange_hockeynation) ; actuelle = relevée depuis le jour 1 de la saison
Q_CLASSE = """select d.day >= date '{jour1}' as actuelle, d.season as saison, d.draft_rank as rang, d.name as nom, d.main_position as poste, n.name as pays,
 d.scouted_times as rapports, d.from_my_u17 as a_nous, substring(d.endpoint from '/league/([^/]+)/') as ligue, d.age, d.rating as note,
 p.pot_min, p.pot_max, k.vues, (d.day)::text as jour
 from silver.hn_draft_class d left join silver.hn_nations n on n.nation_id = d.nation_id
 left join lateral (select count(*) as vues from jsonb_array_elements(case when jsonb_typeof(d.skills) = 'array' then d.skills else '[]'::jsonb end) s
 where s->>'lvl' is not null) k on true
 left join lateral gold.hn_potential(case when jsonb_typeof(d.skills) = 'array' then d.skills end, d.talents, d.rating) p on k.vues > 0"""


def _lignes(lu):
    cols, rows = lu
    return [dict(zip(cols, r)) for r in rows]


def entrees(recruteurs, classe):
    """Entrées de bloc() depuis les deux lectures (colonnes, lignes) ; None si l'une a échoué."""
    if recruteurs is None or classe is None:
        return None
    par = {}
    for x in _lignes(recruteurs):
        v = json.loads(x["v"]) if isinstance(x["v"], str) else x["v"]
        par.setdefault(x["k"], []).append({**v, "pays": v["pays"] or "pays non lu"} if x["k"] in ("scout", "candidat") else v)  # jamais égal au pays non lu d'un joueur
    return {"scouts": par.get("scout", []), "candidats": par.get("candidat", []), "budget": (par.get("budget") or [{}])[0],
            "choix": par.get("choix", []), "classe": _lignes(classe)}


def atteignable(rang, choix):
    """Un de nos choix peut prendre ce joueur ; numéros de choix pas encore connus : tous."""
    rangs = [c["rang"] for c in choix if c.get("rang")]
    return not rangs or any(c - 3 <= rang <= (c + 30 if c <= 28 else 999) for c in rangs)


def de_la_saison(classe, choix):
    """Joueurs de la classe en cours, dans les ligues où nous avons un choix."""
    ligues = {c.get("ligue") for c in choix} - {None}
    ici = [x for x in classe if x["actuelle"]]
    return [x for x in ici if x["ligue"] in ligues] or ici


def utiles(classe, choix, besoins):
    """Joueurs à faire voir, avec leur poids. besoins : {poste: part des places PRO sous le niveau dans 3 saisons}."""
    if not choix:
        return []
    res = [{**x, "poids": 1.0 if besoins.get(x["poste"], 0) >= 0.5 else 0.5} for x in de_la_saison(classe, choix)
           if not x["a_nous"] and not x["rapports"] and x["rang"] is not None and atteignable(x["rang"], choix)]
    return sorted(res, key=lambda x: (-x["poids"], x["rang"]))


def duree(s, p):
    """Jours d'une mission sur ce joueur nommé."""
    return (1 if s.get("chef") else 2) + (s["poste"] != p["poste"]) + (s["pays"] != p["pays"])


def _durees(s, joueurs):
    """Durée par joueur, None hors de son poste et de son pays."""
    return [duree(s, p) if s["poste"] == p["poste"] or s["pays"] == p["pays"] else None for p in joueurs]


def _cout(equipe, en_poste, jours):
    noms = {s["nom"] for s in equipe}
    return sum((s.get("salaire") or (1500 if s.get("chef") else 1000)) * jours for s in equipe) + \
        sum((s.get("salaire") or 1000) * INDEMNITE for s in en_poste if s["nom"] not in noms)


def evaluer(equipe, en_poste, joueurs, jours, suites, durees=None):
    """Saison simulée d'une équipe : {equipe, vus, suivis (2e et 3e rapports), total: {nom: joueurs}, rapports, cout, note}."""
    d = [(durees or {}).get(s["nom"]) or _durees(s, joueurs) for s in equipe]
    charge, pris, poids = [0] * len(equipe), [0] * len(equipe), 0.0
    for i, p in enumerate(joueurs):
        fin, qui = min(((charge[k] + x[i], k) for k, x in enumerate(d) if x[i]), default=(jours + 1, None))
        if fin <= jours:
            charge[qui], pris[qui], poids = fin, pris[qui] + 1, poids + p["poids"]
    reste = 0
    for k, x in enumerate(d):
        base = [v for v in x if v]
        if base:
            reste += int((jours - charge[k]) // (charge[k] / pris[k] if pris[k] else min(base)))
    rapports, cout = poids + min(suites, reste), _cout(equipe, en_poste, jours)
    return {"equipe": equipe, "vus": sum(pris), "suivis": min(suites, reste), "total": {s["nom"]: n for s, n in zip(equipe, pris)}, "rapports": rapports, "cout": cout,
            "note": rapports - cout / PRIX_RAPPORT}


def chercher(en_poste, candidats, joueurs, jours, budget, maxi, suites):
    """Meilleure équipe parmi toutes, sous le budget ; le chef reste. Les équipes dont le maximum possible est sous la meilleure note
    déjà trouvée ne sont pas simulées : même réponse qu'en les simulant toutes."""
    fixe = [s for s in en_poste if s.get("chef")][:1]
    libres = [s for s in en_poste if s not in fixe] + list(candidats)
    durees = {s["nom"]: _durees(s, joueurs) for s in [*fixe, *libres]}

    def capacite(s):  # rapports au plus, ses missions les plus courtes d'abord, trois par joueur
        n, t = 0, 0
        for v in sorted(x for x in durees[s["nom"]] if x):
            for _ in range(3):
                if t + v > jours:
                    return n
                n, t = n + 1, t + v
        return n
    cap = {s["nom"]: capacite(s) for s in [*fixe, *libres]}
    cases = {}
    for p in joueurs:
        cases[(p["poste"], p["pays"])] = cases.get((p["poste"], p["pays"]), 0) + p["poids"]
    couverts = {}

    def plafond(eq):
        cle = (frozenset(s["poste"] for s in eq), frozenset(s["pays"] for s in eq))
        if cle not in couverts:
            couverts[cle] = sum(w for (po, pa), w in cases.items() if po in cle[0] or pa in cle[1])
        return min(sum(cap[s["nom"]] for s in eq), couverts[cle] + suites)
    equipes = []
    for k in range(0, min(maxi - len(fixe), len(libres)) + 1):
        for e in combinations(libres, k):
            eq = fixe + list(e)
            cout = _cout(eq, en_poste, jours)
            if eq and (budget is None or cout <= budget):
                equipes.append((plafond(eq) - cout / PRIX_RAPPORT, len(equipes), eq))
    equipes.sort(key=lambda x: (-x[0], x[1]))
    mieux = None
    for haut, _, eq in equipes:
        if mieux and haut <= mieux["note"] + 1e-9:
            break
        r = evaluer(eq, en_poste, joueurs, jours, suites, durees)
        if mieux is None or r["note"] > mieux["note"] + 1e-9:
            mieux = r
    return {**mieux, "essais": len(equipes)} if mieux else None


def argent(n):
    return f"{int(n):,}".replace(",", " ") + " $"


def _jour(x):
    return dt.date.fromisoformat(str(x)[:10])


def bloc(e, besoins, jour, jour_saison):
    """Lignes du plan. e : entrees() ; besoins : {poste: part de places qui manquent dans 3 saisons}, None si pas lu ; [] quand il n'y a plus rien à décider."""
    jours = DERNIER_JOUR - max(PREMIER_JOUR, jour_saison) + 1
    if jours <= INDEMNITE:
        return []
    dire = lambda texte: ["### Recruteurs", "", texte, ""]  # noqa: E731
    if e is None:
        return dire("Recruteurs : base non lue à ce passage, garde l'équipe actuelle.")
    if besoins is None:
        return dire("Recruteurs : effectifs non lus à ce passage, garde l'équipe actuelle.")
    if not e["scouts"]:
        return dire("Aucun recruteur en base : exporte Scouting staff.")
    if not any(x["actuelle"] for x in e["classe"]):
        return dire("Classe de draft de la saison pas en base : exporte Draft class, le choix des recruteurs en dépend.")
    joueurs, en_poste = utiles(e["classe"], e["choix"], besoins), e["scouts"]
    releve = f"relevé du {_jour(en_poste[0]['jour']):%d/%m}"
    if not joueurs:
        return dire(f"Plus aucun joueur utile à voir : garde l'équipe actuelle ({releve}).")
    frais = [{**c, "candidat": True} for c in e["candidats"] if (jour - _jour(c["jour"])).days <= JOURS_CANDIDATS and c.get("embauche") is not False]
    frais = [c for c in frais if c["nom"] not in {s["nom"] for s in en_poste}]
    if e["candidats"] and not frais:
        suite = f" Candidats pas comparés, candidatures du {_jour(e['candidats'][0]['jour']):%d/%m} : exporte Office > Scouting."
    else:
        suite = "" if e["candidats"] else " Candidats pas comparés, aucune candidature en base : exporte Office > Scouting."
    deja = sum(max(0, (x["rapports"] or 0) - 1) for x in de_la_saison(e["classe"], e["choix"]) if not x["a_nous"])
    suites, budget = max(0, SUITES * len(e["choix"]) - deja), e["budget"].get("budget_left")
    actuel = evaluer(en_poste, en_poste, joueurs, jours, suites)
    mieux = chercher(en_poste, frais, joueurs, jours, budget, e["budget"].get("max_scouts") or 8, suites)
    trop_cher = budget is not None and actuel["cout"] > budget
    sur = f"sur {argent(budget)} de budget" if budget is not None else "budget pas en base"
    if mieux is None:
        return dire(f"Budget de {argent(budget)} trop court pour garder même le chef jusqu'au jour {DERNIER_JOUR} ({releve})." + suite)
    if not trop_cher and mieux["note"] - actuel["note"] < SEUIL_CHANGEMENT:
        moins = max((evaluer([x for x in en_poste if x is not s], en_poste, joueurs, jours, suites) for s in en_poste if not s.get("chef")),
                    key=lambda r: r["note"], default={"vus": 0, "suivis": 0})
        return dire(f"On garde les {len(en_poste)} recruteurs : {actuel['vus']} joueurs utiles vus sur {len(joueurs)} et {actuel['suivis']} rapports de suivi sur {suites} "
                    f"({moins['vus']} et {moins['suivis']} avec un recruteur de moins), "
                    f"{argent(actuel['cout'])} jusqu'au jour {DERNIER_JOUR} {sur} ({releve}) ; {mieux['essais']} équipes essayées, aucune ne fait nettement mieux." + suite)
    gardes = {s["nom"] for s in mieux["equipe"]}
    arrivent = [s for s in mieux["equipe"] if s.get("candidat")]
    partent = [s for s in en_poste if s["nom"] not in gardes]
    perfect = lambda s: sum(p["poste"] == s["poste"] and p["pays"] == s["pays"] for p in joueurs)  # noqa: E731
    out = ["### Recruteurs", "", "| Recruteur | Poste, pays | Perfect | Total sans doublon | Décision |", "|---|---|---|---|---|"]
    range_ = lambda s, n, d: out.append(f"| {s['nom']} | {s['poste']}, {s['pays']} | {perfect(s)} | {n} | {d} |")  # noqa: E731
    for s in [s for s in mieux["equipe"] if not s.get("candidat")]:
        range_(s, mieux["total"][s["nom"]], "garder")
    for i, s in enumerate(arrivent):
        range_(s, mieux["total"][s["nom"]], "embaucher" + (f", à la place de {partent[i]['nom']}" if i < len(partent) else ""))
    for i, s in enumerate(partent):
        range_(s, actuel["total"][s["nom"]], f"retirer, remplacé par {arrivent[i]['nom']}" if i < len(arrivent) else "retirer")
    ecart = actuel["cout"] - mieux["cout"]
    argent_ = (f"{argent(ecart)} économisés, gardés pour la saison prochaine" if ecart > 0 else f"{argent(-ecart)} de plus" if ecart < 0 else "même coût")
    avant = f"au lieu de {len(en_poste)}" if len(mieux["equipe"]) != len(en_poste) else f"dont {len(arrivent)} nouveau{'x' if len(arrivent) > 1 else ''}"
    out += ["", f"Équipe conseillée : {len(mieux['equipe'])} recruteur{'s' if len(mieux['equipe']) > 1 else ''} {avant}, {mieux['vus']} joueurs utiles vus sur {len(joueurs)} et {mieux['suivis']} rapports de suivi "
            f"(aujourd'hui {actuel['vus']} et {actuel['suivis']}), {argent(mieux['cout'])} jusqu'au jour {DERNIER_JOUR} {sur}, {argent_} ({releve})." + (" L'équipe actuelle dépasse le budget." if trop_cher else "") + suite, ""]
    return out

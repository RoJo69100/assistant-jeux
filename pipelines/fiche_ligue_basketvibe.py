"""Fiche de ligue et de coupe BasketVibe générée par le code (étape 1c, 03/12/2026) : l'agent tactique ne fait plus ces matchs.

  python -I pipelines/fiche_ligue_basketvibe.py <jour AAAA-MM-JJ> <cle_match> [--maintenant AAAA-MM-JJTHH:MM]
  python -I pipelines/fiche_ligue_basketvibe.py --donnees f.json (données figées)       [--sortie chemin.md] [--figer f.json]

- Même architecture que fiche_amical_basketvibe.py : lire_donnees() seule lecture de la base, generer() pure, fixtures figées
  (pipelines/jeu_essai/fiche_ligue/), codes retour 0 fiche, 3 porte fermée (Étape 0), 1 impossible, 2 données illisibles.
- Portes : fraicheur.verifier (porte tactique_ligue) sur l'état reconstitué avant `maintenant` : aperçu de moins de 24 h,
  Roster après le dernier dimanche 04:00 et de moins de 24 h, page du dernier match de ligue joué.
- Règles : docs/attentes/jeux/basketvibe.yaml, blocs `fiche_ligue` et `tactique`. Composition : somme de fit_with_form maximale
  (Q1-Q4 et prolongation), 5 joueurs différents par quart, height_eff ≥ 95, 36 min au plus, aucun blessé, fatigue estimée > 22
  hors du cinq ; jeune de l'académie seulement à fit égal.
Sortie : outputs/basketvibe/briefs/<jour>-tactique-<cle>.md (ligue) ou <jour>-tactique-coupe-<cle>.md (coupe).
"""
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_amical_basketvibe as fa  # noqa: E402  (outils communs : dates, flot, rendu des relevés)
from fiche_amical_basketvibe import _d, _dt, _hm, POSTES, JOURS, PORTE, IMPOSSIBLE, ILLISIBLE, Impossible  # noqa: E402

RACINE = fa.RACINE
BASE = fa.BASE


def charger_config(chemin=fa.CONFIG) -> dict:
    import yaml
    y = yaml.safe_load(Path(chemin).read_text(encoding="utf-8"))
    return {"fiche": y["fiche_ligue"], "tactique": y["tactique"], "duree_match_h": y["etat_jour"]["duree_match_h"]}


# ---- Portes (fraicheur.py, rien de recréé) ---------------------------------------------------------------------------------

def porte(donnees: dict):
    """« Étape 0 : … » (une ligne par export manquant) ou None : fraicheur.verifier, porte tactique_ligue, sur l'état d'avant
    `maintenant` ; seuls l'aperçu de CE match, le Roster et la page du dernier match de ligue comptent."""
    import fraicheur
    maintenant = _dt(donnees["maintenant"])
    m = donnees["match"]
    cols = ["fixture_id", "competition_kind", "day", "opponent", "played", "coup_envoi_paris", "apercu_paris", "page_paris"]
    rows = [[o["fixture_id"], o["kind"], o["day"], o["opponent"], o["fixture_id"] != m["fixture_id"] and
             _dt(o["coup_envoi"]) + dt.timedelta(hours=2) <= maintenant, o["coup_envoi"], o.get("apercu"), o.get("page")]
            for o in donnees["officiels"]]
    etat = {"gold.bv_exports_state": (["ecran", "dernier_paris"], [[fraicheur.ROSTER, donnees.get("roster_capture")]]),
            "etat_match": (cols, rows)}
    manq = [x for x in fraicheur.verifier(etat, maintenant) if x["porte"] == "tactique_ligue"
            and not (x["ecran"].startswith("aperçu ") and x["ecran"] != f"aperçu {m['fixture_id']}")]
    if not any(r[0] == m["fixture_id"] and maintenant.date() <= _d(r[2]) <= maintenant.date() + dt.timedelta(days=1) for r in rows):
        manq.append({"quoi": f"reviens le {(_d(m['day']) - dt.timedelta(days=1)):%d/%m} : la fiche se fait la veille ou le jour du match "
                             "(aperçu de moins de 24 h, fraicheur.py)"})
    if not manq:
        return None
    return "\n".join(f"Étape 0 : {x['quoi']}" + (f" ({x['age']})" if x.get("age") else "") for x in manq)


# ---- Fatigue au coup d'envoi -------------------------------------------------------------------------------------------------

def fatigue_estimee(j: dict, donnees: dict, F: dict):
    """Relevé − (0,5 + 10 %) par nuit jusqu'au jour du match (tactique.fatigue) ; None (inconnue) si relevé absent, postérieur à la
    génération, ou antérieur à un match officiel joué avant celui-ci (la fatigue de ce match n'y est pas)."""
    p, maintenant, m = _dt(j.get("releve")), _dt(donnees["maintenant"]), donnees["match"]
    if p is None or j.get("fatigue") is None or p > maintenant:
        return None
    if any(o["fixture_id"] != m["fixture_id"] and p < _dt(o["coup_envoi"]) + dt.timedelta(hours=1) <= _dt(m["coup_envoi"])
           for o in donnees["officiels"]):
        return None
    e = float(j["fatigue"])
    for _ in range(max((_d(m["day"]) - p.date()).days, 0)):
        e = max(e - (F["recup_fixe"] + F["recup_taux"] * e), 0.0)
    return round(e, 1)


# ---- Composition : somme de fit_with_form maximale ---------------------------------------------------------------------------

def disponibles(donnees: dict, cfg: dict) -> tuple:
    """(joueurs disponibles triés, {nom: raison d'exclusion}, {nom: fatigue estimée})."""
    R, m = cfg["tactique"], donnees["match"]
    exclus, fat = {}, {}
    for j in donnees["joueurs"]:
        fat[j["nom"]] = fatigue_estimee(j, donnees, R["fatigue"])
        if j.get("blesse_jusqu_au") and _d(j["blesse_jusqu_au"]) > _d(m["day"]):
            exclus[j["nom"]] = f"blessé jusqu'au {_d(j['blesse_jusqu_au']):%d/%m}"
        elif fat[j["nom"]] is not None and fat[j["nom"]] > R["fatigue"]["seuil_remplacer"]:
            exclus[j["nom"]] = f"fatigue estimée {fat[j['nom']]} > {R['fatigue']['seuil_remplacer']}"
        elif not donnees["fit"].get(j["nom"]):
            exclus[j["nom"]] = "absent de gold.bv_slot_fit"
    dispo = [j for j in donnees["joueurs"] if j["nom"] not in exclus]
    jeune = lambda j: j.get("age") is not None and j["age"] <= cfg["fiche"]["jeune_age_max"]  # noqa: E731
    dispo.sort(key=lambda j: (not jeune(j), j.get("age") or 99, fa._cle_tri(j["nom"])))
    return dispo, exclus, fat


def composer(donnees: dict, cfg: dict) -> dict:
    """{'Q1'…'Q4', 'Prol.': {emplacement: nom}} maximisant la somme de fit_with_form ; coût = −fit (au dixième) × 100 + rang
    (jeunes d'abord à fit égal, puis âge, puis nom) : un jeune ne prend une place qu'à fit égal."""
    R = cfg["tactique"]
    quarts, prol = R["quarts"], R["prolongation"]
    max_q = R["minutes_max"]["valeur"] // R["minutes_par_quart"]
    h_min = R["height_eff_min"]["valeur"]
    dispo, _, _ = disponibles(donnees, cfg)
    rang = {j["nom"]: i for i, j in enumerate(dispo)}

    def cout(nom, s):
        f = donnees["fit"][nom].get(s)
        if f is None or f["height_eff"] is None or f["height_eff"] < h_min or f["fit_with_form"] is None:
            return None
        return -round(float(f["fit_with_form"]) * 10) * 100 + rang[nom]

    def affecter(qs, quota):
        n_j, n_q = len(dispo), len(qs)
        S, T = 0, 1
        P = lambda i: 2 + i  # noqa: E731
        PQ = lambda i, q: 2 + n_j + i * n_q + q  # noqa: E731
        SL = lambda q, s: 2 + n_j + n_j * n_q + q * 5 + s  # noqa: E731
        aretes = []
        for i, j in enumerate(dispo):
            aretes.append((S, P(i), quota, 0))
            for q in range(n_q):
                aretes.append((P(i), PQ(i, q), 1, 0))
                for k, s in enumerate(POSTES):
                    c = cout(j["nom"], s)
                    if c is not None:
                        aretes.append((PQ(i, q), SL(q, k), 1, c))
        aretes += [(SL(q, k), T, 1, 0) for q in range(n_q) for k in range(5)]
        total, flot = fa._flot(2 + n_j + n_j * n_q + n_q * 5, aretes, S, T, 5 * n_q)
        if total < 5 * n_q:
            raise Impossible(f"{5 * n_q - total} emplacement(s) sans joueur permis ({', '.join(qs)}) : {len(dispo)} joueurs disponibles")
        res = {q: {} for q in qs}
        for u, v, f in flot:
            if f and 2 + n_j <= u < 2 + n_j + n_j * n_q and v >= 2 + n_j + n_j * n_q:
                i, q = divmod(u - 2 - n_j, n_q)
                res[qs[q]][POSTES[(v - 2 - n_j - n_j * n_q) % 5]] = dispo[i]["nom"]
        return res

    cinq = affecter(quarts, max_q)
    cinq.update(affecter([prol], 1))
    return {q: {s: cinq[q][s] for s in POSTES} for q in quarts + [prol]}


def somme_fit(cinq: dict, fit: dict, quarts) -> float:
    return round(sum(float(fit[n][s]["fit_with_form"]) for q in quarts for s, n in cinq[q].items()
                     if n in fit and s in fit[n] and fit[n][s]["fit_with_form"] is not None), 1)


# ---- Écran 3 ---------------------------------------------------------------------------------------------------------------

def focus_adverses(donnees: dict, cfg: dict) -> dict:
    """{nom: (focus, zone)} : Intense sur le plus gros volume de tirs (part connue), Normal ailleurs ; zone neutre."""
    F = cfg["fiche"]
    adv = donnees["apercu"]
    parts = {a["nom"]: a.get("part_tirs") for a in adv}
    connus = sorted((a for a in adv if parts[a["nom"]] is not None), key=lambda a: (-parts[a["nom"]], fa._cle_tri(a["nom"])))
    res = {a["nom"]: (F["focus_neutre"], F["zone_neutre"]) for a in adv}
    if connus and F["intense"]["sur"] == "plus_gros_volume":
        res[connus[0]["nom"]] = (F["intense"]["niveau"], F["zone_neutre"])
    return res


# ---- Rendu ------------------------------------------------------------------------------------------------------------------

def titre(m: dict) -> str:
    d = _d(m["day"])
    if m["kind"] == "coupe":
        return f"Coupe contre {m['opponent']} ({d:%d/%m})"
    return f"J{m['round_no']} : {m['opponent']} ({d:%d/%m})" if m.get("round_no") else f"Ligue contre {m['opponent']} ({d:%d/%m})"


def generer(donnees: dict, cfg: dict) -> tuple:
    """(code, texte) : 0 et la fiche ; PORTE et l'Étape 0 ; IMPOSSIBLE et la raison. Fonction pure."""
    e0 = porte(donnees)
    if e0:
        return PORTE, e0
    try:
        cinq = composer(donnees, cfg)
    except Impossible as x:
        return IMPOSSIBLE, f"fiche de {donnees['match']['kind']} non générée : {x}"
    return 0, rendre(donnees, cfg, cinq)


def rendre(donnees, cfg, cinq) -> str:
    F, R = cfg["fiche"], cfg["tactique"]
    quarts, prol, mpq = R["quarts"], R["prolongation"], R["minutes_par_quart"]
    m, maintenant = donnees["match"], _dt(donnees["maintenant"])
    jour, d, ce = _d(donnees["jour"]), _d(m["day"]), _dt(m["coup_envoi"])
    verrou = _dt(m.get("verrou")) or ce - dt.timedelta(minutes=15)
    e2 = F["ecran2_neutre"]
    joueurs = fa.ordre_ecran(donnees["joueurs"])
    n = len(joueurs)
    adv = donnees["apercu"]
    foc = focus_adverses(donnees, cfg)
    dispo, exclus, fat = disponibles(donnees, cfg)
    releves = [_dt(j["releve"]) for j in donnees["joueurs"] if j.get("releve")]
    eff = "absent" if not releves else _hm(max(releves)) + (" (après la génération : forme et fatigue inconnues)" if max(releves) > maintenant else "")
    intense = [a for a, (f, _) in foc.items() if f >= R["focus_intense_max"]["niveau_min"]]
    lieu = "à domicile" if m.get("home") else "à l'extérieur"
    L = [titre(m),
         f"Verrou : {JOURS[verrou.weekday()]} {verrou:%d/%m %H:%M} (match {ce:%H:%M}, {lieu}) — "
         f"preset de l'adversaire d'abord, puis saisie et sauvegarde du match ; à saisir aujourd'hui {jour:%d/%m}",
         f"Adversaire : {m['opponent']} (aperçu du {_hm(adv[0]['export'])} : {len(adv)} joueurs) — "
         + (f"Intense sur {intense[0]} (plus gros volume de tirs), Normal ailleurs" if intense else "Normal pour tous (parts de tirs inconnues)"),
         f"<!-- généré le {maintenant:%Y-%m-%d %H:%M} Paris ; effectif capturé {eff} ; aperçu adverse {_hm(adv[0]['export'])} -->",
         "## À saisir", "### Écran 1 — Composition", "| | " + " | ".join(POSTES) + " |", "|---" * 6 + "|"]
    L += [f"| {q} | " + " | ".join(cinq[q][s] for s in POSTES) + " |" for q in quarts + [prol]]
    L += ["### Écran 2 — Consignes",
          "| Joueur | Poste | " + " | ".join(quarts) + f" | {prol} | Min | Off. focus | Rôle | Tir | Agress. |", "|---" * 12 + "|"]
    mins = {}
    for j in joueurs:
        cases = [next((s for s, x in cinq[q].items() if x == j["nom"]), "—") for q in quarts + [prol]]
        mins[j["nom"]] = sum(c != "—" for c in cases[:len(quarts)]) * mpq
        L.append(f"| {j['nom']} | {j['poste']} | " + " | ".join(cases) + f" | {mins[j['nom']]} | {e2['off_focus']} | {e2['role']} | "
                 f"{e2['tir']} | {e2['agress']} |")
    L += ["### Écran 3 — Adversaires", "| Adversaire | Poste | Focus défensif (1-5) | Zone |", "|---|---|---|---|"]
    L += [f"| {a['nom']} | {a['poste']} | {foc[a['nom']][0]} | {foc[a['nom']][1]} ({F['zones_ecran'][foc[a['nom']][1]]}) |" for a in adv]
    L += ["## Après sauvegarde, vérifie",
          f"- [ ] Min : {fa._minutes_groupees(mins)}",
          f"- [ ] Off. focus {e2['off_focus']}, Rôle {e2['role']}, Tir {e2['tir']}, Agress. {e2['agress']} pour les {n}",
          f"- [ ] Aucun joueur à plus de {R['minutes_max']['valeur']} min ; 5 joueurs différents par quart",
          "- [ ] Adversaires : " + (f"Intense (4) sur {intense[0]} seul, Normal (3) pour les autres" if intense else "Normal (3) pour tous")
          + f", zone {F['zone_neutre']} pour tous",
          "## À exporter ensuite",
          f"La page du match {m['opponent']} ({d:%d/%m}) une fois sauvegardé, avant {verrou:%H:%M} ; après le match, la page du match.",
          "---", "## Annexe — pourquoi", "",
          "Fiche générée par `pipelines/fiche_ligue_basketvibe.py` (aucun agent) ; règles : `docs/attentes/jeux/basketvibe.yaml` "
          "(`fiche_ligue`, `tactique`).", "",
          "### Composition (somme de `fit_with_form` maximale, `gold.bv_slot_fit`)",
          f"- Somme Q1-Q4 : {somme_fit(cinq, donnees['fit'], quarts)} sur 20 emplacements ; prolongation : "
          f"{somme_fit(cinq, donnees['fit'], [prol])}. Emplacement permis si `height_eff` ≥ {R['height_eff_min']['valeur']} ; "
          f"{R['minutes_max']['valeur']} min au plus ; départage : jeune de l'académie à fit égal, puis âge, puis nom.",
          f"- Exclus : {'; '.join(f'{k} ({v})' for k, v in exclus.items()) or 'aucun'}.",
          f"- Jeunes ({F['jeune_age_max']} ans ou moins) : n'entrent qu'à fit égal (aucune règle chiffrée jeunes contre ajustement, "
          f"C-150) ; minutes de ligue : {sum(mins[j['nom']] for j in joueurs if (j.get('age') or 99) <= F['jeune_age_max'])} "
          f"(bonus {F['bonus_jeune_par_minute']} par minute, M§10.1.3).", "",
          "### Fatigue estimée au coup d'envoi (relevé − (0,5 + 10 %) par nuit ; > "
          f"{R['fatigue']['seuil_remplacer']} = hors du cinq)"]
    for j in joueurs:
        e = fat[j["nom"]]
        if e is None:
            L.append(f"- {j['nom']} : inconnue ({fa._releve(j, maintenant).split(' : ', 1)[1]})")
        else:
            L.append(f"- {j['nom']} {str(float(j['fatigue'])).replace('.', ',')} → {str(e).replace('.', ',')} "
                     f"(relevé {_hm(j['releve'])}, forme {j.get('forme')})")
    L += ["", "### Écrans 2 et 3 (règles sourcées seulement)",
          "- Écran 2 : aucune règle sourcée dans `fiche_ligue` pour Off. focus, Rôle, Tir, Agress. → 3 partout (neutre, à décider).",
          "- Écran 3 : " + (f"Intense sur {intense[0]} ({next(a['part_tirs'] for a in adv if a['nom'] == intense[0])} % des tirs à la dernière "
                            "rencontre officielle) ; " if intense else "parts de tirs inconnues : Normal pour tous ; ")
          + "aucun Light ; zone : aucune règle « zone par poste » sourcée → Perimeter pour tous (neutre, à décider).",
          "Aucun achat, vente ni enchère."]
    return "\n".join(L) + "\n"


# ---- Lecture de la base (seule fonction qui la touche) ---------------------------------------------------------------------

def lire_donnees(jour: dt.date, cle: str, maintenant: dt.datetime, executer=None) -> dict:
    """Données de la fiche telles qu'en base avant `maintenant` (heure de Paris) ; dict sérialisable (JSON)."""
    if executer is None:
        import sql as sqlmod
        executer = sqlmod.executer

    def lignes(q):
        cols, rows = executer(q)
        return [dict(zip(cols, r)) for r in rows]

    lit = lambda s: "'" + str(s).replace("'", "''") + "'"  # noqa: E731
    av = lit(maintenant.isoformat(timespec="minutes"))
    s = lambda v: None if v is None else str(v)  # noqa: E731
    fx = lignes("select fixture_id, team_id, competition_kind, round_no, day, scheduled_at at time zone 'Europe/Paris' as coup_envoi, "
                "(extras ->> 'verrou_at')::timestamptz at time zone 'Europe/Paris' as verrou, home, opponent from core.fixture "
                f"where game = 'basketvibe' and competition_kind in ('ligue', 'coupe') and day between {lit(jour - dt.timedelta(days=10))} "
                f"and {lit(jour + dt.timedelta(days=10))} order by scheduled_at")
    for f in fx:  # coup d'envoi absent : 20:00 (etat_jour.matchs.ligue.coup_envoi_defaut)
        f["coup_envoi"] = f["coup_envoi"] or f"{str(f['day'])[:10]}T20:00:00"
    match = next((f for f in fx if fa.cle_de(f["opponent"], _d(f["day"])) == cle), None)
    if match is None:
        raise LookupError(f"aucun match de ligue ou de coupe de clé {cle} dans core.fixture (±10 jours autour du {jour})")
    ids = ", ".join(lit(f["fixture_id"]) for f in fx)
    cap = {r["fixture_id"]: r for r in lignes(
        "select substring(endpoint from '/([0-9a-f-]{36})/') as fixture_id, "
        "max(captured_at at time zone 'Europe/Paris') filter (where endpoint ~ '/preview$') as apercu, "
        "max(captured_at at time zone 'Europe/Paris') filter (where endpoint ~ '/period-box$') as page from silver.bv_api "
        f"where endpoint ~ '^/(fixtures|cup-fixtures)/' and substring(endpoint from '/([0-9a-f-]{{36}})/') in ({ids}) "
        f"and captured_at at time zone 'Europe/Paris' < {av} group by 1")}
    roster_cap = lignes("select max(captured_at at time zone 'Europe/Paris') as c from bronze.raw_pages where game = 'basketvibe' "
                        f"and page_type = 'roster' and captured_at at time zone 'Europe/Paris' < {av}")[0]["c"]
    roster = lignes(
        "with c as (select p.*, r.captured_at at time zone 'Europe/Paris' as paris from silver.bv_player_daily p "
        f"join bronze.raw_pages r on r.id = p.capture_id where p.team_id = {lit(match['team_id'])} "
        f"and p.day between {lit(jour - dt.timedelta(days=7))} and {lit(jour)}), j as (select max(day) d from c) "
        "select distinct on (c.player_id) c.name, c.position, c.age, c.form, c.fatigue, c.injury_return_on, c.paris from c "
        "where c.day = (select d from j) order by c.player_id, c.paris desc")
    fit = {}
    for h in lignes("select name, slot, height_eff, fit_with_form from gold.bv_slot_fit"):
        fit.setdefault(fa.nom_court(h["name"]), {})[h["slot"]] = {
            "height_eff": None if h["height_eff"] is None else float(h["height_eff"]),
            "fit_with_form": None if h["fit_with_form"] is None else float(h["fit_with_form"])}
    kind = match["competition_kind"]
    # Page match-tactics (même source que gold.bv_saisie_adversaires, qui ne garde que la dernière) : la plus récente avant `maintenant`.
    apercu = lignes(
        "with mt as (select r.captured_at at time zone 'Europe/Paris' as export_paris, r.payload -> 'body' as b from bronze.raw_pages r "
        f"where r.game = 'basketvibe' and r.source_url ~ {lit('/' + match['fixture_id'] + '/match-tactics$')} "
        f"and r.captured_at at time zone 'Europe/Paris' < {av} order by r.captured_at desc limit 1) "
        "select p ->> 'last_name' as adversaire, p ->> 'position' as poste, mt.export_paris from mt, jsonb_array_elements("
        "case when (mt.b ->> 'is_home')::boolean then mt.b -> 'preview' -> 'away_players' else mt.b -> 'preview' -> 'home_players' end) p "
        "order by array_position(array['PG','SG','SF','PF','C'], p ->> 'position'), p ->> 'last_name'")
    stats = lignes("with m as (select fixture_id from silver.bv_matches where competition in ('league', 'cup') and status = 'finished' "
                   f"and {lit(match['opponent'])} in (home_team, away_team) and match_day < {lit(match['day'])} "
                   "order by match_day desc limit 1) select s.name, s.fga from silver.bv_match_player_stats s "
                   f"where s.fixture_id = (select fixture_id from m) and s.period = 0 and s.team = {lit(match['opponent'])}")
    total = sum(float(p["fga"] or 0) for p in stats)
    parts = {fa.nom_court(p["name"]): round(100.0 * float(p["fga"] or 0) / total, 1) for p in stats} if total else {}
    return {
        "jour": jour.isoformat(), "cle": cle, "maintenant": maintenant.isoformat(timespec="minutes"),
        "match": {"fixture_id": match["fixture_id"], "kind": kind, "round_no": match["round_no"], "day": s(match["day"]),
                  "coup_envoi": s(match["coup_envoi"]), "verrou": s(match["verrou"]), "opponent": match["opponent"], "home": bool(match["home"])},
        "officiels": [{"fixture_id": f["fixture_id"], "kind": f["competition_kind"], "day": s(f["day"]), "coup_envoi": s(f["coup_envoi"]),
                       "opponent": f["opponent"], "apercu": s((cap.get(f["fixture_id"]) or {}).get("apercu")),
                       "page": s((cap.get(f["fixture_id"]) or {}).get("page"))} for f in fx],
        "roster_capture": s(roster_cap),
        "joueurs": [{"nom": fa.nom_court(r["name"]), "poste": r["position"], "age": r["age"], "forme": r["form"],
                     "fatigue": None if r["fatigue"] is None else float(r["fatigue"]), "blesse_jusqu_au": s(r["injury_return_on"]),
                     "releve": s(r["paris"])[:16] if r["paris"] else None} for r in roster],
        "fit": fit,
        "apercu": [{"nom": r["adversaire"], "poste": r["poste"], "export": s(r["export_paris"])[:16],
                    "part_tirs": parts.get(r["adversaire"])} for r in apercu],
    }


def chemin_sortie(jour: dt.date, cle: str, kind: str, base=BASE) -> Path:
    return Path(base) / "briefs" / f"{jour.isoformat()}-tactique{'-coupe' if kind == 'coupe' else ''}-{cle}.md"


def main(argv) -> int:
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else None  # noqa: E731
    if opt("--donnees"):
        donnees = json.loads(Path(opt("--donnees")).read_text(encoding="utf-8"))
    elif len(argv) < 2 or argv[0].startswith("-"):
        print(__doc__)
        return ILLISIBLE
    else:
        jour, cle = dt.date.fromisoformat(argv[0]), argv[1]
        if opt("--maintenant"):
            maintenant = dt.datetime.fromisoformat(opt("--maintenant"))
        else:
            from heure_paris import paris
            maintenant = paris().replace(tzinfo=None, second=0, microsecond=0)
        try:
            donnees = lire_donnees(jour, cle, maintenant)
        except BaseException as x:  # noqa: BLE001 - SystemExit de sql.py sans accès
            print(f"FICHE DE LIGUE NON GÉNÉRÉE : données illisibles ({str(x)[:160]})")
            return ILLISIBLE
    if opt("--figer"):
        Path(opt("--figer")).write_text(json.dumps(donnees, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    code, texte = generer(donnees, charger_config())
    if code:
        print(texte)
        return code
    sortie = Path(opt("--sortie")) if opt("--sortie") else chemin_sortie(_d(donnees["jour"]), donnees["cle"], donnees["match"]["kind"])
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(texte, encoding="utf-8")
    print(sortie.relative_to(RACINE) if sortie.is_relative_to(RACINE) else sortie)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))

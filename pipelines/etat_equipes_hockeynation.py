"""État actuel des 7 équipes Hockey Nation : effectif (compétences, potentiel, qui peut être échangé) et matchs analysés.

29/12, consigne de l'utilisateur : « quels joueurs dans chaque équipe peuvent être échangés, des couleurs pour différencier les
équipes, pas N+1 ni N+2, juste l'état actuel de toutes les équipes, même Islande, Islande U21 et Huaraz Lamas » et « on a
énormément de pages de matchs, il faut que tu travailles dessus ». Lecture seule, sans modèle.

Usage : python -I pipelines/etat_equipes_hockeynation.py   (écrit outputs/hockeynation/etat-equipes.html, à publier)
"""
import datetime as dt
import html
import importlib.util
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "pipelines"))  # chargé aussi par chemin (test) : ses voisins doivent se trouver
SORTIE = RACINE / "outputs" / "hockeynation" / "etat-equipes.html"
SUIVI = SORTIE.with_suffix(".json")  # 29/12 : « garder cette liste au cours de la saison, avec les changements »
MATCHS_MAX = 10          # matchs analysés par équipe, les plus récents
VIEUX_J = 8              # au-delà, la page dit que les âges et les notes ont pu changer


def _module(nom):
    s = importlib.util.spec_from_file_location(nom, Path(__file__).resolve().parent / f"{nom}.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


ORDRE = ("PRO", "FRM", "U21", "U17", "ISL", "ISL21", "HUA")
CLUB = ("PRO", "FRM", "U21", "U17")  # les autres équipes sont des sélections ou un tournoi : leurs joueurs ne sont pas à échanger
NOMS = {"PRO": "PRO · Chomelix Cows", "FRM": "FRM · Ben Ahmed Donkey", "U21": "U21 · Mjóifjörður Sheep", "U17": "U17 · Martigny Saint Bernard",
        "ISL": "Islande", "ISL21": "Islande U21", "HUA": "Huaraz Lamas"}
TEINTES = {"PRO": 215, "FRM": 170, "U21": 275, "U17": 30, "ISL": 350, "ISL21": 195, "HUA": 100}
PATINEUR = ("SKA", "END", "PWR", "SHO", "PAS", "DEF", "CHK", "DSC", "FOF")
ECHANGER, GARDER, BLOQUE = "À ÉCHANGER", "en trop, à garder en réserve (potentiel)", "en trop, non échangeable"

# une requête par équipe : la vue hn_api coupe à 20 s si les 7 effectifs sont lus d un coup
Q_JOUEURS = """select to_char(x.captured_at at time zone 'Europe/Paris', 'YYYY-MM-DD') as jour, p, pot.pot_min, pot.pot_max
from ({source}) x, jsonb_array_elements(x.players) p left join lateral gold.hn_potential(p->'skills', p->'talents', (p->>'rating')::int) pot on true"""
S_ROSTER = """select captured_at, body->'players' as players from silver.hn_api where route in ('/team/:id/roster', '/user-tournament-team/:id/roster')
 and endpoint in ('/team/{id}/roster', '/user-tournament-team/{id}/roster') order by captured_at desc limit 1"""
S_ECHANGES = """select captured_at, body->'players'->'{eq}' as players from silver.hn_api where route = '/club/:id/trade-settings'
 order by captured_at desc limit 1"""

Q_MATCHS = """with m as (select g.game_id, g.scheduled_at, g.game_type, g.my_result, g.home, g.away, g.home_score, g.away_score, g.teams,
 case when g.teams->'home'->>'id' = '{id}' then 'home' else 'away' end as c
 from silver.hn_games g where '{id}' in (g.teams->'home'->>'id', g.teams->'away'->>'id') and g.home_score is not null
 order by g.scheduled_at desc limit {n})
select m.scheduled_at, m.game_type, m.my_result, coalesce(case when m.c = 'home' then m.away else m.home end,
 nullif(concat_ws(' ', m.teams->(case when m.c = 'home' then 'away' else 'home' end)->>'city', m.teams->(case when m.c = 'home' then 'away' else 'home' end)->>'nickname'), ''),
 m.teams->(case when m.c = 'home' then 'away' else 'home' end)->>'name', 'nom non lu') as adv,
 case when m.c = 'home' then m.home_score else m.away_score end as bp, case when m.c = 'home' then m.away_score else m.home_score end as bc,
 d.teams->m.c->'stats' as nous, d.teams->(case when m.c = 'home' then 'away' else 'home' end)->'stats' as eux,
 (select jsonb_agg(jsonb_build_object('nous', s->>'teamId' = '{id}', 'force', s->>'strength')) from jsonb_array_elements(d.summary->'scoring') s) as buts,
 (select jsonb_agg(jsonb_build_object('nom', p->>'lastname', 'b', b.value)) from jsonb_array_elements(d.players->m.c) p
  join jsonb_each(d.boxscore) b on b.key = p->>'id') as joueurs
from m left join silver.hn_game_detail d using (game_id) order by m.scheduled_at desc"""


def _json(x):
    return json.loads(x) if isinstance(x, str) else x


def joueur(corps, pot_min, pot_max):
    p = _json(corps)
    t = p.get("talents") or {}
    postes = p.get("positions") or ["G"]
    return {"id": p.get("id") or p.get("lastname"), "nom": f"{p.get('firstname', '')} {p.get('lastname', '')}".strip(), "age": p.get("age"), "note": p.get("rating"), "postes": postes,
            "poste": postes[0], "comp": {s["id"]: (s.get("lvl"), bool(s.get("max"))) for s in p.get("skills") or []},
            "forts": t.get("strongest") or [], "faible": t.get("weakest"), "pot_min": pot_min, "pot_max": pot_max,
            "echangeable": bool(p.get("tradable")), "liste": bool(p.get("onTradeBlock")), "en_cours": bool(p.get("tradePending")),
            "gardien": postes[0] == "G", "statut": ""}


def statuer(eq, joueurs, repartir, titulaire):
    """Pose `statut` sur chaque joueur : en trop = au-delà des 20 places (4 C, 4 LW, 4 RW, 3 LD, 3 RD, 2 G), meilleures notes gardées."""
    if eq not in CLUB:
        for j in joueurs:
            j["statut"] = ""
        return joueurs
    _, reste = repartir(joueurs)
    trop = {id(j) for j in reste}
    for j in joueurs:
        if id(j) not in trop:
            s = "échangeable" if j["echangeable"] else ""
        elif not j["echangeable"]:
            s = BLOQUE
        elif j["pot_max"] is None or j["pot_max"] >= titulaire:
            s = GARDER
        else:
            s = ECHANGER
        j["statut"] = s + (" · déjà sur la liste" if j["liste"] else "") + (" · échange en cours" if j["en_cours"] else "")
    return joueurs


def suivre(suivi, equipes, jour):
    """Compare au dernier état gardé et ajoute les changements au journal de la saison. Une équipe non lue ne perd personne."""
    avant, journal = dict(suivi.get("equipes") or {}), list(suivi.get("journal") or [])
    maint = {eq: {j["id"]: [j["nom"], j["note"], j["pot_max"]] for j in e["joueurs"]} for eq, e in equipes.items() if e["joueurs"]}
    for eq in ORDRE:
        if eq not in avant or eq not in maint:
            continue
        for i, (nom, note, pot) in maint[eq].items():
            if i not in avant[eq]:
                venu = next((a for a in CLUB if eq in CLUB and a != eq and i in avant.get(a, {})), None)
                journal.append([jour, eq, f"{nom} : passé de {venu} à {eq}" if venu else f"{nom} : arrivé"])
                continue
            _, n0, p0 = avant[eq][i]
            for quoi, a, b in (("note", n0, note), ("potentiel max", p0, pot)):
                if a is not None and b is not None and a != b:
                    journal.append([jour, eq, f"{nom} : {quoi} {a} → {b}"])
        for i, (nom, _, _) in avant[eq].items():
            if i not in maint[eq] and not (eq in CLUB and any(i in maint.get(a, {}) and i not in avant.get(a, {}) for a in CLUB if a != eq)):
                journal.append([jour, eq, f"{nom} : parti"])
    return {"equipes": {**avant, **maint}, "journal": journal}


def reglages():
    """Bloc `fraicheur` de docs/attentes/jeux/hockeynation.yaml (relu des milliers de fois : config_yaml)."""
    import config_yaml
    return config_yaml.lire(RACINE / "docs" / "attentes" / "jeux" / "hockeynation.yaml")["fraicheur"]


def en_attente(regles=None):
    """Équipes pour qui rien ne se demande : les nations, tant que l'utilisateur n'a pas dit que leurs coachs sont choisis (30/12)."""
    n = (regles or reglages())["nations"]
    return () if n["ouvert"] else tuple(n["equipes"])


def a_reexporter(equipes, aujourdhui, regles=None):
    """Écrans Roster à demander pour les équipes hors club, lus par le plan du jour (aujourdhui_hockeynation.bloc_exports).
    equipes : {équipe: {"jour": AAAA-MM-JJ, ou None si jamais relevé}}. Nos 4 équipes ont leur propre ligne « Roster »."""
    regles = regles or reglages()
    attente, maxi = en_attente(regles), regles["effectif_max_j"]
    return [f"Roster {NOMS[eq]}" for eq, e in equipes.items() if eq not in CLUB and eq not in attente
            and (not e["jour"] or (aujourdhui - dt.date.fromisoformat(str(e["jour"])[:10])).days >= maxi[eq])]


def match(ligne):
    quand, genre, resultat, adv, bp, bc, nous, eux, buts, joueurs = ligne
    nous, eux, buts, joueurs = _json(nous) or {}, _json(eux) or {}, _json(buts) or [], _json(joueurs) or []
    r = str(resultat or "").lower()
    gagne = r.startswith("w") if r else bp > bc
    arrets = sum(x["b"].get("saves") or 0 for x in joueurs)
    subis = sum(x["b"].get("shotsFaced") or 0 for x in joueurs)
    return {"quand": str(quand)[:10], "type": genre, "adv": adv, "bp": bp, "bc": bc, "gagne": gagne, "detail": bool(nous),
            "tp": nous.get("shots"), "tc": eux.get("shots"), "xp": nous.get("xGoalsFor"), "xc": eux.get("xGoalsFor"),
            "ppn": nous.get("ppAttempts") or 0, "ppe": eux.get("ppAttempts") or 0,
            "ppb": sum(1 for b in buts if b["nous"] and b["force"] == "PP"), "pkc": sum(1 for b in buts if not b["nous"] and b["force"] == "PP"),
            "arrets": arrets, "subis": subis, "joueurs": joueurs}


def causes(m, arret_moyen):
    """Pourquoi ce match est perdu, avec ses chiffres ; rien de mesuré = dit tel quel."""
    if not m["detail"]:
        return "page du match pas en base"
    c = []
    if m["tp"] is not None and m["tc"] is not None and m["tc"] > m["tp"]:
        c.append(f"dominé aux tirs {m['tp']}-{m['tc']}")
    if m["subis"] and arret_moyen and 100 * m["arrets"] / m["subis"] < arret_moyen - 3:
        c.append(f"gardien à {round(100 * m['arrets'] / m['subis'])} % (moyenne {round(arret_moyen)} %)")
    if m["pkc"] >= 2:
        c.append(f"{m['pkc']} buts encaissés en infériorité")
    if m["xp"] is not None and m["xc"] is not None and m["xp"] > m["xc"]:
        c.append(f"non mérité : buts attendus {m['xp']:.1f} contre {m['xc']:.1f}".replace(".", ","))
    return " ; ".join(c) or "aucune cause mesurable"


def bilan(matchs):
    vus = [m for m in matchs if m["detail"]]
    moy = lambda g, k: (sum(x[k] or 0 for x in g) / len(g)) if g else None  # noqa: E731
    pct = lambda g, a, b: (100 * sum(x[a] for x in g) / sum(x[b] or 0 for x in g)) if sum(x[b] or 0 for x in g) else None  # noqa: E731
    lignes = {}
    for nom, g in (("victoires", [m for m in vus if m["gagne"]]), ("défaites", [m for m in vus if not m["gagne"]])):
        pk = pct(g, "pkc", "ppe")
        lignes[nom] = {"n": len(g), "tp": moy(g, "tp"), "tc": moy(g, "tc"), "xp": moy(g, "xp"), "xc": moy(g, "xc"),
                       "pp": pct(g, "ppb", "ppn"), "pk": None if pk is None else 100 - pk, "arret": pct(g, "arrets", "subis")}
    cumul = {}
    for m in vus:
        for x in m["joueurs"]:
            b = x["b"]
            if "shotsFaced" in b and b.get("shotsFaced"):
                continue
            c = cumul.setdefault(x["nom"], {"nom": x["nom"], "m": 0, "pts": 0, "diff": 0})
            c["m"] += 1
            c["pts"] += (b.get("goals") or 0) + (b.get("assists") or 0)
            c["diff"] += b.get("diff") or 0
    tous = sorted(cumul.values(), key=lambda c: (-c["pts"], -c["diff"], c["nom"]))
    return {"v": sum(m["gagne"] for m in matchs), "d": sum(not m["gagne"] for m in matchs), "vus": len(vus), "lignes": lignes,
            "arret": pct(vus, "arrets", "subis"), "meilleurs": tous[:3],
            "pires": sorted(cumul.values(), key=lambda c: (c["diff"], c["pts"], c["nom"]))[:3]}


CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#0c1420);--ink:light-dark(#101820,#eef3f8);--mut:light-dark(#4d5a66,#a3b1bf);--line:light-dark(#d5dde4,#2c3a4a)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{max-width:1180px;margin:0 auto;padding:16px}h1{font-size:30px;margin:8px 0}h2{margin:0;padding:8px 12px;border-radius:6px 6px 0 0;color:#fff;font-size:21px}
h3{font-size:16px;margin:16px 0 6px}section{margin:0 0 28px}.scroll{overflow-x:auto}p{margin:6px 0;color:var(--mut)}
table{border-collapse:collapse;width:100%;font-size:14px;margin:0 0 6px}th,td{padding:4px 7px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
th{font-size:12px;text-transform:uppercase}td.c{text-align:center}td.max{font-weight:700;text-align:center}td.txt{white-space:normal;min-width:220px}
.t h2{background:hsl(var(--h) 55% 32%)}.t th,.puce{background:light-dark(hsl(var(--h) 70% 90%),hsl(var(--h) 40% 20%))}
.t tbody tr:nth-child(even) td{background:light-dark(hsl(var(--h) 60% 97%),hsl(var(--h) 30% 11%))}
.puce{display:inline-block;padding:1px 8px;border-radius:10px;font-weight:700}
tr.sell td{background:light-dark(#ffd9d4,#5c1f18)!important;font-weight:600}tr.keep td{background:light-dark(#fff0c2,#4d3d0e)!important}
.v{color:light-dark(#146c2e,#6fd58c);font-weight:700}.d{color:light-dark(#b3142c,#ff7b86);font-weight:700}
nav a{margin-right:6px;text-decoration:none;color:inherit}
"""


def _n(x, dec=0):
    return "–" if x is None else f"{x:.{dec}f}".replace(".", ",")


def _table(tete, lignes):
    return ('<div class="scroll"><table><thead><tr>' + "".join(f"<th>{html.escape(t)}</th>" for t in tete) +
            "</tr></thead><tbody>" + "".join(lignes) + "</tbody></table></div>")


def _td(x, classe=""):
    x = "–" if x is None else x  # sélections : note ou compétence cachée par le jeu
    return f'<td{" class=" + chr(34) + classe + chr(34) if classe else ""}>{html.escape(str(x))}</td>'


def table_joueurs(joueurs, gardiens):
    groupe = [j for j in joueurs if j["gardien"] == gardiens]
    if not groupe:
        return ""
    comps = list(dict.fromkeys(k for j in groupe for k in j["comp"])) if gardiens else list(PATINEUR)
    rang = {"C": 0, "LW": 1, "RW": 2, "LD": 3, "RD": 4, "G": 5}
    lignes = []
    for j in sorted(groupe, key=lambda j: (rang.get(j["poste"], 9), -(j["note"] or 0), j["nom"])):
        classe = "sell" if j["statut"].startswith(ECHANGER) else "keep" if j["statut"].startswith("en trop") else ""
        pot = "inconnu" if j["pot_max"] is None else f"{j['pot_min']}-{j['pot_max']}"
        talents = " ".join(["+" + f for f in j["forts"]] + (["−" + j["faible"]] if j["faible"] else [])) or "–"
        cases = "".join(_td("–" if k not in j["comp"] else j["comp"][k][0], "max" if j["comp"].get(k, (0, False))[1] else "c") for k in comps)
        lignes.append(f'<tr class="{classe}">' + _td("/".join(j["postes"])) + _td(j["nom"]) + _td(j["age"], "c") + _td(j["note"], "c") +
                      _td(pot, "c") + cases + _td(talents) + _td(j["statut"] or "–") + "</tr>")
    return _table(["Poste", "Joueur", "Âge", "Note", "Potentiel", *comps, "Talents", "Échange"], lignes)


def bloc_matchs(matchs, debut=None):
    if not matchs:
        return "<p>Aucun match joué en base.</p>"
    b = bilan(matchs)
    anciens = sum(m["quand"] < debut for m in matchs) if debut else 0
    res = [f"<h3>Matchs : {b['v']} V, {b['d']} D sur les {len(matchs)} derniers ({b['vus']} avec leur page" +
           (f", dont {anciens} de la saison passée" if anciens else "") + ")</h3>"]
    res.append(_table(["Jour", "Adversaire", "Score", "Tirs", "Buts attendus", "PP", "Encaissés en PK", "Gardien", "Pourquoi (défaites)"], [
        "<tr>" + _td(f"{m['quand'][8:10]}/{m['quand'][5:7]}") + _td(m["adv"]) +
        _td(f"{'V' if m['gagne'] else 'D'} {m['bp']}-{m['bc']}", "v" if m["gagne"] else "d") +
        _td("–" if not m["detail"] else f"{m['tp']}-{m['tc']}", "c") + _td(f"{_n(m['xp'], 1)} / {_n(m['xc'], 1)}", "c") +
        _td("–" if not m["detail"] else f"{m['ppb']}/{m['ppn']}", "c") + _td("–" if not m["detail"] else f"{m['pkc']}/{m['ppe']}", "c") +
        _td(f"{m['arrets']}/{m['subis']}" if m["subis"] else "–", "c") + _td("" if m["gagne"] else causes(m, b["arret"]), "txt") + "</tr>"
        for m in matchs]))
    res.append(_table(["Moyenne", "Matchs", "Tirs pour", "Tirs contre", "Buts attendus pour", "contre", "PP %", "PK %", "Arrêts %"], [
        "<tr>" + _td(nom) + _td(x["n"], "c") + "".join(_td(_n(x[k], 1), "c") for k in ("tp", "tc", "xp", "xc")) +
        "".join(_td(_n(x[k]), "c") for k in ("pp", "pk", "arret")) + "</tr>" for nom, x in b["lignes"].items()]))
    liste = lambda g: ", ".join(f"{c['nom']} ({c['pts']} pts, {c['diff']:+d} en {c['m']} m.)" for c in g) or "–"  # noqa: E731
    res.append(f"<p>Les plus productifs : {html.escape(liste(b['meilleurs']))}. Plus mauvais +/- : {html.escape(liste(b['pires']))}.</p>")
    return "".join(res)


def rendre(equipes, aujourdhui, debut=None, journal=()):
    """equipes : {eq: {"jour": AAAA-MM-JJ ou None, "joueurs": [...], "matchs": [...]}}."""
    vente = [(eq, j) for eq in ORDRE for j in equipes.get(eq, {}).get("joueurs", []) if j["statut"].startswith(("À ÉCHANGER", "en trop"))]
    res = [f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>État des équipes Hockey Nation</title>'
           f'<meta name="viewport" content="width=device-width, initial-scale=1"><style>{CSS}</style></head><body><main>'
           f'<h1>État des équipes au {aujourdhui:%d/%m}</h1><nav>' +
           "".join(f'<a href="#{eq}" class="puce" style="--h:{TEINTES[eq]}">{html.escape(NOMS[eq])}</a>' for eq in ORDRE) + "</nav>",
           "<section><h3>Joueurs en trop dans nos équipes</h3><p>En trop = au-delà des 20 places (4 C, 4 LW, 4 RW, 3 LD, 3 RD, 2 G), meilleures notes "
           "gardées. Rouge : à échanger (potentiel max sous le niveau d'un titulaire PRO). Jaune : rien à faire, ils restent en réserve (aucun maximum de 20 n est documenté, 30 en FRM). "
           "Rien n'est mis en vente sans ton accord.</p>"]
    res.append(_table(["Équipe", "Joueur", "Poste", "Âge", "Note", "Potentiel", "Décision"], [
        f'<tr class="{"sell" if j["statut"].startswith(ECHANGER) else "keep"}">'
        f'<td><span class="puce" style="--h:{TEINTES[eq]}">{eq}</span></td>' + _td(j["nom"]) + _td(j["poste"]) + _td(j["age"], "c") + _td(j["note"], "c") +
        _td("inconnu" if j["pot_max"] is None else f"{j['pot_min']}-{j['pot_max']}", "c") + _td(j["statut"]) + "</tr>"
        for eq, j in sorted(vente, key=lambda x: (not x[1]["statut"].startswith(ECHANGER), ORDRE.index(x[0]), x[1]["note"] or 0))]) if vente
        else "<p>Personne en trop.</p>")
    res.append("</section>")
    res.append("<section><h3>Changements de la saison</h3>" + (_table(["Jour", "Équipe", "Changement"], [
        "<tr>" + _td(f"{q[8:10]}/{q[5:7]}") + f'<td><span class="puce" style="--h:{TEINTES[eq]}">{eq}</span></td>' + _td(t, "txt") + "</tr>"
        for q, eq, t in sorted(journal, reverse=True)]) if journal else "<p>Aucun changement depuis le début du suivi (29/12).</p>") + "</section>")
    for eq in ORDRE:
        e = equipes.get(eq) or {"jour": None, "joueurs": [], "matchs": []}
        res.append(f'<section class="t" id="{eq}" style="--h:{TEINTES[eq]}"><h2>{html.escape(NOMS[eq])} · {len(e["joueurs"])} joueurs</h2>')
        if e["jour"] is None:
            res.append("<p>Effectif jamais exporté.</p>")
        else:
            age = (aujourdhui - dt.date.fromisoformat(e["jour"])).days
            res.append(f"<p>Effectif relevé le {e['jour'][8:10]}/{e['jour'][5:7]}" +
                       (f' <span class="d">({age} jours : âges et notes peuvent avoir changé)</span>' if age > VIEUX_J else "") +
                       ". Compétence en gras = au plafond.</p>")
            res.append(table_joueurs(e["joueurs"], False) + table_joueurs(e["joueurs"], True))
        res.append(bloc_matchs(e["matchs"], debut) + _module("lignes_hockeynation").bloc(e.get("lignes")) + "</section>")
    res.append("</main></body></html>")
    return "".join(res)


def lire(s, proj, ids, titulaire):
    equipes = {eq: {"jour": None, "joueurs": [], "matchs": []} for eq in ORDRE}
    for i, eq in ids.items():
        sources = [S_ROSTER.format(id=i)] + ([S_ECHANGES.format(eq=eq)] if eq in ("PRO", "FRM", "U21") else [])
        for source in sources:  # la page des échanges l emporte si elle est plus récente que l effectif
            lignes = s.executer(Q_JOUEURS.format(source=source))[1]
            if lignes and str(lignes[0][0]) >= (equipes[eq]["jour"] or ""):
                equipes[eq]["jour"] = str(lignes[0][0])
                equipes[eq]["joueurs"] = [joueur(corps, lo, hi) for _, corps, lo, hi in lignes]
    for i, eq in ids.items():
        equipes[eq]["matchs"] = [match(x) for x in s.executer(Q_MATCHS.format(id=i, n=MATCHS_MAX))[1]]
    for eq, e in equipes.items():
        statuer(eq, e["joueurs"], proj.repartir, titulaire)
    return equipes


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    proj, me, s = _module("projection_hockeynation"), _module("match_engine_etat"), _module("sql")
    equipes = lire(s, proj, me.EQUIPES_ID, proj.reglages()["niveau_pro"]["titulaire"])
    aujourdhui = dt.date.today()
    debut = str(s.executer("select day1 from gold.hn_today")[1][0][0])[:10]
    suivi = json.loads(SUIVI.read_text(encoding="utf-8")) if SUIVI.exists() else {}
    lg = _module("lignes_hockeynation")
    for eq, a in lg.lire(s, me.EQUIPES_ID, me).items():
        equipes[eq]["lignes"] = a
        print(f"Trios et paires {eq} : {lg.resume(a)}")
    neuf = suivre(suivi, equipes, aujourdhui.isoformat())
    SUIVI.write_text(json.dumps(neuf, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    SORTIE.write_text(rendre(equipes, aujourdhui, debut, neuf["journal"]), encoding="utf-8")
    for eq in ORDRE:
        e = equipes[eq]
        b = bilan(e["matchs"])
        print(f"{eq} | relevé {e['jour']} | {len(e['joueurs'])} joueurs | {b['v']} V {b['d']} D, {b['vus']} pages | en trop : " +
              (", ".join(f"{j['nom']} [{j['statut']}]" for j in e["joueurs"] if j["statut"].startswith(("À ÉCH", "en trop"))) or "personne"))
        for nom, x in b["lignes"].items():
            print(f"   {nom} {x['n']} : tirs {_n(x['tp'], 1)}-{_n(x['tc'], 1)}, attendus {_n(x['xp'], 1)}-{_n(x['xc'], 1)}, PP {_n(x['pp'])}, PK {_n(x['pk'])}, arrêts {_n(x['arret'])}")
    changes = [f"{eq} {t}" for q, eq, t in neuf["journal"] if q == aujourdhui.isoformat()]
    print("Changements du jour : " + (" ; ".join(changes) or "aucun"))
    print(f"Page à publier : {SORTIE.relative_to(RACINE)}")


if __name__ == "__main__":
    main()

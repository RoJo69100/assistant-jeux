"""Étude du moteur de match Hockey Nation au niveau de l'événement (tir, but, pénalité, récupération, retrait du gardien).

But (30/11, consigne de l'utilisateur : « fais des scripts pour que l'analyse serve à quelque chose ») : tirer des 158 matchs
en base (nos 7 équipes et leurs adversaires, environ 45 000 événements) des verdicts sur les réglages du plan de jeu que
l'utilisateur saisit, lus ensuite par la fiche tactique (pipelines/fiche_tactique_hockeynation.py).
Lecture seule (executer() de sql.py). Source : silver.hn_api route /game/:id, dernière capture de chaque match au statut ended.

Usage : python -I pipelines/etude_evenements_hockeynation.py [--ecrire]
  --ecrire : rapport docs/etudes/AAAA-MM-JJ-hockeynation-evenements.md et verdicts outputs/hockeynation/etude-evenements.json

Critères des verdicts (écrits avec le code, le 30/11 ; un changement passe par une ligne datée ici) :
- Retrait du gardien à k buts de retard (pullGoalie1, pullGoalie2) : on compare, à 180 s de la fin, les équipes menées de k buts
  qui retirent ensuite leur gardien et celles qui ne le retirent pas. Part qui égalise avant 60:00 et buts encaissés par match.
  « jamais » si au moins 20 retraits, aucune remontée avec retrait (borne haute de Wilson à 95 % au plus 15 %) et plus de buts
  encaissés avec retrait que sans ; « toujours » si les intervalles de Wilson des remontées sont disjoints en faveur du retrait ;
  sinon aucun verdict (la fiche garde la valeur du jeu). Confiance solide dès 50 retraits, moyenne dès 20.
- Pénalités, récupérations, mises au jeu, buts par tranche de 5 minutes : indices chiffrés dans le rapport, sans verdict de réglage
  (le réglage adverse n'est pas lisible, et le nôtre n'a jamais varié sauf la durée des présences).
Version du moteur : inconnue (aucune date de patch en base) ; les matchs ne sont pas séparés par version.
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I n'ajoute pas le dossier du script
import match_engine_etat as me  # noqa: E402
import sql as sqlmod  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
SORTIE_JSON = RACINE / "outputs" / "hockeynation" / "etude-evenements.json"
TYPES = ("Goal", "Shot", "Missed", "Penalty", "Takeaway", "Giveaway", "Faceoff", "Hit", "Pull", "Back On Ice")
PAGE = 25
FIN = 3600
FENETRE_FIN = 180   # 30/11 : les retraits ont lieu à 103 s (1 but) et 144 s (2 buts) de la fin en moyenne
MIN_RETRAITS, MIN_SOLIDE, BORNE_MAX = 20, 50, 0.15

Q_MATCHS = """select endpoint, count(*) as captures from silver.hn_api where route = '/game/:id' and body->>'status' = 'ended'
 group by endpoint"""
Q_EVENEMENTS = """with g as (select distinct on (endpoint) endpoint, body from silver.hn_api
 where route = '/game/:id' and body->>'status' = 'ended' and endpoint in ({liste}) order by endpoint, captured_at desc)
select endpoint, body->>'scheduledAt' as quand, body->'teams'->'home'->>'id' as h, body->'teams'->'away'->>'id' as a,
 (e->>'time')::int as tps, e->>'type' as ty, e->>'teamId' as team, e->>'strength' as st, e->>'emptyNet' as en,
 e->'penalty'->>'minutes' as pm
from g, jsonb_array_elements(g.body->'events') e where e->>'type' in ({types})"""


def extraire(executer):
    """{endpoint: {'quand', 'h', 'a', 'ev': [(t, type, équipe, strength, emptyNet, minutes)]}} trié par temps."""
    _, lignes = executer(f"select * from ({Q_MATCHS}) t")   # sql_ro rend une liste nue pour une requête non enveloppée
    endpoints = [l[0] for l in lignes]
    types = ", ".join(sqlmod.litteral(t) for t in TYPES)
    matchs = {}
    for i in range(0, len(endpoints), PAGE):
        liste = ", ".join(sqlmod.litteral(e) for e in endpoints[i:i + PAGE])
        cols, rows = executer(f"select * from ({Q_EVENEMENTS.format(liste=liste, types=types)}) t")
        for r in rows:
            d = dict(zip(cols, r))
            m = matchs.setdefault(d["endpoint"], {"quand": d["quand"], "h": d["h"], "a": d["a"], "ev": []})
            m["ev"].append((d["tps"], d["ty"], d["team"], d["st"], str(d["en"]).lower() == "true", int(d["pm"]) if d["pm"] else None))
    for m in matchs.values():
        m["ev"].sort(key=lambda e: e[0])
    return matchs


def score_a(m, t, equipe):
    """(buts pour, buts contre) de `equipe` à l'instant t (buts à t compris)."""
    pour = sum(1 for e in m["ev"] if e[1] == "Goal" and e[0] <= t and e[2] == equipe)
    contre = sum(1 for e in m["ev"] if e[1] == "Goal" and e[0] <= t and e[2] != equipe)
    return pour, contre


def retrait(matchs):
    """Retrait du gardien. {k: {'retraits', 'marque', 'encaisse', 'avec': {...}, 'sans': {...}}} pour k = 1 et 2 buts de retard."""
    out = {k: {"retraits": 0, "marque": 0, "encaisse": 0, "avec": {"n": 0, "egalise": 0, "bp": 0, "bc": 0},
               "sans": {"n": 0, "egalise": 0, "bp": 0, "bc": 0}} for k in (1, 2)}
    for m in matchs.values():
        ev = m["ev"]
        for i, e in enumerate(ev):
            if e[1] != "Pull" or e[0] < FIN - 600:
                continue
            pour, contre = score_a(m, e[0], e[2])
            k = contre - pour
            if k not in out:
                continue
            out[k]["retraits"] += 1
            fin = next((x for x in ev[i + 1:] if x[1] in ("Goal", "Back On Ice")), None)
            if fin and fin[1] == "Goal":
                out[k]["marque" if fin[2] == e[2] else "encaisse"] += 1
        for equipe in (m["h"], m["a"]):
            pour, contre = score_a(m, FIN - FENETRE_FIN, equipe)
            k = contre - pour
            if k not in out:
                continue
            retire = any(x[1] == "Pull" and x[2] == equipe and FIN - FENETRE_FIN <= x[0] < FIN for x in ev)
            g = out[k]["avec" if retire else "sans"]
            bp = sum(1 for x in ev if x[1] == "Goal" and FIN - FENETRE_FIN < x[0] <= FIN and x[2] == equipe)
            bc = sum(1 for x in ev if x[1] == "Goal" and FIN - FENETRE_FIN < x[0] <= FIN and x[2] != equipe)
            g["n"] += 1
            g["egalise"] += bp - bc >= k
            g["bp"] += bp
            g["bc"] += bc
    return out


def verdict_retrait(r):
    """{'valeur': indice du réglage (0 jamais, 2 toujours) ou None, 'confiance', 'raison'} selon les critères du docstring."""
    avec, sans = r["avec"], r["sans"]
    if avec["n"] < MIN_RETRAITS or not sans["n"]:
        return {"valeur": None, "confiance": "faible", "raison": f"{avec['n']} retraits mesurés, moins de {MIN_RETRAITS}"}
    wa, ws = me.wilson(avec["egalise"], avec["n"]), me.wilson(sans["egalise"], sans["n"])
    bca, bcs = avec["bc"] / avec["n"], sans["bc"] / sans["n"]
    conf = "solide" if avec["n"] >= MIN_SOLIDE else "moyenne"
    chiffres = (f"à {FENETRE_FIN} s de la fin, {avec['egalise']} égalisations sur {avec['n']} avec retrait (IC95 {wa[0]:.0%}–{wa[1]:.0%}) contre "
                f"{sans['egalise']} sur {sans['n']} sans ; buts encaissés {bca:.2f} contre {bcs:.2f} par match")
    if avec["egalise"] == 0 and wa[1] <= BORNE_MAX and bca > bcs:
        return {"valeur": 0, "confiance": conf, "raison": "retirer ne rapporte rien : " + chiffres}
    if wa[0] > ws[1]:
        return {"valeur": 2, "confiance": conf, "raison": "retirer fait égaliser plus souvent : " + chiffres}
    return {"valeur": None, "confiance": "faible", "raison": "indéterminé (intervalles qui se chevauchent) : " + chiffres}


def penalites(matchs):
    """Coût d'une pénalité : buts en supériorité et buts adverses dans les 120 s après une pénalité mineure."""
    n = buts_adv = 0
    for m in matchs.values():
        ev = m["ev"]
        for i, e in enumerate(ev):
            if e[1] == "Penalty" and e[5] == 2:
                n += 1
                buts_adv += sum(1 for x in ev[i + 1:] if x[0] <= e[0] + 120 and x[1] == "Goal" and x[2] != e[2] and x[3] == "PP")
    return {"mineures": n, "buts_pp_contre": buts_adv}


def transitions(matchs, fenetre=10):
    """P(tir de l'équipe dans `fenetre` s) après une récupération, une perte (tir adverse) ou une mise au jeu gagnée ; base = tirs par fenêtre."""
    res = {k: [0, 0] for k in ("Takeaway", "Giveaway", "Faceoff")}
    tirs = duree = 0
    for m in matchs.values():
        ev = m["ev"]
        tirs += sum(1 for x in ev if x[1] in ("Shot", "Goal", "Missed"))
        duree += FIN * 2
        for i, e in enumerate(ev):
            if e[1] not in res:
                continue
            tireur_vise = e[2] if e[1] != "Giveaway" else None
            suite = [x for x in ev[i + 1:] if x[0] <= e[0] + fenetre and x[1] in ("Shot", "Goal", "Missed")]
            ok = any((x[2] == tireur_vise) if tireur_vise else (x[2] != e[2]) for x in suite)
            res[e[1]][0] += ok
            res[e[1]][1] += 1
    base = tirs / (duree / fenetre) if duree else 0
    return {"base": base, **{k: {"k": v[0], "n": v[1]} for k, v in res.items()}}


def buts_par_tranche(matchs, equipes):
    """Buts pour et contre de nos équipes par tranche de 5 minutes de période (1 à 4) : fatigue en fin de période."""
    out = {q: [0, 0] for q in range(1, 5)}
    for m in matchs.values():
        for equipe in (m["h"], m["a"]):
            if equipe not in equipes:
                continue
            for x in m["ev"]:
                if x[1] == "Goal" and x[0] < FIN:
                    q = min(4, (x[0] % 1200) // 300 + 1)
                    out[q][0 if x[2] == equipe else 1] += 1
    return out


def etudier(matchs, jour):
    r = retrait(matchs)
    verdicts = {f"pullGoalie{k}": verdict_retrait(r[k]) for k in (1, 2)}
    pen = penalites(matchs)
    tr = transitions(matchs)
    pro = buts_par_tranche(matchs, {me.ID_PRO} if hasattr(me, "ID_PRO") else {i for i, e in me.EQUIPES_ID.items() if e == "PRO"})
    n_ev = sum(len(m["ev"]) for m in matchs.values())
    l = [f"# Hockey Nation — étude des événements du moteur ({jour})", "",
         f"Étude, lecture seule. {len(matchs)} matchs terminés en base (nos équipes et leurs adversaires), {n_ev} événements lus. "
         "Script : `pipelines/etude_evenements_hockeynation.py`. Version du moteur inconnue.", "",
         "## 1. Retrait du gardien (verdict lu par la fiche tactique)", "",
         "| retard | retraits | but pour pendant le retrait | but encaissé | à 180 s de la fin : égalisent avec retrait | sans retrait | verdict |",
         "|---|---|---|---|---|---|---|"]
    for k in (1, 2):
        x, v = r[k], verdicts[f"pullGoalie{k}"]
        val = {0: "jamais", 2: "toujours", None: "aucun (garder la valeur du jeu)"}[v["valeur"]]
        l.append(f"| {k} but{'s' if k > 1 else ''} | {x['retraits']} | {x['marque']} | {x['encaisse']} | "
                 f"{x['avec']['egalise']}/{x['avec']['n']} | {x['sans']['egalise']}/{x['sans']['n']} | {val} ({v['confiance']}) |")
    taux = pen["buts_pp_contre"] / pen["mineures"] if pen["mineures"] else 0
    l += ["", "## 2. Coût d'une pénalité mineure (indice)", "",
          f"{pen['mineures']} pénalités de 2 minutes ; {pen['buts_pp_contre']} buts adverses en supériorité dans les 120 s : "
          f"**{taux:.2f} but encaissé par pénalité**. Indice pour l'agressivité : chaque pénalité évitée vaut ce chiffre ; "
          "l'effet du réglage d'agressivité sur le nombre de pénalités n'est pas mesurable (réglage adverse illisible, le nôtre n'a pas varié).",
          "", "## 3. Ce qui suit une récupération, une perte, une mise au jeu (indice pour la pression sur le palet)", "",
          "| événement | tir dans les 10 s | part (IC95) | base (tir d'une équipe par tranche de 10 s) |", "|---|---|---|---|"]
    for k, lib in (("Takeaway", "récupération : tir de l'équipe qui récupère"), ("Giveaway", "perte : tir de l'adversaire"),
                   ("Faceoff", "mise au jeu : tir de l'équipe indiquée par l'événement")):
        x = tr[k]
        w = me.wilson(x["k"], x["n"]) or (0, 0)
        l.append(f"| {lib} | {x['k']}/{x['n']} | {x['k'] / x['n']:.1%} ({w[0]:.1%}–{w[1]:.1%}) | {tr['base']:.1%} |" if x["n"] else f"| {lib} | 0/0 | — | — |")
    l += ["", "## 4. Buts du PRO par tranche de 5 minutes de période (indice de fatigue)", "",
          "| tranche | buts pour | buts contre |", "|---|---|---|"]
    for q in range(1, 5):
        l.append(f"| {(q - 1) * 5}–{q * 5} min | {pro[q][0]} | {pro[q][1]} |")
    l += ["", "Ce qui prouverait que c'est faux : un verdict qui change de sens quand les matchs suivants entrent en base (le script se relance)."]
    return "\n".join(l), {"jour": str(jour), "matchs": len(matchs), "evenements": n_ev, "verdicts": verdicts,
                          "penalite_buts": round(taux, 3)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ecrire", action="store_true")
    a = ap.parse_args()
    jour = dt.date.today()
    matchs = extraire(sqlmod.executer)
    rapport, verdicts = etudier(matchs, jour)
    sys.stdout.reconfigure(encoding="utf-8")
    print(rapport)
    if a.ecrire:
        f = RACINE / "docs" / "etudes" / f"{jour}-hockeynation-evenements.md"
        f.write_text(rapport + "\n", encoding="utf-8")
        SORTIE_JSON.parent.mkdir(parents=True, exist_ok=True)
        SORTIE_JSON.write_text(json.dumps(verdicts, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"\nÉcrit : {f.relative_to(RACINE)} et {SORTIE_JSON.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

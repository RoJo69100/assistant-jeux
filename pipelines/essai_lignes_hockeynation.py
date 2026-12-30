"""Échange de deux trios décidé avec l'utilisateur (outputs/hockeynation/lineup-decidee.json) : rappel, puis jugement.

29/12, utilisateur : « l'échange L3/L4 doit apparaître dans le que faire de demain ». Le plan porte la ligne tant que le dernier export
Lineups de l'équipe ne montre pas les six cases, avec le prochain match où la saisie compte (jamais entre le verrou, 1 h avant le match,
et la fin du match : −30 %). Ensuite il compte les matchs joués avec les nouveaux trios et tranche seul.
Un match compte si le dernier export d'avant son verrou montre l'échange, et si l'export suivant, s'il existe, le montre encore.
Les tirs et les buts de chaque trio viennent de lignes_hockeynation (5 contre 5, présence reconstituée). Lecture seule.

Verdict, sur la part de tirs des deux trios ensemble (c'est elle que l'échange doit monter), avant contre depuis :
- à partir de `a_juger` matchs, « garder » ou « annuler » si l'écart a au moins 80 % de chances d'être du bon côté (Z) ;
- sinon « pas assez clair, encore N matchs » ; à MAX_MATCHS on tranche au plus probable. Seuils fixés par Claude, à valider.
« garder » ou « annuler » s'écrit dans lineup-decidee.json : le verdict ne change plus, et la fiche ne force plus un échange annulé.
"""
import datetime as dt
import json
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lignes_hockeynation as lg  # noqa: E402

try:
    from zoneinfo import ZoneInfo
    PARIS = ZoneInfo("Europe/Paris")
except Exception:  # noqa: BLE001 - tzdata absent : heure d'hiver
    PARIS = dt.timezone(dt.timedelta(hours=1))

Z = 0.84
MAX_MATCHS = 10
VERROU = dt.timedelta(hours=1)
DUREE = dt.timedelta(hours=3)      # au-delà, le match est fini (même seuil que la requête « jeux »)
RAPPEL_VERDICT = 2  # jours où le verdict gardé est redit
DELAI_NUIT = dt.timedelta(minutes=30)  # verrou plus proche : le match suivant est donné aussi (le plan sort à 00:11, lu le matin)

Q_SAISIES = """select captured_at, body->0->'lines' as lignes from silver.hn_api where route = '/team/:id/lineups'
 and endpoint like '%/{id}/%' and body->0->>'id' = 'A' and captured_at >= '{depuis}' order by captured_at"""


def _json(x):
    return json.loads(x) if isinstance(x, str) else x


def paris(x):
    """Heure de Paris sans fuseau ; une heure déjà sans fuseau est gardée telle quelle."""
    d = x if isinstance(x, dt.datetime) else dt.datetime.fromisoformat(str(x).replace("Z", "+00:00"))
    return d.astimezone(PARIS).replace(tzinfo=None) if d.tzinfo else d


def appliquee(lignes, cases):
    """Vrai si la lineup exportée porte chaque case décidée."""
    l = _json(lignes) or {}
    return bool(l) and all((l.get(k.split(" ", 1)[0]) or {}).get(k.split(" ", 1)[1]) == v for k, v in cases.items())


def saisie_le(releves, cases):
    """Heure du premier export qui montre l'échange, tant que le dernier le montre encore ; None sinon. releves : [(date, lignes)] triés."""
    vu = None
    for quand, lignes in releves or []:
        vu = (vu or paris(quand)) if appliquee(lignes, cases) else None
    return vu


def matchs_avec(jeux, releves, cases):
    """Matchs joués avec les nouveaux trios."""
    res = []
    for j in jeux:
        if not j.get("my_result"):
            continue
        debut = paris(j["scheduled_at"])
        avant = [l for q, l in releves or [] if paris(q) <= debut - VERROU]
        apres = [l for q, l in releves or [] if paris(q) >= debut]
        if avant and appliquee(avant[-1], cases) and (not apres or appliquee(apres[0], cases)):
            res.append(j)
    return res


def mesurer(matchs, releves, cases, me):
    """{matchs, L3: {tirs, buts}, L4: …} en 5 contre 5. matchs : [{quand, events, joueurs}]."""
    if not matchs:
        return None
    dernier = max(paris(m["quand"]) for m in matchs) + dt.timedelta(days=1)
    r = [(paris(q).replace(tzinfo=dt.timezone.utc).isoformat(), _json(l)) for q, l in releves]
    r.append((dernier.replace(tzinfo=dt.timezone.utc).isoformat(), r[-1][1]))  # aucun export après le dernier match : lineup supposée inchangée
    a = lg.analyser([{**m, "quand": paris(m["quand"]).replace(tzinfo=dt.timezone.utc).isoformat()} for m in matchs], r, me)
    par_trio = {u["ids"]: u for u in a["sortes"]["Trio"]["unites"]}
    vide = {"tp": 0, "tc": 0, "bp": 0, "bc": 0}
    res = {"matchs": a["matchs"]}
    for li in sorted({k.split(" ", 1)[0] for k in cases}):
        u = par_trio.get(frozenset(v for k, v in cases.items() if k.startswith(li + " ")), vide)
        res[li] = {"tirs": (u["tp"], u["tc"]), "buts": (u["bp"], u["bc"])}
    return res


def lire_mesure(executer, matchs, releves, cases, equipe_id, me):
    """Pages des matchs joués avec les nouveaux trios, puis mesure ; None si aucune page n'est en base."""
    ids = [str(j["game_id"]) for j in matchs if j.get("detail")][-MAX_MATCHS:]
    if not ids:
        return None
    lot = ",".join(f"'{i}'" for i in ids)
    lus = executer(lg.Q_DETAIL.format(id=equipe_id, lot=lot))[1]
    return mesurer([{"quand": q, "events": _json(ev) or [], "joueurs": _json(pl) or []} for _, q, ev, pl in lus], releves, cases, me)


def chance_du_pire(couples):
    """Probabilité que le hasard seul donne, parmi ces trios, un trio aussi bas que le pire observé (calcul exact : les tirs pour sont
    répartis au hasard entre les trios, chacun gardant son nombre de tirs). Tient compte du fait qu'on a cherché le pire ; les tirs y sont
    supposés indépendants, la vraie probabilité est donc un peu plus haute."""
    n_tot, k_tot = sum(a + b for a, b in couples), sum(a for a, _ in couples)
    p = k_tot / n_tot

    def z(n, k):
        return (k - n * p) / (n * p * (1 - p) * (n_tot - n) / (n_tot - 1)) ** 0.5
    pire = min(z(a + b, a) for a, b in couples)
    facons = [1]
    for a, b in couples:
        n = a + b
        sommes = [0] * (len(facons) + n)
        for k in range(n + 1):
            if z(n, k) > pire + 1e-9:
                c = comb(n, k)
                for i, x in enumerate(facons):
                    sommes[i + k] += x * c
        facons = sommes
    return 1 - facons[k_tot] / comb(n_tot, k_tot)


def _z(avant, apres, joues=1, total=1):
    """Écart de part de tirs en écarts-types ; joues, total : le même rythme de tirs prolongé jusqu'à `total` matchs."""
    n1, n2 = sum(avant), sum(apres)
    if not n1 or not n2:
        return 0.0
    p = (avant[0] + apres[0]) / (n1 + n2)
    return (apres[0] / n2 - avant[0] / n1) / (p * (1 - p) * (1 / n1 + joues / (n2 * total))) ** 0.5


def juger(avant, apres, n, a_juger):
    """(verdict, matchs encore à jouer) ; verdict vide avant a_juger matchs."""
    if n < a_juger:
        return "", a_juger - n
    z = _z(avant, apres)
    if abs(z) >= Z or n >= MAX_MATCHS:
        return "garder" if z >= 0 else "annuler", 0
    return "pas assez clair", next((k for k in range(1, MAX_MATCHS - n) if abs(_z(avant, apres, n, n + k)) >= Z), MAX_MATCHS - n)


def _plus(*couples):
    return tuple(map(sum, zip(*couples)))


def _t(couple):
    return f"{couple[0]}-{couple[1]}"


def _n(n):
    return f"{n} match" + ("s" if n > 1 else "")


def _comptes(decision, mesure):
    """({tirs, buts} des deux trios avant, les mêmes depuis)."""
    return tuple({q: _plus(x["L3"][q], x["L4"][q]) for q in ("tirs", "buts")} for x in (decision["constat"], mesure))


def definitif(decision, mesure):
    """« garder » ou « annuler » quand c'est tranché, None sinon."""
    if not mesure or not decision.get("constat"):
        return None
    avant, depuis = _comptes(decision, mesure)
    verdict, _ = juger(avant["tirs"], depuis["tirs"], mesure["matchs"], decision.get("a_juger", 5))
    return verdict if verdict in ("garder", "annuler") else None


def garder_verdict(fichier, eq, verdict, jour):
    """Écrit le verdict dans lineup-decidee.json ; le premier écrit reste."""
    tout = json.loads(Path(fichier).read_text(encoding="utf-8"))
    if not tout[eq].get("verdict"):
        tout[eq].update(verdict=verdict, juge_le=jour.isoformat())
        Path(fichier).write_text(json.dumps(tout, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def ou_saisir(jeux, nom, maintenant):
    """Lignes : prochain match où la saisie compte, et le match verrouillé à ne pas toucher. jeux=None : programme non lu."""
    if jeux is None:
        return [f"Programme non lu à ce passage : saisis après le match en cours, jamais dans l'heure d'avant un match (−30 %), puis exporte la page Lineups de {nom}."]
    a_venir = sorted(((paris(j["scheduled_at"]), j) for j in jeux if not j.get("my_result") and j.get("status") != "ended"
                      and paris(j["scheduled_at"]) + DUREE > maintenant), key=lambda x: x[0])
    contre = lambda j: (j["away"] if j.get("home_is_mine") else j["home"]) or "adversaire inconnu"  # noqa: E731
    proches = [x for x in a_venir if x[0] - VERROU <= maintenant + DELAI_NUIT]
    libre = next((x for x in a_venir if x not in proches), None)
    out = []
    if libre:
        out.append(f"À saisir avant le {libre[0] - VERROU:%d/%m %H:%M} (match contre {contre(libre[1])} à {libre[0]:%H:%M}), "
                   f"puis exporte la page Lineups de {nom}.")
    else:
        quand = "dès la fin du match" if proches else "dès maintenant"
        out.append(f"À saisir {quand}, puis exporte la page Lineups de {nom}. Match suivant pas encore en base : exporte le programme de {nom}.")
    for d, j in proches:
        ferme = d - VERROU
        out.append(f"Match contre {contre(j)}, {d:%d/%m %H:%M} : verrouillé {'depuis' if ferme <= maintenant else 'à'} {ferme:%H:%M}, "
                   "ne change rien ensuite avant la fin du match (−30 %).")
    return out


def constat(decision):
    """D'où vient l'échange, et ce que le hasard aurait donné."""
    c, noms = decision.get("constat"), decision["noms"]
    if not c:
        return ""
    tous = lambda quoi: [tuple(c["L3"][quoi]), tuple(c["L4"][quoi])] + [tuple(x[quoi]) for x in c["autres"]]  # noqa: E731
    tirs, buts = chance_du_pire(tous("tirs")), chance_du_pire(tous("buts"))
    dit = lambda p: f"{round(100 * p)} fois sur 100 par hasard, " + ("donc plus fort que le hasard" if p < 0.05 else "rien de prouvé")  # noqa: E731
    return (f"Constat de départ, {c['matchs']} matchs : {noms['L4']}, le pire de {len(tous('tirs'))} trios. Tirs {_t(c['L4']['tirs'])} : un pire trio aussi bas arrive "
            f"{dit(tirs)}. Buts {_t(c['L4']['buts'])} : {dit(buts)}.")


def bloc(decision, nom, jeux, releves, mesure, maintenant, lien):
    """Lignes du plan : rappel de saisie, puis compte des matchs, puis verdict. releves=None : base non lue."""
    noms, cases, c = decision["noms"], decision["cases"], decision.get("constat")
    jour = dt.date.fromisoformat(decision["date"])
    out, titre = [f"### {nom} : échange L3/L4", ""], f"Échange L3/L4 décidé le {jour:%d/%m}"
    if decision.get("verdict") == "annuler" and saisie_le(releves, cases) is None:  # annulé avant toute saisie : ne rien faire saisir
        juge = dt.date.fromisoformat(decision["juge_le"])
        if (maintenant.date() - juge).days > RAPPEL_VERDICT:
            return []
        return [*out, f"{titre}, annulé le {juge:%d/%m} avant saisie : {decision.get('motif', 'l’écart ne tient pas')}. "
                f"Ne le saisis pas, {noms['L4']} reste en L3.", ""]
    if decision.get("verdict") and decision["juge_le"] != maintenant.date().isoformat():
        juge = dt.date.fromisoformat(decision["juge_le"])
        suite = "l'échange reste" if decision["verdict"] == "garder" else f"remets {noms['L4']} en L3 et {noms['L3']} en L4, la fiche le redonne"
        return [*out, f"Jugé le {juge:%d/%m} : {decision['verdict']}, {suite}.", ""] if (maintenant.date() - juge).days <= RAPPEL_VERDICT else []
    vu = saisie_le(releves, cases)
    if vu is None:
        out.append(f"🟧 {titre}, pas encore saisi : {noms['L3']} en L3, {noms['L4']} en L4. {lien}"
                   + (" (Lineups non lu à ce passage)" if releves is None else ""))
        out += [""] + [y for x in ou_saisir(jeux, nom, maintenant) for y in (x, "")]
        return out + ([constat(decision), ""] if c else [])
    joues = matchs_avec(jeux or [], releves, cases)
    n, a_juger = len(joues), decision.get("a_juger", 5)
    out.append(f"{titre}, saisi le {vu:%d/%m %H:%M} : {_n(n)} sur {a_juger} avant le jugement." if n < a_juger else f"{titre}, saisi le {vu:%d/%m %H:%M} : {_n(n)} joués.")
    out.append("")
    if n and mesure is None:
        sans = sum(not j.get("detail") for j in joues)
        out += [f"Trios : {f'{_n(sans)} sans page en base, exporte-les' if sans else 'tirs non lus à ce passage'}.", ""]
    elif n and c:
        if mesure["matchs"] < n:
            out += [f"{_n(n - mesure['matchs'])} joué{'s' if n - mesure['matchs'] > 1 else ''} sans page lisible en base : exporte les pages.", ""]
        avant, depuis = _comptes(decision, mesure)
        verdict, encore = juger(avant["tirs"], depuis["tirs"], mesure["matchs"], a_juger)
        if verdict:
            quoi = {"garder": "", "annuler": f" : remets {noms['L4']} en L3 et {noms['L3']} en L4", "pas assez clair": f", encore {_n(encore)}"}[verdict]
            force = "" if abs(_z(avant["tirs"], depuis["tirs"])) >= Z or verdict == "pas assez clair" else " (écart faible, tranché au plus probable)"
            out += [f"**Verdict : {verdict}**{quoi}. Tirs des deux trios : {_t(depuis['tirs'])} depuis, {_t(avant['tirs'])} avant{force}.", ""]
        out += [f"| Trio | Ligne | Tirs avant ({c['matchs']} matchs) | Buts avant | Tirs depuis ({_n(mesure['matchs'])}) | Buts depuis |", "|---|---|---|---|---|---|"]
        for li, autre in (("L3", "L4"), ("L4", "L3")):
            out.append(f"| {noms[li]} | {autre} → {li} | {_t(c[li]['tirs'])} | {_t(c[li]['buts'])} | {_t(mesure[li]['tirs'])} | {_t(mesure[li]['buts'])} |")
        out += [f"| Les deux |  | {_t(avant['tirs'])} | {_t(avant['buts'])} | {_t(depuis['tirs'])} | {_t(depuis['buts'])} |", ""]
    return out + ([constat(decision), ""] if c else [])

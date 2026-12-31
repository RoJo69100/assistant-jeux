"""Hockey Nation : ce que le plan a déjà demandé ou dit, et le même effectif partout (30/12, utilisateur : « ça fait la 10e fois », « en trop ? Arnold ?
pourtant il est dans la lineup », « tu ne parles pas de Jóhannesson, tu n'es pas à jour ? »).

Mémoire du plan : outputs/hockeynation/suivi-plan.json (à commiter), écrite par aujourdhui_hockeynation.main :
- demandes : {match: {quand, temps, match}} : la page d'un match se demande une fois, jamais deux ;
- arrivees : [{nom, depuis}] : un joueur arrivé (Frenzy, échange) garde sa ligne « Bouge X » jusqu'à ce qu'il soit dans la bonne équipe ;
- refus : {nom: jour} : un refus se dit une fois ;
- restent : {nom: jour} : en trop en PRO, l'utilisateur a dit « on attend » : plus redemandé (écrit par la session).
Un seul effectif : celui de projection_hockeynation.effectif_base (dernier Roster de chaque équipe, mouvements déclarés). La composition proposée par la
fiche PRO dit qui joue ; tous les autres joueurs PRO sont en trop. Aucune lecture en base ici. Test : python -I pipelines/test_suivi_hockeynation.py
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_tactique_hockeynation as ft  # noqa: E402

FICHIER = Path(__file__).resolve().parent.parent / "outputs" / "hockeynation" / "suivi-plan.json"
CLUB = ("PRO", "FRM", "U21", "U17")
REPRISE = dt.timedelta(minutes=30)  # même étape relancée (page à publier) : la demande reste affichée
GARDE_J = 14                        # jours où une arrivée ou un refus reste en mémoire
AGE_U17, AGE_U21 = 17, 21           # âge pendant la saison (projection_hockeynation.AGE_MAX)
ECART_PRO = 3                       # points de note au-dessus du plus faible aligné à son poste pour monter en PRO


def lire(fichier=None):
    f = Path(fichier or FICHIER)
    lu = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    return {"demandes": {}, "arrivees": [], "refus": {}, "restent": {}, **lu}


def ecrire(suivi, jour, fichier=None):
    """Garde les deux dernières semaines d'arrivées et de refus, et les 40 dernières demandes."""
    limite = (jour - dt.timedelta(days=GARDE_J)).isoformat()
    net = {"demandes": dict(sorted(suivi["demandes"].items(), key=lambda x: x[1]["quand"])[-40:]),
           "arrivees": [a for a in suivi["arrivees"] if a["depuis"] >= limite], "refus": {n: j for n, j in suivi["refus"].items() if j >= limite}, "restent": suivi.get("restent") or {}}
    Path(fichier or FICHIER).write_text(json.dumps(net, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return net


# ---------------------------------------------------------------- une demande par match

def deja_demande(suivi, match, maintenant, temps):
    """Demandé à une étape d'avant ? La même étape relancée dans la demi-heure la montre encore."""
    e = (suivi or {}).get("demandes", {}).get(str(match))
    if not e:
        return False
    quand = dt.datetime.fromisoformat(e["quand"])
    return not (maintenant is not None and e.get("temps") == temps and dt.timedelta(0) <= maintenant - quand <= REPRISE)


def refus_neufs(refus, suivi, jour):
    """Refus jamais dits un jour d'avant."""
    dits = (suivi or {}).get("refus", {})
    return [r for r in refus if dits.get(r["nom"], jour.isoformat()) >= jour.isoformat()]


# ---------------------------------------------------------------- un seul effectif

def _net(nom):
    return re.sub(r"\s+", " ", str(nom or "")).strip().lower()


def meme(a, b):
    """« van Hoorn » et « Aiden van Hoorn » : le même joueur."""
    a, b = _net(a), _net(b)
    return bool(a and b) and (a == b or a.endswith(" " + b) or b.endswith(" " + a))


def court(nom):
    return str(nom).split(" ", 1)[-1]


def trouver(nom, noms):
    return next((n for n in noms if meme(n, nom)), None)


def alignes(fiche):
    """{nom: première case} de la composition proposée par la fiche ; None sans fiche."""
    if not fiche:
        return None
    res = {}
    for (ligne, poste), nom in ft.cases_fiche(fiche).items():
        res.setdefault(re.sub(r" \(parti\)$", "", nom), "gardien" if ligne == "G" else f"{ligne} {poste}")
    return res or None


def arrivees(joueurs, connus, suivi, jour):
    """[{nom, depuis}] : ceux gardés en mémoire et encore chez nous, puis ceux qu'aucune de nos équipes n'avait au dernier état.
    connus : {équipe: {id: [nom, …]}} d'etat-equipes.json ; une équipe absente : on ne sait pas, personne n'est déclaré arrivé."""
    noms = [j["nom"] for j in joueurs]
    res = [{"nom": n, "depuis": a["depuis"]} for a in (suivi or {}).get("arrivees", []) if (n := trouver(a["nom"], noms))]
    if connus and all(connus.get(e) for e in CLUB):
        avant = {_net(v[0]) for e in CLUB for v in connus[e].values()}
        res += [{"nom": n, "depuis": jour.isoformat()} for n in noms if _net(n) not in avant and not any(a["nom"] == n for a in res)]
    return res


def destination(j, joueurs, jouent, en_plus=()):
    """(équipe où il doit être, pourquoi). jouent : alignes() ou None ; en_plus : noms PRO sans place, à défaut de composition."""
    if j["equipe"] == "PRO":
        if jouent is not None and (n := trouver(j["nom"], jouent)):
            return "PRO", f"il joue en {jouent[n]}"
        if jouent is None and j["nom"] not in en_plus:
            return "PRO", "il est dans les 20"
        pourquoi = "il n'a pas de place dans la composition PRO"
    else:
        pourquoi = "il n'est pas nettement meilleur que les joueurs PRO à son poste"
        pros = [k for k in joueurs if k["equipe"] == "PRO" and k["note"] is not None and set(k["postes"]) & set(j["postes"]) and trouver(k["nom"], jouent or ())]
        faible = min(pros, key=lambda k: k["note"], default=None)
        if faible and j["note"] is not None and j["note"] >= faible["note"] + ECART_PRO and j["age"] > AGE_U17:
            return "PRO", f"il vaut {j['note']:.0f}, {court(faible['nom'])} qui joue vaut {faible['note']:.0f}"
    return ("U17" if j["age"] <= AGE_U17 else "U21" if j["age"] <= AGE_U21 else "FRM"), pourquoi


def lignes_arrivees(arrives, joueurs, jouent, en_plus, jour):
    """(lignes, {nom: équipe} des joueurs à bouger). « Bouge X » reste jusqu'à ce que ce soit fait ; « X reste » se dit le premier jour."""
    par_nom, out, bouger = {j["nom"]: j for j in joueurs}, [], {}
    for a in arrives:
        j = par_nom[a["nom"]]
        eq, pourquoi = destination(j, joueurs, jouent, en_plus)
        if eq == "PRO" != j["equipe"] and j.get("sans_contrat_pro"):  # 31/12 : sans contrat pro, il ne peut pas monter
            eq, pourquoi = j["equipe"], "pas de contrat pro"
        qui = f"{j['nom']} ({j['poste']}, {j['age']} ans" + (f", {j['note']:.0f})" if j["note"] is not None else ")")
        if eq != j["equipe"]:
            bouger[j["nom"]] = eq
            out.append(f"Bouge {qui} de {j['equipe']} en {eq} : {pourquoi}")
        elif a["depuis"] >= jour.isoformat():
            out.append(f"{qui} reste en {eq} : {pourquoi}")
    return out, bouger


def en_trop(joueurs, jouent, sauf=()):
    """Joueurs PRO qui ne sont dans aucune case de la composition proposée ; `sauf` : ceux qui ont déjà leur ligne « Bouge »."""
    v = [j for j in joueurs if j["equipe"] == "PRO" and not trouver(j["nom"], jouent) and j["nom"] not in sauf]
    return sorted(v, key=lambda j: (-(j["note"] or 0), j["nom"]))


def phrase_en_trop(joueurs, jouent, sauf=(), restent=None):
    """À décider : les joueurs en trop dont on n'a pas encore parlé ; ceux que l'utilisateur garde (28/12 : « on attend ») ont une ligne pour le détail."""
    trop = en_trop(joueurs, jouent, sauf)
    gardes = [j for j in trop if any(meme(j["nom"], n) for n in restent or ())]
    dit = lambda js: ", ".join(f"{court(j['nom'])} ({j['poste']}, " + ("note pas lue" if j["note"] is None else f"{j['note']:.0f}") + ")" for j in js)  # noqa: E731
    neufs = [j for j in trop if j not in gardes]
    return [f"En trop en PRO, dans aucune ligne de la composition : {dit(neufs)}."] * bool(neufs) + [f"Restent en PRO sans jouer, tu as dit d'attendre : {dit(gardes)}."] * bool(gardes)


def deplacer(rangs, joueurs, bouger):
    """Plan d'entraînement (dicts de gold.hn_training_plan) où chaque joueur est dans l'équipe où il doit être : celle de l'effectif, puis celle
    où il doit bouger. L'ordre de l'équipe d'arrivée est refait sur la même clé que la vue : marge de progression, âge, note."""
    res, touchees = [], set()
    for r in (dict(x) for x in rangs):
        memes = [j for j in joueurs if meme(j["nom"], r["joueur"])]
        j = next((x for x in memes if x["equipe"] == r["team_level"]), memes[0] if memes else None)
        eq = bouger.get(j["nom"], j["equipe"]) if j else r["team_level"]
        if eq != r["team_level"]:
            touchees |= {eq, r["team_level"]}
            r = {**r, "team_level": eq, "coach": ""}
        res.append(r)
    for eq in touchees:
        ici = [r for r in res if r["team_level"] == eq and r.get("ordre") is not None]
        ici.sort(key=(lambda r: (-float(r["marge"] or 0), r["age"] or 0, -(r["note"] or 0))) if all("marge" in r for r in ici) else (lambda r: r["ordre"]))
        for n, r in enumerate(ici, 1):
            r["ordre"] = n
    return sorted(res, key=lambda r: (CLUB.index(r["team_level"]) if r["team_level"] in CLUB else len(CLUB), r["ordre"] is None, r["ordre"] or 0))


def controle(joueurs, plan, jouent, bouger, partis=()):
    """Phrases où la composition, l'entraînement et l'effectif ne disent pas la même chose ; [] : tout le monde est d'accord.
    plan : {équipe: [(rang, nom, …)]} des seules équipes rendues."""
    ou = {j["nom"]: bouger.get(j["nom"], j["equipe"]) for j in joueurs}
    out = []
    for eq, rangs in plan.items():
        ici, noms = [n for n, e in ou.items() if e == eq], [r[1] for r in rangs]
        recus = {j["nom"] for j in joueurs if j.get("recu")}  # 31/12 : reçu dans un échange, pas encore à l'entraînement du jeu
        manque = [court(n) for n in ici if n not in recus and not any(meme(n, x) for x in noms)]
        inconnus = [x for x in noms if not any(meme(n, x) for n in ici) and not any(meme(p, x) for p in partis)]
        out += [f"{', '.join(manque)} : dans l'effectif {eq}, pas dans son entraînement"] if manque else []
        out += [f"{', '.join(inconnus)} : à l'entraînement {eq}, pas dans son effectif"] if inconnus else []
    partis = [n for n in jouent or () if not any(j["equipe"] == "PRO" and meme(j["nom"], n) for j in joueurs)]
    return out + ([f"{', '.join(partis)} : dans la composition PRO, pas dans l'effectif PRO"] if partis else [])

"""Avancement par jeu (point A, 15/12/2026) : six portes par jeu, chacune avec sa preuve → docs/avancement.md.

  python -I pipelines/avancement.py                 mesure les 6 jeux et les jeux lite, écrit docs/avancement.md
                                                    (lance contrat_core.py, ≈ 6 min ; --sans-contrat pour s'en passer)
  python -I pipelines/avancement.py --porte passage-7j [--jeu hockeynation]
                                                    code 0 si chacun des 7 derniers jours a un que-faire et aucun base-indisponible
  python -I pipelines/avancement.py --porte niveau-1    code 0 si les 4 autres jeux ont C et R et les 16 jeux lite le niveau 1
  python -I pipelines/avancement.py --porte matchengine code 0 si chaque expérience E1-E5 a un verdict et sa source, et un n
                                                    du compteur corrigé (experiences_deduites.etats, même que le que-faire)

Règles des portes : docs/attentes/avancement.yaml. Base en lecture seule (pipelines/sql.py), une requête à la fois.
Jamais un pourcentage sans preuve : rendre() refuse une porte sans preuve. Tests : test_avancement.py.
"""
import argparse
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
RACINE = ICI.parent
CONF = RACINE / "docs" / "attentes" / "avancement.yaml"
SORTIE = RACINE / "docs" / "avancement.md"
EXPERIENCES = RACINE / "docs" / "attentes" / "experiences-amicales-basketvibe.yaml"
PARIS = ZoneInfo("Europe/Paris")
AUTRES = ("hardwood", "derbymanager", "teamsoccer", "sixzeroleague")
PORTES = {"passage-7j": "passage-7j", "niveau-1": "niveau-1", "matchengine": "matchengine"}


def charger_conf(chemin=CONF) -> dict:
    import yaml
    return yaml.safe_load(Path(chemin).read_text(encoding="utf-8")) or {}


def _jm(d: dt.date) -> str:
    return f"{d:%d/%m}"


def _liste(jours) -> str:
    return ", ".join(_jm(d) for d in sorted(jours))


def _milliers(v) -> str:
    return f"{int(round(float(v))):,}".replace(",", " ")


# ---- P : plan quotidien ------------------------------------------------------------------------------------------------

def jours_plan(base: Path, jour: dt.date, n: int = 7) -> list:
    """Les n derniers jours : jusqu'à aujourd'hui si son passage a écrit (que-faire ou base-indisponible), sinon jusqu'à hier."""
    fait = any((Path(base) / f"{p}-{jour:%Y-%m-%d}.md").is_file() for p in ("que-faire", "base-indisponible"))
    fin = jour if fait else jour - dt.timedelta(days=1)
    return [fin - dt.timedelta(days=k) for k in range(n - 1, -1, -1)]


def porte_plan(base: Path, jour: dt.date, n: int = 7) -> tuple:
    base = Path(base)
    jours = jours_plan(base, jour, n)
    manquants = [d for d in jours if not (base / f"que-faire-{d:%Y-%m-%d}.md").is_file()]
    pannes = [d for d in jours if (base / f"base-indisponible-{d:%Y-%m-%d}.md").is_file()]
    try:
        lieu = base.relative_to(RACINE).as_posix()
    except ValueError:
        lieu = "/".join(base.parts[-2:])
    preuve = f"{lieu}/ du {_jm(jours[0])} au {_jm(jours[-1])} : {n - len(manquants)}/{n} que-faire"
    if manquants and len(manquants) < n:
        preuve += f" (manquants : {_liste(manquants)})"
    if pannes:
        preuve += f" ; base-indisponible le {_liste(pannes)}"
    return not manquants and not pannes, preuve


# ---- C : collecte fraîche -----------------------------------------------------------------------------------------------

def porte_collecte(info, jour: dt.date, fraiche_h: int = 24, n: int = 7, rythme: str = "quotidien", hebdo_j: int = 7) -> tuple:
    """info = {"age_h": heures depuis la dernière capture, "jours": dates de Paris avec au moins une capture} ou None.
    rythme quotidien : dernière capture de moins de `fraiche_h` h ET une capture chacun des `n` jours d'avant ;
    rythme hebdomadaire : dernière capture de moins de `hebdo_j` jours (avancement.yaml, portes.C.rythme)."""
    if rythme not in ("quotidien", "hebdomadaire"):
        return False, f"rythme inconnu : {rythme} (docs/attentes/avancement.yaml, portes.C.rythme)"
    if not info or info.get("age_h") is None:
        return False, f"rythme {rythme} ; bronze.raw_pages : aucune capture"
    age = float(info["age_h"])
    if rythme == "hebdomadaire":
        ok = age < hebdo_j * 24
        return ok, (f"rythme hebdomadaire (capture de moins de {hebdo_j} j) ; bronze.raw_pages : dernière capture il y a "
                    f"{age / 24:.0f} j ({age:.0f} h)")
    attendus = [jour - dt.timedelta(days=k) for k in range(n, 0, -1)]
    trous = [d for d in attendus if d not in info.get("jours", set())]
    preuve = f"rythme quotidien ; bronze.raw_pages : dernière capture il y a {age:.0f} h ; " + (
        f"une capture chacun des {n} jours du {_jm(attendus[0])} au {_jm(attendus[-1])}" if not trous
        else f"jours sans capture : {_liste(trous)}")
    return age < fraiche_h and not trous, preuve


SQL_AGE = ("select lower(game) as g, round(extract(epoch from now() - max(inserted_at)) / 3600, 1) as age_h "
           "from bronze.raw_pages group by 1")
SQL_JOURS = ("select lower(game) as g, (inserted_at at time zone 'Europe/Paris')::date::text as j from bronze.raw_pages "
             "where inserted_at > now() - interval '9 days' group by 1, 2")


def lire_collecte(executer) -> dict:
    """{jeu: {"age_h", "jours"}} en deux requêtes lues l'une après l'autre."""
    _, lignes = executer(SQL_AGE)
    res = {g: {"age_h": float(a) if a is not None else None, "jours": set()} for g, a in lignes}
    _, lignes = executer(SQL_JOURS)
    for g, j in lignes:
        res.setdefault(g, {"age_h": None, "jours": set()})["jours"].add(dt.date.fromisoformat(str(j)[:10]))
    return res


# ---- B : base (contrat core) --------------------------------------------------------------------------------------------

def lire_contrat(sortie: str) -> dict:
    """Sortie de contrat_core.py → {jeu: [lignes ❌]}."""
    res, jeu = {}, None
    for l in sortie.splitlines():
        m = re.match(r"## (\S+)", l)
        if m:
            jeu = m.group(1)
            res[jeu] = []
        elif jeu and "❌" in l:
            res[jeu].append(l)
    return res


def porte_base(jeu: str, contrat) -> tuple:
    """contrat : dict de lire_contrat, ou str = raison pour laquelle le contrat n'a pas été lancé."""
    if isinstance(contrat, str):
        return False, f"contrat_core.py non lancé ({contrat})"
    if jeu not in contrat:
        return False, "contrat_core.py : jeu absent de la sortie"
    ko = contrat[jeu]
    if not ko:
        return True, "contrat_core.py : aucun ❌"
    detail = []
    for l in ko[:3]:
        c = [x.strip() for x in l.strip("|").split("|")]
        detail.append(" ".join(x for x in (c[0], c[2] if len(c) > 2 else "", re.sub(r"^dernier jour \S+ \((\d+ j)\)$", r"\1", c[3]) if len(c) > 3 else "") if x))
    plus = f", +{len(ko) - 3}" if len(ko) > 3 else ""
    return False, f"contrat_core.py : {len(ko)} contrôle{'s' if len(ko) > 1 else ''} ❌ ({'; '.join(detail)}{plus})"


def lancer_contrat() -> dict:
    r = subprocess.run([sys.executable, "-I", str(ICI / "contrat_core.py")], cwd=RACINE, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=900)
    return lire_contrat(r.stdout)


# ---- R : règles et fiche ------------------------------------------------------------------------------------------------

def porte_regles(jeu: str, racine: Path = RACINE) -> tuple:
    skills = [d for d in (Path(racine) / ".claude" / "skills").glob(f"{jeu}-*") if d.is_dir()]
    refs = sum(len(list((d / "references").glob("*.md"))) for d in skills)
    fiche = Path(racine) / "docs" / "fiches" / jeu / "resume.md"
    if not fiche.is_file():
        return False, f"docs/fiches/{jeu}/resume.md absent"
    preuve = f"{len(skills)} skills, {refs} références ; docs/fiches/{jeu}/resume.md"
    return refs > 0, preuve


# ---- J : jugé ------------------------------------------------------------------------------------------------------------

def porte_juge(jeu: str, n: int = 3, racine: Path = RACINE) -> tuple:
    if not (ICI / "jugement.py").is_file():
        return False, "pipelines/jugement.py absent"
    import jugement
    return jugement.serie(jeu, n, racine)


# ---- G : gain en jeu -----------------------------------------------------------------------------------------------------

def porte_gain(jeu: str, lignes, semaines: int = 4, force_min: float = 1.0) -> tuple:
    """lignes : lignes de aujourdhui.MESURE_SQL (dicts : lundi, rank, force_moy, n, solde, capacite_invest), tout ordre.
    Lundi courant contre le lundi `semaines` semaines avant : passée si le rang s'améliore OU si la force gagne au moins
    `force_min` point ; le solde ne compte pas, sauf une capacité d'investissement négative au lundi courant (règle du 15/12)."""
    if jeu != "basketvibe":
        return False, "non mesurable"
    if not lignes:
        return False, "kpi_hebdo.py : aucun lundi mesuré"
    par_lundi = {dt.date.fromisoformat(str(l["lundi"])[:10]): l for l in lignes}
    lc = max(par_lundi)
    lp = lc - dt.timedelta(weeks=semaines)
    tete = f"kpi_hebdo.py, lundi {_jm(lc)} contre {_jm(lp)} : "
    if lp not in par_lundi:
        return False, tete + f"lundi du {_jm(lp)} non mesuré"
    c, p = par_lundi[lc], par_lundi[lp]
    if None in (c.get("rank"), p.get("rank")):
        return False, tete + "rang illisible"
    rc, rp = int(c["rank"]), int(p["rank"])
    rang_ok = rc < rp
    morceaux = [f"rang {rp} → {rc}" + (" (gagné)" if rang_ok else " (recul)" if rc > rp else "")]
    force_ok = False
    if c.get("n") == 7 and p.get("n") == 7 and c.get("force_moy") is not None and p.get("force_moy") is not None:
        fc, fp = float(c["force_moy"]), float(p["force_moy"])
        ecart = round(fc - fp, 1)
        force_ok = ecart >= force_min
        morceaux.append(f"force {fp:.1f} → {fc:.1f} ({ecart:+.1f})".replace(".", ","))
    else:
        morceaux.append("force illisible (moins de 7 joueurs)")
    cap = c.get("capacite_invest")
    cap_ko = cap is not None and float(cap) < 0
    if cap_ko:
        morceaux.append(f"capacité d'investissement négative ({_milliers(cap)})")
    return (rang_ok or force_ok) and not cap_ko, tete + ", ".join(morceaux)


def lire_kpi(executer, semaines: int = 4) -> list:
    import importlib.util
    spec = importlib.util.spec_from_file_location("aujourdhui", ICI / "aujourdhui.py")
    auj = importlib.util.module_from_spec(spec)
    sys.modules["aujourdhui"] = auj
    spec.loader.exec_module(auj)
    cols, lignes = executer(auj.MESURE_SQL.format(n=semaines))
    return [dict(zip(cols, l)) for l in lignes]


# ---- Jeux lite et matchengine --------------------------------------------------------------------------------------------

def niveau_1_lite(e: dict) -> bool:
    return bool(e.get("captures")) and bool(e.get("regles")) and bool(e.get("fiche"))


def lire_lite() -> list:
    import jeux_lite as jl
    captures, discord = jl.lire_base()
    lignes, _ = jl.lignes_etat(jl.charger(), captures, discord)
    return [e for e in lignes if e["niveau"] == "lite"]


def porte_matchengine(verdicts: dict, ids: list, racine: Path = RACINE, etats: dict = None) -> tuple:
    """Ouverte si chaque expérience a un verdict et sa source (docs/attentes/avancement.yaml) et au moins un amical compté.
    15/12 : le n vient du compteur corrigé (experiences_deduites.etats, réglage joué en base, version en vigueur), le même que
    la ligne d'état du que-faire ; plus d'un n écrit à la main. `etats` absent : ancien contrôle (n du YAML)."""
    manque = []
    for i in ids:
        v = (verdicts or {}).get(i) or {}
        n = sum(etats[i]["etat"]["par_niveau"].values()) if etats is not None and i in etats else v.get("n")
        if not v.get("verdict") or not n or not v.get("source") or not (Path(racine) / str(v["source"])).is_file():
            manque.append(i)
    lignes = " ; ".join(etats[i]["texte"] for i in ids if i in etats) if etats is not None else ""
    if manque:
        return False, (f"expériences sans verdict, n ou source : {', '.join(manque)} (docs/attentes/avancement.yaml, matchengine)"
                       + (f" ; compteur : {lignes}" if lignes else ""))
    return True, "verdicts : " + " ; ".join(f"{i} {verdicts[i]['verdict']} ({verdicts[i]['source']})" for i in ids) \
        + (f" ; compteur : {lignes}" if lignes else "")


def etats_experiences() -> dict:
    """Compteur corrigé du jour (Paris), lu dans la base : experiences_deduites.etats sur gold.bv_amical_reglage."""
    import yaml

    import experiences_deduites as xd
    import sql
    cols, rows = sql.executer(xd.REQUETE_REGLAGE)
    conf = yaml.safe_load(EXPERIENCES.read_text(encoding="utf-8")) or {}
    return xd.etats([r if isinstance(r, dict) else dict(zip(cols, r)) for r in rows], conf, dt.datetime.now(PARIS).date())


def ids_experiences() -> list:
    import yaml
    return [e["id"] for e in (yaml.safe_load(EXPERIENCES.read_text(encoding="utf-8")) or {}).get("experiences") or []]


# ---- Rendu ---------------------------------------------------------------------------------------------------------------

def rendre(d: dict) -> str:
    """d = {"genere", "jeux": [{"jeu", "portes": [{"lettre", "nom", "ok", "preuve"}] × 6}], "lite": [...]}. Déterministe."""
    for j in d["jeux"]:
        if len(j["portes"]) != 6 or any(not str(p.get("preuve") or "").strip() for p in j["portes"]):
            raise ValueError(f"{j['jeu']} : 6 portes avec chacune sa preuve attendues (jamais un pourcentage sans preuve)")
    t = ["# Avancement par jeu", "",
         f"Généré le {d['genere']} (Paris) par `python -I pipelines/avancement.py` ; règles des portes : `docs/attentes/avancement.yaml`.",
         "✅ porte passée, ❌ non passée ; chaque porte donne sa preuve. Score = portes passées sur 6.", "",
         "| Jeu | Score | % | " + " | ".join(p["lettre"] for p in d["jeux"][0]["portes"]) + " |" if d["jeux"] else "",
         "|---|---|---|" + "---|" * 6 if d["jeux"] else ""]
    for j in d["jeux"]:
        x = sum(p["ok"] for p in j["portes"])
        t.append(f"| {j['jeu']} | {x}/6 | {round(100 * x / 6)} % | " + " | ".join("✅" if p["ok"] else "❌" for p in j["portes"]) + " |")
    for j in d["jeux"]:
        x = sum(p["ok"] for p in j["portes"])
        t += ["", f"## {j['jeu']} — {x}/6 ({round(100 * x / 6)} %)", "", "| Porte | | Preuve |", "|---|---|---|"]
        t += [f"| {p['lettre']} {p['nom']} | {'✅' if p['ok'] else '❌'} | {p['preuve']} |" for p in j["portes"]]
    t += ["", "## Jeux lite (pipelines/jeux_lite.py etat)", "", "Pas de score sur 6. Niveau 1 = captures, pages de règles et fiche.", "",
          "| Jeu | Captures (dernière) | Pages de règles | Fiche | Niveau 1 | Prochaine action |", "|---|---|---|---|---|---|"]
    for e in d.get("lite") or []:
        cap = f"{e['captures']} ({e['derniere']})" if e.get("derniere") else str(e["captures"])
        t.append(f"| {e['slug']} | {cap} | {e['regles']} | {'oui' if e['fiche'] else 'non'} | {'✅' if niveau_1_lite(e) else '❌'} | {e['action']} |")
    return "\n".join(t) + "\n"


# ---- Mesure complète -----------------------------------------------------------------------------------------------------

def _creneau_passage(maintenant) -> str:
    """Nom du créneau bloqué (docs/attentes/passages.yaml) si `maintenant` y tombe : la base reste au passage."""
    import yaml
    conf = yaml.safe_load((RACINE / "docs" / "attentes" / "passages.yaml").read_text(encoding="utf-8")) or {}
    t = maintenant.astimezone(PARIS)
    for p in conf.get("passages") or []:
        if p.get("actif"):
            h = dt.datetime.combine(t.date(), dt.time.fromisoformat(str(p["heure"])), tzinfo=PARIS)
            if h - dt.timedelta(minutes=conf["avant_min"]) <= t < h + dt.timedelta(minutes=conf["apres_min"]):
                return f"créneau du passage de {p['heure']}"
    return ""


def _args_collecte(conf: dict, jeu: str) -> dict:
    pc = conf["portes"]["C"]
    return {"fraiche_h": pc["fraiche_h"], "n": pc["jours_sans_trou"], "rythme": (pc.get("rythme") or {}).get(jeu, "quotidien"),
            "hebdo_j": pc.get("hebdo_j", 7)}


def mesurer(sans_contrat: bool = False) -> dict:
    import sql
    conf = charger_conf()
    maintenant = dt.datetime.now(PARIS)
    jour = maintenant.date()
    creneau = _creneau_passage(maintenant)
    if creneau:
        sys.exit(f"Refusé : {creneau} (docs/attentes/passages.yaml) ; relance hors du créneau.")
    try:
        collecte = lire_collecte(sql.executer)
    except (SystemExit, Exception) as e:  # noqa: BLE001
        collecte = {"__erreur__": f"{e}"[:120]}
    contrat = "--sans-contrat" if sans_contrat else lancer_contrat()
    try:
        kpi = lire_kpi(sql.executer, conf["portes"]["G"]["semaines"])
    except (SystemExit, Exception) as e:  # noqa: BLE001
        kpi = None
    jeux = []
    for jeu in conf["jeux"]:
        if "__erreur__" in collecte:
            c = (False, f"bronze.raw_pages : requête en échec ({collecte['__erreur__']})")
        else:
            c = porte_collecte(collecte.get(jeu), jour, **_args_collecte(conf, jeu))
        g = porte_gain(jeu, kpi, conf["portes"]["G"]["semaines"], conf["portes"]["G"]["force_min"]) if jeu != "basketvibe" or kpi is not None else (False, "kpi_hebdo.py : requête en échec")
        resultats = [("C", c), ("B", porte_base(jeu, contrat)), ("R", porte_regles(jeu)),
                     ("P", porte_plan(RACINE / "outputs" / jeu, jour, conf["portes"]["P"]["jours"])),
                     ("J", porte_juge(jeu, conf["portes"]["J"]["serie"])), ("G", g)]
        jeux.append({"jeu": jeu, "portes": [{"lettre": l, "nom": conf["portes"][l]["nom"], "ok": ok, "preuve": preuve}
                                            for l, (ok, preuve) in resultats]})
    try:
        lite = lire_lite()
    except (SystemExit, Exception):  # noqa: BLE001
        lite = []
    return {"genere": f"{maintenant:%d/%m/%Y à %H:%M}", "jeux": jeux, "lite": lite}


def porte_niveau_1() -> tuple:
    import sql
    conf = charger_conf()
    jour = dt.datetime.now(PARIS).date()
    collecte = lire_collecte(sql.executer)
    ko = []
    for jeu in AUTRES:
        c, r = porte_collecte(collecte.get(jeu), jour, **_args_collecte(conf, jeu)), porte_regles(jeu)
        if not c[0]:
            ko.append(f"{jeu} C ({c[1]})")
        if not r[0]:
            ko.append(f"{jeu} R ({r[1]})")
    lite = lire_lite()
    sans = [e["slug"] for e in lite if not niveau_1_lite(e)]
    if sans:
        ko.append(f"jeux lite sans niveau 1 : {len(sans)}/{len(lite)} ({', '.join(sans)})")
    return not ko, "niveau 1 atteint" if not ko else " ; ".join(ko)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--porte", choices=sorted(PORTES))
    p.add_argument("--jeu", default="basketvibe")
    p.add_argument("--sans-contrat", action="store_true")
    a = p.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    if a.porte == "passage-7j":
        ok, preuve = porte_plan(RACINE / "outputs" / a.jeu, dt.datetime.now(PARIS).date())
    elif a.porte == "niveau-1":
        ok, preuve = porte_niveau_1()
    elif a.porte == "matchengine":
        ok, preuve = porte_matchengine((charger_conf().get("matchengine") or {}).get("verdicts") or {}, ids_experiences(),
                                       etats=etats_experiences())
    else:
        texte = rendre(mesurer(a.sans_contrat))
        SORTIE.write_text(texte, encoding="utf-8")
        print(texte)
        return 0
    print(f"porte {a.porte}{' ' + a.jeu if a.porte == 'passage-7j' else ''} : {'ouverte' if ok else 'fermée'} — {preuve}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

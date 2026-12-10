"""Jeux lite : registre, état mesuré en base, nouveaux jeux, calendrier de la semaine, contrôle des fiches.

  python -I pipelines/jeux_lite.py etat                     une ligne par jeu (existant, lite) : captures, règles, Discord, fiche, rythme, prochaine action
  python -I pipelines/jeux_lite.py nouveau <slug> --nom "…" --famille … --domaine d1 [--domaine d2]
  python -I pipelines/jeux_lite.py installer                régénère docs/jeux-lite/installer.md depuis le registre
  python -I pipelines/jeux_lite.py semaine [--jeu slug] [--semaine AAAA-Wnn]
  python -I pipelines/jeux_lite.py verifier-fiches [--jeu slug]

Registre : docs/jeux-lite/registre.yaml. L'avancement d'un jeu se mesure par requête (bronze.raw_pages,
bronze.discord_messages), jamais par déclaration. Requêtes l'une après l'autre (transport de pipelines/sql.py).
Tests : test_jeux_lite.py.
"""
import argparse
import re
import sys
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parent.parent
REGISTRE = RACINE / "docs" / "jeux-lite" / "registre.yaml"
FAMILLES = {"football", "basket", "hockey", "autres-sports-equipe", "cricket", "sport-individuel", "equipe-courses"}
NIVEAUX = {"complet", "existant", "lite"}
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
REGLES_SQL = "(manual|help|rules|faq|guide|wiki|regle|handbook)"
SOURCE = re.compile(r"\[(M|D|O)\]")
SLUG = re.compile(r"^[a-z][a-z0-9]{1,30}$")
DOMAINE = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$")


# ---------- registre ----------

def charger(chemin: Path = REGISTRE) -> dict:
    return yaml.safe_load(Path(chemin).read_text(encoding="utf-8"))


def confirme(j: dict) -> bool:
    """Domaine prouvé (URL + titre lu) et au moins un domaine : seul cas où un script est généré."""
    p = j.get("domaine_preuve")
    return isinstance(p, dict) and bool(p.get("url")) and bool(p.get("titre")) and bool(j.get("domaines"))


def valider(reg: dict) -> list:
    """Écarts du registre (liste vide = valide)."""
    ecarts, vus, doms = [], set(), {}
    for j in reg.get("jeux") or []:
        s = j.get("slug", "?")
        if not SLUG.match(str(s)):
            ecarts.append(f"{s} : slug invalide")
        if s in vus:
            ecarts.append(f"{s} : slug en double")
        vus.add(s)
        for champ in ("nom", "famille", "niveau", "domaines", "domaine_preuve", "rythme"):
            if champ not in j:
                ecarts.append(f"{s} : champ {champ} absent")
        if j.get("famille") not in FAMILLES:
            ecarts.append(f"{s} : famille inconnue {j.get('famille')!r}")
        if j.get("niveau") not in NIVEAUX:
            ecarts.append(f"{s} : niveau inconnu {j.get('niveau')!r}")
        p = j.get("domaine_preuve")
        if p == "a_confirmer":
            if j.get("domaines"):
                ecarts.append(f"{s} : domaine a_confirmer mais domaines renseignés")
        elif not confirme(j):
            ecarts.append(f"{s} : domaine_preuve sans url/titre ou sans domaine")
        for d in j.get("domaines") or []:
            if not DOMAINE.match(str(d)):
                ecarts.append(f"{s} : domaine invalide {d!r}")
            if d in doms:
                ecarts.append(f"{s} : domaine {d} en double avec {doms[d]}")
            doms[d] = s
        for t in j.get("rythme") or []:
            if not isinstance(t, dict) or t.get("jour") not in JOURS + ["tous"] or not re.match(r"^\d{2}:\d{2}$", str(t.get("heure", ""))) \
                    or not t.get("quoi"):
                ecarts.append(f"{s} : tâche de rythme invalide {t!r}")
    return ecarts


def jeux_etat(reg: dict) -> list:
    return [j for j in reg["jeux"] if j["niveau"] in ("existant", "lite")]


# ---------- état ----------

def prochaine_action(j: dict, e: dict) -> str:
    """e : captures, regles, discord, fiche (bool), rythme (nombre de tâches). Ordre fixé par le plan du 10/12."""
    s = j["slug"]
    if not confirme(j):
        return "donne l'adresse du jeu"
    if e["captures"] == 0:
        return "installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu"
    if e["regles"] == 0:
        return "ouvre le manuel, la FAQ, le guide"
    if e["discord"] == 0:
        return f"exporte le Discord en .txt dans data/discord/{s}/ puis python pipelines/import_discord.py {s}"
    if not e["fiche"] and (e["discord"] >= 200 or e["regles"] >= 3):
        return f"dis à Claude : fiche {s}"
    if e["rythme"] == 0:
        return "dis-moi ce qu'il y a à faire cette semaine"
    return "montre ta compo ou dis cette semaine"


def fiche(slug: str, racine: Path = RACINE) -> tuple:
    """(présente, nombre de lignes sourcées [M]/[D]/[O]) de docs/fiches/<slug>/resume.md."""
    f = racine / "docs" / "fiches" / slug / "resume.md"
    if not f.is_file():
        return False, 0
    return True, sum(1 for l in f.read_text(encoding="utf-8").splitlines() if SOURCE.search(l))


def lire_base() -> tuple:
    """Deux requêtes, l'une après l'autre. captures {game: (n, dernière date, pages de règles)} ;
    discord {game: (n, du, au, salons)} ; game en minuscules."""
    import sql  # noqa: PLC0415 (pipelines/sql.py, transport HTTPS en session cloud)
    _, lignes = sql.executer(
        "select lower(game) as g, count(*) as n, max(captured_at)::date::text as d, "
        f"count(*) filter (where page_type ~* '{REGLES_SQL}') as r from bronze.raw_pages group by 1")
    captures = {g: (int(n), d, int(r)) for g, n, d, r in lignes}
    _, lignes = sql.executer(
        "select lower(game) as g, count(*) as n, min(posted_at)::date::text as du, max(posted_at)::date::text as au, "
        "count(distinct channel) as s from bronze.discord_messages group by 1")
    discord = {g: (int(n), du, au, int(s)) for g, n, du, au, s in lignes}
    return captures, discord


def lignes_etat(reg: dict, captures: dict, discord: dict, racine: Path = RACINE) -> tuple:
    """(lignes, hors_registre) ; hors_registre = {game: (captures, discord)} des valeurs de la base absentes du registre."""
    captures = {k.lower(): v for k, v in captures.items()}
    discord = {k.lower(): v for k, v in discord.items()}
    lignes = []
    for j in jeux_etat(reg):
        s = j["slug"]
        n, der, r = captures.get(s, (0, None, 0))
        dn, du, au, sal = discord.get(s, (0, None, None, 0))
        present, sourcees = fiche(s, racine)
        e = {"slug": s, "niveau": j["niveau"], "domaine": ", ".join(j["domaines"]) or "a_confirmer", "captures": n, "derniere": der,
             "regles": r, "discord": dn, "du": du, "au": au, "salons": sal, "fiche": present, "sourcees": sourcees,
             "rythme": len(j.get("rythme") or [])}
        e["action"] = prochaine_action(j, e)
        lignes.append(e)
    connus = {j["slug"] for j in reg["jeux"]}
    hors = {g: (captures.get(g, (0,))[0], discord.get(g, (0,))[0]) for g in set(captures) | set(discord) if g not in connus}
    return lignes, hors


def tableau_etat(lignes: list, hors: dict) -> str:
    t = ["| jeu | niveau | domaine | captures (dernière) | pages de règles | Discord (du → au, salons) | fiche (lignes sourcées) | rythme | prochaine action |",
         "|---|---|---|---|---|---|---|---|---|"]
    for e in lignes:
        cap = f"{e['captures']} ({e['derniere']})" if e["captures"] else "0"
        dis = f"{e['discord']} ({e['du']} → {e['au']}, {e['salons']} salons)" if e["discord"] else "0"
        fi = f"oui ({e['sourcees']})" if e["fiche"] else "non"
        t.append(f"| {e['slug']} | {e['niveau']} | {e['domaine']} | {cap} | {e['regles']} | {dis} | {fi} | {e['rythme']} | {e['action']} |")
    t.append("")
    t.append("Valeurs de game en base absentes du registre : " + (
        "; ".join(f"{g} (captures {c}, Discord {d})" for g, (c, d) in sorted(hors.items())) if hors else "aucune"))
    return "\n".join(t)


# ---------- ligne de commande ----------

def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sous = p.add_subparsers(dest="cmd", required=True)
    sous.add_parser("etat")
    a = p.parse_args(argv)
    reg = charger()
    ecarts = valider(reg)
    if ecarts:
        print("Registre invalide :\n" + "\n".join(ecarts))
        return 1
    if a.cmd == "etat":
        captures, discord = lire_base()
        print(tableau_etat(*lignes_etat(reg, captures, discord)))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.exit(main())

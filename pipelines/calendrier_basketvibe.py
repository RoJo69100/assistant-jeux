"""Calendrier BasketVibe des 8 jours à venir, produit par le code (29/12/2026, utilisateur : « je veux que tout soit fait en sorte que ça
soit reproductible » ; « tu m'as jamais rien dit pour Personnel, tu dois le rajouter dans le calendrier »).

Mêmes règles que le plan : docs/attentes/jeux/basketvibe.yaml (etat_jour.exports_periodiques, evenements, calendrier ; fraicheur.traitement),
dates des derniers relevés et matchs lus en base. Rien n'est écrit à la main.

  python -I pipelines/calendrier_basketvibe.py      écrit outputs/basketvibe/calendrier.md et l'affiche
"""
import datetime as dt
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "pipelines"))

CONFIG = RACINE / "docs" / "attentes" / "jeux" / "basketvibe.yaml"
SORTIE = RACINE / "outputs" / "basketvibe" / "calendrier.md"
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
COLONNES = ["Jour", "Matchs", "Avant de saisir", "Après le match", "Chaque semaine", "Ce que je rends"]
CHAQUE_JOUR = ("le Marché (toutes les pages)", "l'historique global des transferts", "la page Équipe")


def config() -> dict:
    import yaml
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


def _dt(x):
    if x in (None, ""):
        return None
    return x if isinstance(x, dt.datetime) else dt.datetime.fromisoformat(str(x)[:19])


def _d(x):
    return x if isinstance(x, dt.date) and not isinstance(x, dt.datetime) else dt.date.fromisoformat(str(x)[:10])


def _quand(texte: str):
    """« jeudi 09:00 » → (jour de semaine 0-6, heure)."""
    j, h = str(texte).split()
    return JOURS.index(j), dt.time.fromisoformat(h)


def _dernier(maintenant: dt.datetime, jour_semaine: int, heure: dt.time) -> dt.datetime:
    q = dt.datetime.combine(maintenant.date() - dt.timedelta(days=(maintenant.weekday() - jour_semaine) % 7), heure)
    return q if q <= maintenant else q - dt.timedelta(days=7)


def periodiques(releves: dict, maintenant: dt.datetime, fin: dt.date, cfg: dict) -> list:
    """[{nom, releve, dates (dans la fenêtre), prochaine, regle, analyse}] : une entrée par export périodique des règles, hors exports de
    chaque jour et classement (lié aux matchs)."""
    T, out = maintenant.date(), []

    def ajoute(nom, releve, premiere, pas, regle, analyse=None):
        dates, d = [], premiere
        while d <= fin:
            dates.append(d)
            d += dt.timedelta(days=pas)
        out.append({"nom": nom, "releve": releve, "dates": dates, "prochaine": premiere, "regle": regle, "analyse": analyse})

    E = cfg["etat_jour"]
    for p in E["exports_periodiques"]:
        if p["periode"] != "hebdomadaire":
            continue
        vu = _dt(releves.get(p["ecran"] if p["source"] == "exports_state" else p.get("page_type")))
        premiere = T if vu is None else max(T, (vu + dt.timedelta(hours=p["perime_h"])).date())
        ajoute(p["libelle"], vu, premiere, 7, f"tous les {p['perime_h'] // 24} jours")
    traitement = cfg["fraicheur"]["traitement"]
    jt, ht = JOURS.index(traitement["jour"]), dt.time.fromisoformat(str(traitement["heure"]))
    ja, ha = _quand(E["evenements"]["academie"]["quand"])
    for nom, cle, js, heure, analyse in (("la page Entraînement", "Entraînement", jt, ht, "rapport d'entraînement"),
                                         ("la page Finances", "Finances", jt, ht, "finances"),
                                         ("la page Académie", "Académie", ja, ha, "académie")):
        vu, du = _dt(releves.get(cle)), _dernier(maintenant, js, heure)
        suivant = du.date() + dt.timedelta(days=7)
        premiere = T if vu is None or vu < du else suivant
        ajoute(nom, vu, premiere, 7, f"{JOURS[js]} après {heure:%H:%M}", analyse)
        if premiere == T and suivant <= fin and suivant != T:  # en retard aujourd'hui, puis le rythme normal
            out[-1]["dates"] = [T] + [suivant + dt.timedelta(days=7 * i) for i in range(2) if suivant + dt.timedelta(days=7 * i) <= fin]
    v = E["calendrier"]["veille"]
    jv = JOURS.index(v["jour"])
    premiere = T + dt.timedelta(days=(jv - T.weekday()) % 7)
    for nom in v["exports"]:
        vu = _dt(releves.get(nom))
        ajoute(nom, vu, premiere, 7, f"veille du {v['jour']}", "veille")
    return out


def construire(releves: dict, matchs: list, maintenant: dt.datetime, cfg: dict) -> str:
    """Le calendrier en clair : une ligne par jour, puis une ligne par export périodique avec sa prochaine échéance."""
    E = cfg["etat_jour"]
    T = maintenant.date()
    jours = [T + dt.timedelta(days=i) for i in range(int(E["calendrier"]["jours"]))]
    per = periodiques(releves, maintenant, jours[-1], cfg)
    ligue = next((p["ecran"] for p in E["exports_periodiques"] if p["source"] == "classement"), None)
    du = {}
    for m in matchs:
        du.setdefault(_d(m["jour"]), []).append(m)
    anticipation = int(E["matchs_adversaire"]["jours_avant"])
    L = [f"# BasketVibe — calendrier du {jours[0]:%d/%m} au {jours[-1]:%d/%m} (généré le {maintenant:%d/%m %H:%M}, heure de Paris)", "",
         f"Chaque jour, sans exception : {', '.join(CHAQUE_JOUR)}.", "",
         "| " + " | ".join(COLONNES) + " |", "|" + "---|" * len(COLONNES)]
    for d in jours:
        du_jour = sorted(du.get(d, []), key=lambda m: m.get("heure") or "99:99")
        demain = sorted(du.get(d + dt.timedelta(days=1), []), key=lambda m: m.get("heure") or "99:99")
        avant, apres, rends = [], [], []
        for m in demain:
            if m["kind"] != "amical":  # 30/12 : rien à exporter avant un amical
                avant.append(f"preset de l'adversaire puis aperçu et effectif de {m['adv']}")
            rends.append(f"fiche {m['adv']}")
        # 01/01 (« on a même pas joué Itatttt ») : jamais avant que le match officiel précédent soit passé
        officiels = sorted(x for x, ms in du.items() if any(m["kind"] != "amical" for m in ms))
        for prec, jm in zip([dt.date.min, *officiels], officiels):
            if d == max(jm - dt.timedelta(days=anticipation), prec + dt.timedelta(days=bool(prec != dt.date.min))):
                avant += [f"derniers matchs de {m['adv']} (liens donnés par le plan)" for m in du[jm] if m["kind"] != "amical"]
        for m in du_jour:
            apres.append(f"page du match {m['adv']}")
            if m["kind"] == "ligue" and ligue:
                apres.append("classement de ma ligue")
            rends.append(f"analyse {m['adv']}")
        semaine = [p["nom"] for p in per if d in p["dates"]]
        rends += list(dict.fromkeys(p["analyse"] for p in per if d in p["dates"] and p["analyse"]))
        textes = [f"{m['kind']} {m.get('heure') or ''} {m['adv']}".replace("  ", " ") for m in du_jour] or ["aucun en base"]
        L.append("| " + " | ".join([f"{JOURS[d.weekday()][:3]} {d:%d/%m}", *(" ; ".join(x) or "—" for x in (textes, avant, apres, semaine, rends))]) + " |")
    L += ["", "| Export | Dernier relevé | Prochaine échéance | Règle |", "|---|---|---|---|"]
    for p in per:
        vu = f"{p['releve']:%d/%m %H:%M}" if p["releve"] else "jamais lu en base"
        L.append(f"| {p['nom']} | {vu} | {p['prochaine']:%d/%m} | {p['regle']} |")
    return "\n".join(L) + "\n"


def lire(executer, cfg: dict) -> tuple:
    """(relevés {écran ou page_type: datetime}, matchs [{jour, heure, kind, adv}]) lus en base."""
    def lignes(sql):
        cols, rows = executer(sql)
        return [dict(zip(cols, r)) for r in rows]

    releves = {r["ecran"]: r["dernier_paris"] for r in lignes("select ecran, dernier_paris from gold.bv_exports_state")}
    E = cfg["etat_jour"]
    types = [p["page_type"] for p in E["exports_periodiques"] if p["source"] == "page_type"]
    liste = ", ".join(f"'{t}'" for t in types)
    releves.update({r["page_type"]: r["vu"] for r in lignes(
        "select page_type, max(captured_at at time zone 'Europe/Paris') as vu from bronze.raw_pages where game = 'basketvibe' "
        f"and page_type in ({liste}) group by 1")})
    releves.update({"Discord": r["vu"] for r in lignes(
        "select max(posted_at at time zone 'Europe/Paris') as vu from bronze.discord_messages where game = 'basketvibe'")})
    matchs = {}
    for r in lignes("select match_day, case when home_team_id = m.team_id then away_team else home_team end as adv "
                    "from silver.bv_fixtures f cross join silver.bv_my_team m where (home_team_id = m.team_id or away_team_id = m.team_id) "
                    "and match_day between (now() at time zone 'Europe/Paris')::date and (now() at time zone 'Europe/Paris')::date + 14"):
        matchs[(str(r["match_day"])[:10], r["adv"])] = {"jour": str(r["match_day"])[:10], "heure": "20:00", "kind": "ligue", "adv": r["adv"]}
    for r in lignes("select day, coup_envoi_paris, competition_kind, opponent from gold.bv_etat_match "
                    "where day between (now() at time zone 'Europe/Paris')::date and (now() at time zone 'Europe/Paris')::date + 14"):
        ce = _dt(r["coup_envoi_paris"])
        matchs[(str(r["day"])[:10], r["opponent"])] = {"jour": str(r["day"])[:10], "heure": f"{ce:%H:%M}" if ce else None,
                                                       "kind": r["competition_kind"], "adv": r["opponent"]}
    return releves, list(matchs.values())


def ecrire(executer, maintenant: dt.datetime, sortie: Path = SORTIE) -> str:
    cfg = config()
    releves, matchs = lire(executer, cfg)
    texte = construire(releves, matchs, maintenant, cfg)
    sortie.write_text(texte, encoding="utf-8")
    return texte


if __name__ == "__main__":
    import heure_paris
    import sql
    sys.stdout.reconfigure(encoding="utf-8")
    print(ecrire(sql.executer, heure_paris.paris().replace(tzinfo=None)), end="")

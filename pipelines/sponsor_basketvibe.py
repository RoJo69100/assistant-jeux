"""Choix du sponsor de saison BasketVibe (22/12/2026, demande de l'utilisateur : « il faut gérer les finances avec le sponsor »).

  python -I pipelines/sponsor_basketvibe.py        état du choix et contrat conseillé (lecture seule)
Six contrats, un choix pour toute la saison, avant 15 min de la 1re journée ; sans choix : Stability [M§10.1.2, skill basketvibe-economie 02].
Valeur attendue = garanti + primes : par victoire (Balance, Win bonus : (maximum − garanti) / 22), ou prime de fin × chance d'atteindre la place
(Top half, Podium, Championship). Chances : saison simulée à partir de la force des 12 clubs (page Classement). Réglages : yaml `sponsor`
(pente et écarts : docs/etudes/2026-12-22-sponsor.md). Le jeu dit s'il reste un choix à faire (`sponsor/nav`, choice_pending).
"""
import datetime as dt
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

NOMS = {"stability": "Stability", "balance": "Balance", "win_bonus": "Win bonus", "top_half": "Top half", "podium": "Podium",
        "championship": "Championship"}
MOI = "(select team_id::text from silver.bv_my_team limit 1)"
REQUETES = {
    "sponsor_nav": f"select a.body ->> 'choice_pending' as attente, a.captured_at at time zone 'Europe/Paris' as releve from silver.bv_api a "
                   f"where a.endpoint = '/teams/' || {MOI} || '/sponsor/nav' order by a.captured_at desc limit 1",
    "sponsor_page": f"select (a.body -> 'offers')::text as offres, (a.body ->> 'choice_deadline_at')::timestamptz at time zone 'Europe/Paris' as limite, a.captured_at at time zone "
                    f"'Europe/Paris' as releve from silver.bv_api a where a.endpoint = '/teams/' || {MOI} || '/sponsor' order by a.captured_at desc limit 1",
    "sponsor_forces": "select x ->> 'team_id' as club, (x ->> 'club_strength')::numeric as valeur, (x ->> 'team_id') = " + MOI + " as nous "
                      "from (select a.body as b from silver.bv_api a where a.endpoint ~ '/standings$' and a.body::text like '%' || " + MOI + " || '%' "
                      "order by a.captured_at desc limit 1) z, jsonb_array_elements(z.b -> 'standings') x",
    "sponsor_debut": "select min(coalesce(scheduled_at at time zone 'Europe/Paris', day + time '20:00')) as debut from core.fixture where game = 'basketvibe' "
                     "and competition_kind = 'ligue' and round_no = 1 and not played and day >= (now() at time zone 'Europe/Paris')::date - 1",
}


def config() -> dict:
    import yaml
    f = Path(__file__).resolve().parent.parent / "docs" / "attentes" / "jeux" / "basketvibe.yaml"
    return yaml.safe_load(f.read_text(encoding="utf-8"))["sponsor"]


def simuler(forces: list, moi: int, C: dict) -> tuple:
    """(victoires moyennes, {place k: chance d'être dans les k premiers}) ; aller-retour, graine fixe."""
    g, n = random.Random(20261116), len(forces)
    vict, rangs = 0, []
    for _ in range(C["tirages"]):
        e = [C["pente"] * f + g.gauss(0, C["ecart_equipe"]) for f in forces]
        w = [0] * n
        for i in range(n):
            for j in range(n):
                if i != j:
                    w[i if e[i] - e[j] + C["domicile"] + g.gauss(0, C["ecart_match"]) > 0 else j] += 1
        vict += w[moi]
        rangs.append(1 + sum(w[k] > w[moi] or (w[k] == w[moi] and g.random() < 0.5) for k in range(n) if k != moi))
    return vict / len(rangs), {k: sum(r <= k for r in rangs) / len(rangs) for k in range(1, n + 1)}


def valeurs(offres: list, victoires: float, chances: dict, C: dict) -> list:
    """[(valeur attendue, garanti, maximum, contrat)] du meilleur au moins bon."""
    res = []
    for o in offres:
        g, m, v = float(o["guaranteed_full_season"]), float(o["max_full_season"]), o["variant"]
        prime = (m - g) / C["journees"] * victoires if v in ("balance", "win_bonus") else (m - g) * chances.get(C["places"].get(v, 0), 0)
        res.append((g + prime, g, m, v))
    return sorted(res, reverse=True)


def etat(donnees: dict, maintenant, C=None) -> dict:
    """{"attente": bool ou None, "debut", "offres" fraîches ?, "choix": valeurs(), "victoires", "chances"} depuis les requêtes du plan."""
    import etat_jour as ej
    C = C or config()
    nav = next(iter(ej._rows(donnees, "sponsor_nav")), None)
    if nav is None:
        return {"attente": None}
    res = {"attente": str(nav.get("attente")).lower() == "true"}
    debut = next(iter(ej._rows(donnees, "sponsor_debut")), {}).get("debut")
    res["debut"] = ej._dt(debut)
    page = next(iter(ej._rows(donnees, "sponsor_page")), None) or {}
    offres = page.get("offres")
    offres = json.loads(offres) if isinstance(offres, str) else offres or []
    # 22/12 : la limite écrite dans la page du jeu l emporte (27/12 00:00 en saison 3) ; sans offres lues, 15 min avant la 1re journée [M§10.1.2]
    res["limite"] = ej._dt(page.get("limite")) if offres and page.get("limite") else res["debut"] and res["debut"] - dt.timedelta(minutes=15)
    if not res["attente"] or (res["limite"] and maintenant >= res["limite"]):
        return dict(res, attente=False)
    forces = ej._rows(donnees, "sponsor_forces")
    if offres and any(str(f["nous"]).lower() == "true" for f in forces):
        moi = next(i for i, f in enumerate(forces) if str(f["nous"]).lower() == "true")
        w, p = simuler([float(f["valeur"]) for f in forces], moi, C)
        res.update(victoires=w, chances=p, choix=valeurs(offres, w, p, C))
    res["offres"] = bool(offres)
    return res


def _f(x) -> str:
    return f"{x:,.0f}".replace(",", " ")


def texte(e: dict) -> str:
    """Ligne du plan ; vide si aucun choix n'est à faire."""
    if not e.get("attente"):
        return ""
    limite = f" avant le {e['limite']:%d/%m %H:%M}" if e.get("limite") else ""
    if not e.get("offres"):
        return f"Sponsor : 🟥 choix de la saison à faire{limite} — exporte la page Finances, onglet Sponsor (les six offres), je te dis lequel signer"
    if not e.get("choix"):
        return f"Sponsor : 🟥 choix de la saison à faire{limite} — force des clubs non lue : exporte le Classement de ma ligue"
    (a, g, m, v), (b, *_, v2) = e["choix"][:2]
    return (f"Sponsor : 🟥 signe {NOMS.get(v, v)}{limite} — {_f(a)} attendus sur la saison (garanti {_f(g)}, maximum {_f(m)}), devant "
            f"{NOMS.get(v2, v2)} ({_f(b)}) ; {e['victoires']:.0f} victoires attendues, top 6 à {100 * e['chances'][6]:.0f} %, podium à "
            f"{100 * e['chances'][3]:.0f} % ; choix définitif pour la saison")


def main() -> int:
    import sql as sqlmod
    from heure_paris import paris
    e = etat({k: sqlmod.executer(q) for k, q in REQUETES.items()}, paris().replace(tzinfo=None))
    print(texte(e) or "Sponsor : aucun choix à faire")
    for a, g, m, v in e.get("choix", []):
        print(f"  {NOMS.get(v, v)} : {_f(a)} attendus ({_f(g)} à {_f(m)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

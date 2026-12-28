"""28/12 (utilisateur : « as tu fait une analyse, pourquoi tu me le dis pas ? … tu dois le coder, c'est la première chose à faire ») :
chaque match officiel joué depuis 24 h porte son analyse dans la tête du plan court (lue dans le rapport du code), ou dit ce qui manque.

  python -I pipelines/test_analyse_match.py   (données figées, sans base)
"""
import datetime as dt
import json
import sys
import tempfile
import types
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import passage_quotidien as pq  # noqa: E402
import plan_court as pc  # noqa: E402
import rapport_match_basketvibe as rm  # noqa: E402

JOUR, MAINTENANT = dt.date(2026, 12, 28), dt.datetime(2026, 12, 28, 21, 30)
RAPPORT = """## 2. Facteurs du résultat
| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des victoires |
|---|---|---|---|---|---|---|
| eFG % | 59,2 | 46,5 | +12,7 | 54,8 / 47,1 | 44,0 / 53,8 | +5,0 |
| OREB % | 21,6 | 22,4 | −0,8 | 30,5 / 24,2 | 20,3 / 27,1 | −7,1 |
| FT rate | 40,8 | 14,1 | +26,7 | 32,1 / 23,0 | 30,9 / 27,5 | +17,6 |
Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **FT rate** (+17,6 pts).
- Q1 +10 · Q2 0 · Q3 +12 · Q4 +4 ; quart décisif (plus grande marge dans le sens du résultat) : **Q3 +12**.
- Meilleurs : Lefebvre 32 pts, éval 41 en 36 min (1,14/min, +22) ; Fournier 6 pts, éval 19 en 24 min (0,79/min, +22).
- Plus faible : Legrand 11 pts, éval 6 en 24 min (0,25/min, +4).
- **C-233** : **conforme** — Intense sur Holub
- **C-234** : **non conforme** — Prévision
"""
ATTENDU = ("analyse : clé FT rate +17,6, quart Q3 +12 ; point faible OREB % −7,1 sous nos victoires ; meilleur Lefebvre, "
           "plus faible Legrand ; conseils 1 conforme sur 2")


def donnees(page, genre="ligue"):
    m = {"fixture_id": "x", "competition_kind": genre, "day": "2026-12-28", "opponent": "Sierra Nevada",
         "played": True, "my_result": "W", "coup_envoi_paris": "2026-12-28T20:00:00", "page_paris": page}
    return {"etat_match": (list(m), [list(m.values())])}


def cas():
    yield "résumé du rapport", pc.analyse_courte(RAPPORT) == ATTENDU
    t = "\n".join(pc.bloc_matchs(donnees("2026-12-28T21:09:00"), JOUR, MAINTENANT, rapport_de=lambda *a: RAPPORT))
    yield "match de ligue joué : analyse en tête", ATTENDU in t
    t = "\n".join(pc.bloc_matchs(donnees(None), JOUR, MAINTENANT, rapport_de=lambda *a: None))
    yield "page non exportée : le dit", "analyse : impossible, exporte la page du match" in t
    t = "\n".join(pc.bloc_matchs(donnees("2026-12-28T21:09:00"), JOUR, MAINTENANT, rapport_de=lambda *a: None))
    yield "page exportée sans rapport : le dit", "analyse : 🟥 rapport non généré" in t


def cas_amical():
    """28/12 (utilisateur : « Coder analyse amicaux ») : un amical a le même rapport et la même ligne qu'un match officiel."""
    d = json.loads((ICI / "jeu_essai" / "rapport_match" / "povoa-riptide-02-12.json").read_text(encoding="utf-8"))
    cfg = rm.charger_config()
    d["match"].update(competition="friendly", my_result="L")
    d["joueurs"][0]["min"] = 48.0
    code, texte = rm.generer(d, cfg)
    yield "amical : rapport généré", code == 0 and texte.startswith("# Rapport de match BasketVibe — Amical ")
    yield "amical : comparé aux amicaux", "`gold.bv_match_factors_by_result`, amical :" in texte
    yield "amical perdu : jamais d'analyste (arbitrage 15)", "`analyste`" not in texte
    yield "amical : 48 min permises, aucune piste des 36 min", all("plafond 36" not in p[0] for p in rm.pistes(d, cfg))
    t = "\n".join(pc.bloc_matchs(donnees("2026-12-28T21:09:00", "amical"), JOUR, MAINTENANT, rapport_de=lambda *a: RAPPORT))
    yield "amical joué : analyse en tête", ATTENDU in t
    appels = []

    def ex(cmd, **kw):
        appels.append(cmd)
        return types.SimpleNamespace(returncode=0, stdout="", stderr="")
    with tempfile.TemporaryDirectory() as tmp:
        pq.rapports_match(donnees("2026-12-28T21:09:00", "amical"), JOUR, executer=ex, base=Path(tmp))
    yield "amical joué et exporté : rapport lancé", [c[-2:] for c in appels] == [["2026-12-28", "sierra-nevada-28-12"]]
    sous = RAPPORT.replace("**FT rate** (+17,6 pts)", "**3 pts %** (−0,2 pts)")
    yield "victoire sous la moyenne partout : pas de fausse clé", pc.analyse_courte(sous).startswith(
        "analyse : aucun facteur au-dessus de nos victoires, quart Q3 +12")


def main() -> int:
    res = list(cas()) + list(cas_amical())
    for nom, ok in res:
        print(("OK  " if ok else "KO  ") + nom)
    ko = sum(not ok for _, ok in res)
    print(f"{len(res) - ko}/{len(res)}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.exit(main())

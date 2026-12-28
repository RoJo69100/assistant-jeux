"""28/12 (utilisateur : « as tu fait une analyse, pourquoi tu me le dis pas ? … tu dois le coder, c'est la première chose à faire ») :
chaque match officiel joué depuis 24 h porte son analyse dans la tête du plan court (lue dans le rapport du code), ou dit ce qui manque.

  python -I pipelines/test_analyse_match.py   (données figées, sans base)
"""
import datetime as dt
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import plan_court as pc  # noqa: E402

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


def donnees(page):
    m = {"fixture_id": "x", "competition_kind": "ligue", "day": "2026-12-28", "opponent": "Sierra Nevada",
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


def main() -> int:
    res = list(cas())
    for nom, ok in res:
        print(("OK  " if ok else "KO  ") + nom)
    ko = sum(not ok for _, ok in res)
    print(f"{len(res) - ko}/{len(res)}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.exit(main())

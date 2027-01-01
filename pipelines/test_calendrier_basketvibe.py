"""29/12 (utilisateur : « tu as défini un calendrier mais tu n'as pas fait ce qu'il y avait dedans, comment c'est possible, tu n'as pas fait
de tests ?? ») : le calendrier est produit par le code et chaque règle d'export du yaml doit y figurer.

  python -I pipelines/test_calendrier_basketvibe.py   (données figées, sans base)
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calendrier_basketvibe as cal  # noqa: E402

CFG = cal.config()
M = dt.datetime(2026, 12, 29, 12, 30)  # mardi
RELEVES = {"Personnel": "2026-12-29T12:00:00", "Entraînement": "2026-12-27T09:28:00", "Finances": "2026-12-27T21:38:00",
           "Académie": "2026-12-26T15:17:00", "News (devlog)": "2026-12-29T10:23:00", "standings_teams": "2026-12-27T11:29:00",
           "standings_players": "2026-12-27T11:29:00", "standings_injuries": "2026-12-27T11:29:00"}
MATCHS = [{"jour": "2026-12-30", "heure": "08:00", "kind": "amical", "adv": "Bologna"},
          {"jour": "2026-12-30", "heure": "20:00", "kind": "ligue", "adv": "Wrzos"},
          {"jour": "2027-01-02", "heure": "20:00", "kind": "ligue", "adv": "Itatttt"}]


def ligne(texte: str, jour: str) -> list:
    return next(l for l in texte.splitlines() if l.startswith("| ") and jour in l.split("|")[1]).split("|")[1:-1]


def cas():
    t = cal.construire(RELEVES, MATCHS, M, CFG)
    for p in CFG["etat_jour"]["exports_periodiques"]:
        if p["periode"] == "hebdomadaire":
            yield f"règle du yaml dans le calendrier : {p['libelle']}", p["libelle"] in t
    for nom in ("la page Entraînement", "la page Finances", "la page Académie", "Discord", "News (devlog)", "le Marché (toutes les pages)",
                "l'historique global des transferts", "la page Équipe", "classement de ma ligue"):
        yield f"famille présente : {nom}", nom in t
    yield "Personnel relevé le 29/12 : redemandé 7 jours après, le 05/01", "la page Personnel" in ligne(t, "05/01")[4]
    yield "Personnel en retard : demandé aujourd'hui", "la page Personnel" in ligne(
        cal.construire(dict(RELEVES, Personnel="2026-12-20T10:00:00"), MATCHS, M, CFG), "29/12")[4]
    j29, j30 = ligne(t, "29/12"), ligne(t, "30/12")
    yield "jamais un export avant un amical (30/12)", not any("Bologna" in ligne(t, j)[2] for j in ("29/12", "30/12")) and "onglet tactique" not in t
    yield "l'aperçu de la ligue de demain est demandé la veille", "aperçu et effectif de Wrzos" in j29[2]
    yield "les fiches de demain sont annoncées", "fiche Bologna" in j29[5] and "fiche Wrzos" in j29[5]
    yield "après chaque match : sa page et son analyse", "page du match Bologna" in j30[3] and "page du match Wrzos" in j30[3] \
        and "analyse Bologna" in j30[5]
    yield "académie le jeudi", "la page Académie" in ligne(t, "31/12")[4]
    yield "entraînement et finances le dimanche", all(x in ligne(t, "03/01")[4] for x in ("la page Entraînement", "la page Finances"))
    yield "veille le lundi", "Discord" in ligne(t, "04/01")[4]
    yield "derniers matchs de l'adversaire demandés 3 jours avant", "derniers matchs de Itatttt" in ligne(t, "31/12")[2] and "derniers matchs de Itatttt" not in ligne(t, "30/12")[2]  # 01/01 : pas avant que le match précédent soit passé
    yield "chaque échéance est datée dans le second tableau", "| la page Personnel | 29/12 12:00 | 05/01 | tous les 7 jours |" in t


def main() -> int:
    res = list(cas())
    for nom, ok in res:
        print(("OK  " if ok else "KO  ") + nom)
    ko = sum(not ok for _, ok in res)
    print(f"{len(res) - ko}/{len(res)}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())

"""Page d'équipe Derby Manager d'essai, à la forme exportée le 31/12/2026 (joueurs inventés).

Pour test_derbymanager_sql.py : la clé de tri est collée devant le poste et l'emplacement (« 14.03 DL », « 99DL-FB »), le calendrier n'a plus
de clé devant la date (« Jan 1 », « 12:00 ») et sa première ligne tient lieu d'en-tête.
"""

# (emplacement, « maillot. nom », poste, âge)
JOUEURS = [("100GK-GK", "1. A. Gardien", "GK", 21), ("05S1", "12. B. Doublure", "GK", 26), ("99DL-FB", "24. C. Gauche", "14.03 DL", 25),
           ("91DMRC-DLP", "20. D. Milieu", "19.13 DMC", 26), ("82FC-CF", "18. E. Avant", "27.27 FC", 21), ("", "5. F. Libre", "15.06 DC", 22)]


def ligne_effectif(slot, nom, poste, age) -> list:
    r = [""] * 64
    r[0], r[1], r[2], r[3], r[4] = slot, f"{nom.split('.')[0]} {nom}", poste, str(age), "MED"
    r[5], r[7], r[8] = "1/4", "90%", "50"
    r[61], r[62], r[63] = "30", "30000", "3000000"
    return r


def calendrier() -> list:
    """[date, heure, compétition : tour, affluence, H/A, adversaire (rang), score, résultat] ; mon score est écrit en premier."""
    return [["Dec 7", "12:00", "Friendlies: Round 1", "100", "H", "Alpha (7th, BE1)", "0 : 2", "L"],
            ["Dec 30", "12:00", "Scotland - Premier Division: Round 21", "100", "A", "Celtic (1st)", "2 : 1", "W"],
            ["", "", "Scotland - National Cup: Quarterfinals", "100", "A", "Partick (5th)", "0 : 1", "L"],
            ["Dec 31", "13:00", "Scotland - Premier Division: Round 22", "100", "A", "East Fife (7th)", "0 : 0", "D"],
            ["Jan 1", "12:00", "Scotland - Premier Division: Round 23", "", "H", "Aberdeen (6th)", "", ""]]


def page(joueurs=JOUEURS) -> dict:
    """payload d'une page /teams/547."""
    matchs = calendrier()
    entrainement = [["Defenders TEC 5 DEC 3 MOV 4 Aerial training"],
                    ["C. Gauche 1000::1000", "LOW", "", "1", "1 / 3", "", "14.03-DL (FB)", "25", *["10"] * 16, "+1 / -1", "0"]]
    return {"tables": [{"headers": matchs[0], "rows": matchs[1:]},
                       {"headers": ["SEL", "NAME", *[""] * 62], "rows": [ligne_effectif(*j) for j in joueurs]},
                       {"headers": ["Goalkeepers TEC 5 DEC 3 MOV 4 Reaction training", *[""] * 25], "rows": entrainement}],
            "fields": [{"name": "defensive_line", "value": "0"}, {"name": "pass_type", "value": "2"}, {"name": "counters", "value": "on"}],
            "text": "SPIRIT: 50%"}

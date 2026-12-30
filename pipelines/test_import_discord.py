"""import_discord.py (11/12) : un import ne ressuscite jamais des messages purgés.
Lancer : python -I pipelines/test_import_discord.py   (code 1 si un cas se trompe ; aucune base requise)
Cas : discord_garder_jours lu dans docs/attentes/jeux/<jeu>.yaml (35 pour hockeynation, absent ailleurs = tout garder) ;
un export qui contient des messages anciens n'envoie que les récents ; --depuis AAAA-MM-JJ prime sur le yaml.
30/12 : le jeu part en minuscules quelle que soit la casse demandée (4 025 doublons DerbyManager/derbymanager, etc.)."""
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import import_discord as imp  # noqa: E402

TZ = ZoneInfo("Europe/Paris")
MAINTENANT = datetime(2027, 3, 1, 15, 0, tzinfo=TZ)


def export(dossier: Path) -> Path:
    f = dossier / "hn-trade.txt"
    lignes = ["=== CANAL : #trade ==="]
    for jours, texte in ((400, "très ancien"), (36, "juste avant la limite"), (34, "juste après la limite"), (1, "hier")):
        d = MAINTENANT - timedelta(days=jours)
        lignes.append(f"[{d:%Y-%m-%d %H:%M}] auteur{jours} : {texte}")
    f.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return f


def cas():
    yield "yaml : hockeynation garde 35 jours", imp.garder_jours("hockeynation") == 35
    yield "yaml : basketvibe sans clé = tout garder", imp.garder_jours("basketvibe") is None
    yield "30/12 : un jeu purgé ne renvoie rien d'avant la purge, sauf --depuis", \
        imp.date_limite("basketvibe", None, MAINTENANT) == imp.PURGE_30_12 and imp.date_limite("basketvibe", "2026-01-01", MAINTENANT, TZ).year == 2026 \
        and imp.date_limite("basketvibe", "2026-01-01", MAINTENANT, TZ).month == 1
    yield "30/12 : la date de purge prime sur une fenêtre glissante plus ancienne", \
        imp.date_limite("hockeynation", None, datetime(2026, 12, 11, tzinfo=TZ)) == imp.PURGE_30_12
    yield "limite : maintenant − 35 jours pour hockeynation", imp.date_limite("hockeynation", None, MAINTENANT) == MAINTENANT - timedelta(days=35)
    yield "limite : aucune pour un jeu non purgé", imp.date_limite("teamsoccer", None, MAINTENANT) is None
    yield "limite : --depuis prime (00:00 du jour, fuseau de l'export)", \
        imp.date_limite("hockeynation", "2026-12-01", MAINTENANT, TZ) == datetime(2026, 12, 1, tzinfo=TZ)
    with tempfile.TemporaryDirectory() as t:
        f = export(Path(t))
        envoyes = []
        imp.importer("hockeynation", [f], TZ, imp.date_limite("hockeynation", None, MAINTENANT), False, envoyes.extend)
        textes = sorted(i["payload"]["content"] for i in envoyes)
        yield "export avec messages anciens : seuls les récents partent", textes == ["hier", "juste après la limite"]
        tout = []
        imp.importer("teamsoccer", [f], TZ, imp.date_limite("teamsoccer", None, MAINTENANT), False, tout.extend)
        yield "jeu sans clé : tout part", len(tout) == 4
        rien = []
        imp.importer("hockeynation", [f], TZ, imp.date_limite("hockeynation", None, MAINTENANT), True, rien.extend)
        yield "--dry-run : rien n'est envoyé", rien == []
        casse = []
        imp.importer("HockeyNation", [f], TZ, None, False, casse.extend)
        yield "jeu demandé avec majuscules : envoyé en minuscules", {i["game"] for i in casse} == {"hockeynation"}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    echecs = 0
    resultats = list(cas())
    for nom, ok in resultats:
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(resultats) - echecs}/{len(resultats)}")
    sys.exit(1 if echecs else 0)

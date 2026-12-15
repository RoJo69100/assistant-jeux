"""Règle d'horizon de la saisie, copie unique (règle N51) : la fiche dit « à saisir aujourd'hui » si et seulement si le que-faire la
met sous « À saisir aujourd'hui » (15/12/2026, que-faire du 15/12 : la fiche de ligue contre Águias do Guadiana, verrou 16/12 19:45,
disait « à saisir aujourd'hui 15/12 » et le plan ne la listait pas — horizon de 24 h du plan contre mention sans condition des fiches).
Lancer : python -I pipelines/test_horizon_saisie.py   (code 1 si un cas se trompe)
"""
import datetime as dt
import re
import sys
import tempfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import horizon_saisie as hs  # noqa: E402
import passage_quotidien as pq  # noqa: E402

MAINT = dt.datetime(2026, 12, 15, 15, 42)
NYN, AGU, BEN = dt.datetime(2026, 12, 16, 7, 45), dt.datetime(2026, 12, 16, 19, 45), dt.datetime(2026, 12, 17, 7, 45)


def fiche(chemin: Path, titre: str, verrou: dt.datetime, genere="2026-12-15 13:52"):
    chemin.write_text(f"{titre}\nVerrou : {verrou:%d/%m %H:%M} — saisie et sauvegarde du match ; {hs.mention(verrou, MAINT)}\n"
                      f"<!-- généré le {genere} Paris ; effectif capturé 15/12 13:39 ; aperçu adverse 15/12 13:39 -->\n\n"
                      "### Écran 1 — Composition\n| | PG |\n|---|---|\n| Q1 | Baron |\n", encoding="utf-8")


def cas():
    yield "amical du 16/12 07:45 : à saisir aujourd'hui", hs.a_saisir_aujourdhui(NYN, MAINT)
    yield "ligue du 16/12 19:45 (28 h) : à saisir aujourd'hui (un match de demain se prépare aujourd'hui, règle 3)", \
        hs.a_saisir_aujourdhui(AGU, MAINT)
    yield "amical du 17/12 07:45 : pas aujourd'hui", not hs.a_saisir_aujourdhui(BEN, MAINT)
    yield "verrou passé : pas à saisir", not hs.a_saisir_aujourdhui(dt.datetime(2026, 12, 15, 7, 45), MAINT)
    yield "échéance inconnue : pas à saisir", not hs.a_saisir_aujourdhui(None, MAINT)
    yield "mention du jour : « à saisir aujourd'hui 15/12 »", hs.mention(AGU, MAINT) == "à saisir aujourd'hui 15/12"
    yield "mention d'un autre jour : aucune action reportée, le verrou est donné", \
        "aujourd'hui" not in hs.mention(BEN, MAINT) and "17/12 07:45" in hs.mention(BEN, MAINT)
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        (base / "briefs").mkdir()
        etats = []
        for nom, genre, verrou in (("nyn", "amical", NYN), ("agu", "ligue", AGU), ("ben", "amical", BEN)):
            fiche(base / "briefs" / f"{nom}.md", f"{genre} {nom}", verrou)
            etats.append({"type": "match", "genre": genre, "fiche": f"briefs/{nom}.md", "echeance": verrou,
                          "evenement": f"{genre} contre {nom.upper()}, {verrou:%d/%m}"})
        bloc = pq.a_saisir(etats, MAINT, base=base)
        for e in etats:
            dit = "à saisir aujourd'hui" in (base / e["fiche"]).read_text(encoding="utf-8")
            yield f"cohérence {e['evenement']} : fiche « à saisir aujourd'hui » ({dit}) = section À saisir ({e['evenement'] in bloc})", \
                dit == (e["evenement"] in bloc)
        yield "la ligue du 16/12 est sous « À saisir aujourd'hui »", "ligue contre AGU, 16/12" in bloc
        lig = next((l for l in bloc.splitlines() if "ligue contre AGU" in l), "")
        yield "la ligue dit que sa fiche est faite après les exports et demande l'export de la page sauvegardée", \
            "après tes exports" in lig and "13:39" in lig and "exporte la page du match sauvegardé avant 19:45" in lig
        yield "ordre de l'échéance : amical de 07:45 avant la ligue de 19:45", bloc.index("NYN") < bloc.index("AGU")
    # copie unique : la règle n'est écrite que dans horizon_saisie.py
    for f in ("passage_quotidien.py", "fiche_ligue_basketvibe.py", "fiche_amical_basketvibe.py"):
        t = (ICI / f).read_text(encoding="utf-8")
        yield f"copie unique : {f} lit horizon_saisie et n'écrit plus « à saisir aujourd'hui {{jour »", \
            "horizon_saisie" in t and not re.search(r"à saisir aujourd'hui \{jour", t)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        jeux = list(cas())
    except Exception as x:  # noqa: BLE001 — un module absent est un échec, pas une trace
        print("ECHEC", type(x).__name__, x)
        sys.exit(1)
    echecs = 0
    for nom, ok in jeux:
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)

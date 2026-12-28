"""Test de groupe() (pipelines/etude_evenements_basketvibe.py) sur docs/attentes/moteur-versions.yaml (15/12/2026).

Une date de chaque côté de chaque frontière de version, par type ; puis un YAML temporaire pour prouver que groupe() lit le fichier
(aucune date écrite dans le code). Sans base. Lancer : python -I pipelines/test_moteur_versions.py   (code 1 si un cas se trompe)
"""
import datetime as dt
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etude_evenements_basketvibe as e  # noqa: E402

SILVER = {"ligue": "league", "coupe": "cup", "amical": "friendly"}


def veille(j):
    return (dt.date.fromisoformat(j) - dt.timedelta(days=1)).isoformat()


def cas():
    v = e.versions()
    # chaque frontière du fichier, des deux côtés, avec les deux vocabulaires (silver et core)
    for t, lignes in v.items():
        for i, (deb, ver, _) in enumerate(lignes):
            avant = f"{lignes[i - 1][1]} {t}" if i else None
            yield f"{t} {veille(deb)} (veille du {ver}) = {avant}", e.groupe(SILVER[t], veille(deb)) == avant == e.groupe(t, veille(deb))
            yield f"{t} {deb} (début du {ver}) = {ver} {t}", e.groupe(SILVER[t], deb) == f"{ver} {t}" == e.groupe(t, deb)
    # dates attendues d'après les posts cités dans le YAML (le 15/12)
    attendus = [("league", "2026-10-26", "v3 ligue"), ("league", "2026-10-27", "v4 ligue"), ("league", "2026-11-25", "v4 ligue"),
                ("league", "2026-11-28", "v5 ligue"), ("cup", "2026-11-15", "v4 coupe"), ("friendly", "2026-10-27", "v4 amical"),
                ("friendly", "2026-10-28", "v5 amical"), ("friendly", "2026-11-28", "v5 amical"), ("friendly", "2026-12-04", "v5 amical"),
                ("friendly", "2026-12-05", "v6 amical"), ("friendly", "2026-12-15T08:00:00", "v6 amical"),
                # 28/12 : v6 « enabled in all game types » (post 4de5d623, publié le 22/12 09:29 UTC), confirmé par les notes du 26/12
                ("league", "2026-12-19", "v5 ligue"), ("league", "2026-12-22", "v6 ligue"), ("league", "2026-12-28", "v6 ligue"),
                ("cup", "2026-12-21", "v5 coupe"), ("cup", "2026-12-25", "v6 coupe"), ("friendly", "2026-12-28", "v6 amical"),
                # 28/12 : v7 en amical seulement (News 04cdfc9a, 11:11 UTC, après l amical de 08:00)
                ("friendly", "2026-12-29", "v7 amical"), ("league", "2026-12-29", "v6 ligue"), ("cup", "2026-12-29", "v6 coupe")]
    for c, j, g in attendus:
        yield f"{c} {j} = {g}", e.groupe(c, j) == g
    yield "compétition inconnue = None", e.groupe("national", "2026-12-01") is None
    yield "amical du 28/11 : v5 sûr", not e.version_incertaine("friendly", "2026-11-28")
    yield "amicaux du 29/11 et du 04/12 : v5 ou v6 non prouvé", e.version_incertaine("friendly", "2026-11-29") and \
        e.version_incertaine("friendly", "2026-12-04")
    yield "amical du 05/12 : v6, plus incertain", not e.version_incertaine("friendly", "2026-12-05")
    yield "ligue du 30/11 : pas de fenêtre incertaine", not e.version_incertaine("league", "2026-11-30")
    yield "ligue du 21/12 (avant l'annonce du 22/12) : v5 ou v6 non prouvé, jamais mêlé", e.version_incertaine("league", "2026-12-21") and \
        e.version_incertaine("cup", "2026-12-21") and not e.version_incertaine("league", "2026-12-22")
    yield "dernier groupe : v6 en ligue et coupe, v7 en amical", [e.versions()[t][-1][1] for t in ("ligue", "coupe", "amical")] == ["v6", "v6", "v7"]
    yield "amical du 28/12 : v6 ou v7 non prouvé ; 29/12 : v7", e.version_incertaine("friendly", "2026-12-28") and \
        not e.version_incertaine("friendly", "2026-12-29")
    import experiences_deduites as xd
    yield "libellé incertain tiré du fichier", [xd.version_amical(j) for j in ("2026-12-28", "2026-12-01", "2026-12-29")] == \
        ["v6 ou v7 amical (non prouvé)", "v5 ou v6 amical (non prouvé)", "v7 amical"]
    yield "GROUPES contient v6 ligue et v6 coupe", "v6 ligue" in e.GROUPES and "v6 coupe" in e.GROUPES
    yield "GROUPES lu dans le fichier, v6 amical compris", "v6 amical" in e.GROUPES and "v5 ligue" in e.GROUPES
    # le code n'a aucune date : un autre fichier donne d'autres groupes
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "v.yaml"
        f.write_text("ligue:\n  - {version: v9, debut: 2026-01-01}\n  - {version: v10, debut: 2026-06-01, incertain_depuis: 2026-05-20}\n",
                     encoding="utf-8")
        yield "autre fichier : 31/05 = v9 ligue, incertain", e.groupe("league", "2026-05-31", f) == "v9 ligue" and \
            e.version_incertaine("league", "2026-05-31", f)
        yield "autre fichier : 01/06 = v10 ligue", e.groupe("league", "2026-06-01", f) == "v10 ligue"
        yield "autre fichier : pas d'amical = None", e.groupe("friendly", "2026-06-01", f) is None


def main() -> int:
    res = list(cas())
    for nom, ok in res:
        print(("OK  " if ok else "KO  ") + nom)
    ko = sum(not ok for _, ok in res)
    print(f"{len(res) - ko}/{len(res)}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.exit(main())

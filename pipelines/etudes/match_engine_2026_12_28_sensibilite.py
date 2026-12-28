"""Sensibilité de la relance du 28/12/2026 : « v5 ligue » sans les matchs du 21/12. Lecture seule.

Raison : silver.bv_news 4de5d623 (22/12 09:29 UTC) dit « v6 engine has been enabled in all game types » ; le jour exact
n'est pas écrit, donc les matchs du 21/12 sont probablement v5, sans preuve. Mêmes méthodes, graine et tirages que
match_engine_2026_12_02.py ; seul le périmètre est coupé à FIN (inclus). N'imprime que les lignes de résultat.
Usage : python -I pipelines/etudes/match_engine_2026_12_28_sensibilite.py a|b [tirages] [graine]
"""
import contextlib
import io
import os
import sys
from pathlib import Path

os.environ["ME_GROUPE"] = "v5 ligue"
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import match_engine_2026_12_02 as E  # noqa: E402

FIN = "2026-12-19"
MOTS = ("association présente", "indéterminé", "graine", "équipes-matchs ont", "n joueurs (cas complets)", "Corrélation part5")


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("a", "b"):
        sys.exit(__doc__)
    M = E.matchs_decoupe()
    M["perimetre"] = M.perimetre & (M.match_day <= FIN)  # même objet que le cache lu par A et B
    P = M[M.perimetre]
    tampon = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    with contextlib.redirect_stdout(tampon):
        E.main()
        tampon.flush()
        texte = tampon.buffer.getvalue().decode("utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"{E.GROUPE_ETUDE} jusqu'au {FIN} : {len(P)} matchs, {int(P.is_mine.sum())} à nous, dernier jour {P.match_day.max()}")
    for ligne in texte.splitlines():
        if any(m in ligne for m in MOTS):
            print(ligne)


if __name__ == "__main__":
    main()

"""Relance du 21/12/2026 de l'étude du Match Engine sur le groupe « v5 ligue ». Lecture seule.

Équivaut à `ME_GROUPE='v5 ligue' python -I pipelines/etudes/match_engine_2026_12_02.py ...` : la variable d'environnement est
posée ici, avant l'import, parce que les lancements autorisés n'acceptent pas de préfixe de variable.
  python -I pipelines/etudes/match_engine_2026_12_21.py direct perimetre|a|b|c|e1 [args]   -> match_engine_2026_12_02.py tel quel
  python -I pipelines/etudes/match_engine_2026_12_21.py cache perimetre|a|b|c <cache.pkl> [tirages] [graine]
      -> match_engine_2026_12_09.py (mêmes méthodes, événements lus dans silver.bv_fixture_api, matchs et box en cache)
Méthodes, graine (20261116) et tirages (2 000) inchangés.
"""
import os
import sys
from pathlib import Path

os.environ["ME_GROUPE"] = "v5 ligue"
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 3 or sys.argv[1] not in ("direct", "cache"):
        sys.exit(__doc__)
    mode = sys.argv[1]
    sys.argv = [sys.argv[0]] + sys.argv[2:]
    print(f"ME_GROUPE = {os.environ['ME_GROUPE']} ; mode = {mode}")
    if mode == "direct":
        import match_engine_2026_12_02 as E
        print(f"GROUPE_ETUDE = {E.GROUPE_ETUDE}")
        E.main()
    else:
        import match_engine_2026_12_09 as E9
        print(f"GROUPE_ETUDE = {E9.E.GROUPE_ETUDE}")
        E9.main()


if __name__ == "__main__":
    main()

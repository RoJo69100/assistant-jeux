# Avancement par jeu

Généré le 16/12/2026 à 14:13 (Paris) par `python -I pipelines/avancement.py` ; règles des portes : `docs/attentes/avancement.yaml`.
✅ porte passée, ❌ non passée ; chaque porte donne sa preuve. Score = portes passées sur 6.

| Jeu | Score | % | C | B | R | P | J | G |
|---|---|---|---|---|---|---|---|---|
| basketvibe | 3/6 | 50 % | ✅ | ❌ | ✅ | ❌ | ❌ | ✅ |
| hockeynation | 2/6 | 33 % | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ |
| hardwood | 1/6 | 17 % | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| derbymanager | 1/6 | 17 % | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| teamsoccer | 1/6 | 17 % | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| sixzeroleague | 1/6 | 17 % | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |

## basketvibe — 3/6 (50 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ✅ | rythme quotidien ; bronze.raw_pages : dernière capture il y a 1 h ; une capture chacun des 7 jours du 09/12 au 15/12 |
| B base | ❌ | contrat_core.py : 1 contrôle ❌ (staff fraîcheur 52 j) |
| R règles et fiche | ✅ | 9 skills, 73 références ; docs/fiches/basketvibe/resume.md |
| P plan quotidien | ❌ | outputs/basketvibe/ du 10/12 au 16/12 : 4/7 que-faire (manquants : 10/12, 12/12, 14/12) ; base-indisponible le 10/12, 12/12, 14/12, 15/12 |
| J jugé | ❌ | docs/jugements/basketvibe.yaml : 2 jours jugés sur 3 |
| G gain en jeu | ✅ | kpi_hebdo.py, lundi 14/12 contre 16/11 : rang 8 → 6 (gagné), force 54,7 → 55,4 (+0,7) |

## hockeynation — 2/6 (33 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ✅ | rythme quotidien ; bronze.raw_pages : dernière capture il y a 0 h ; une capture chacun des 7 jours du 09/12 au 15/12 |
| B base | ❌ | contrat_core.py : 1 contrôle ❌ (training_plan fraîcheur 14 j) |
| R règles et fiche | ✅ | 9 skills, 35 références ; docs/fiches/hockeynation/resume.md |
| P plan quotidien | ❌ | outputs/hockeynation/ du 10/12 au 16/12 : 1/7 que-faire (manquants : 10/12, 11/12, 12/12, 13/12, 14/12, 15/12) |
| J jugé | ❌ | docs/jugements/hockeynation.yaml : aucun jour jugé |
| G gain en jeu | ❌ | non mesurable |

## hardwood — 1/6 (17 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ❌ | rythme hebdomadaire (capture de moins de 7 j) ; bronze.raw_pages : dernière capture il y a 39 j (927 h) |
| B base | ❌ | contrat_core.py : 4 contrôles ❌ (player_daily fraîcheur 42 j; standing fraîcheur 39 j; academy_prospect fraîcheur 39 j, +1) |
| R règles et fiche | ✅ | 4 skills, 32 références ; docs/fiches/hardwood/resume.md |
| P plan quotidien | ❌ | outputs/hardwood/ du 09/12 au 15/12 : 0/7 que-faire |
| J jugé | ❌ | docs/jugements/hardwood.yaml : aucun jour jugé |
| G gain en jeu | ❌ | non mesurable |

## derbymanager — 1/6 (17 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ❌ | rythme hebdomadaire (capture de moins de 7 j) ; bronze.raw_pages : dernière capture il y a 40 j (952 h) |
| B base | ❌ | contrat_core.py : 7 contrôles ❌ (player_daily fraîcheur 40 j; fixture fraîcheur 40 j; standing fraîcheur 40 j, +4) |
| R règles et fiche | ✅ | 4 skills, 33 références ; docs/fiches/derbymanager/resume.md |
| P plan quotidien | ❌ | outputs/derbymanager/ du 09/12 au 15/12 : 0/7 que-faire |
| J jugé | ❌ | docs/jugements/derbymanager.yaml : aucun jour jugé |
| G gain en jeu | ❌ | non mesurable |

## teamsoccer — 1/6 (17 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ❌ | rythme hebdomadaire (capture de moins de 7 j) ; bronze.raw_pages : dernière capture il y a 42 j (1001 h) |
| B base | ❌ | contrat_core.py : 10 contrôles ❌ (player_daily fraîcheur 42 j; fixture fraîcheur 18 j; standing fraîcheur 43 j, +7) |
| R règles et fiche | ✅ | 7 skills, 54 références ; docs/fiches/teamsoccer/resume.md |
| P plan quotidien | ❌ | outputs/teamsoccer/ du 09/12 au 15/12 : 0/7 que-faire |
| J jugé | ❌ | docs/jugements/teamsoccer.yaml : aucun jour jugé |
| G gain en jeu | ❌ | non mesurable |

## sixzeroleague — 1/6 (17 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ❌ | rythme hebdomadaire (capture de moins de 7 j) ; bronze.raw_pages : dernière capture il y a 28 j (670 h) |
| B base | ❌ | contrat_core.py : 7 contrôles ❌ (player_daily fraîcheur 28 j; fixture fraîcheur 36 j; standing fraîcheur 38 j, +4) |
| R règles et fiche | ✅ | 6 skills, 45 références ; docs/fiches/sixzeroleague/resume.md |
| P plan quotidien | ❌ | outputs/sixzeroleague/ du 09/12 au 15/12 : 0/7 que-faire |
| J jugé | ❌ | docs/jugements/sixzeroleague.yaml : aucun jour jugé |
| G gain en jeu | ❌ | non mesurable |

## Jeux lite (pipelines/jeux_lite.py etat)

Pas de score sur 6. Niveau 1 = captures, pages de règles et fiche.

| Jeu | Captures (dernière) | Pages de règles | Fiche | Niveau 1 | Prochaine action |
|---|---|---|---|---|---|
| hattrick | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| sokker | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| trophymanager | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| dugout | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| finalwhistle | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| fmp | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| rockingsoccer | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| itsagoal | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| footballlegacy | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| teamhb | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| vmmanager | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| worldaces | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| redzoneaction | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| fromthepavilion | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| myracingcareer | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| cyclingsimulator | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |

# Avancement par jeu

Généré le 21/12/2026 à 16:25 (Paris) par `python -I pipelines/avancement.py` ; règles des portes : `docs/attentes/avancement.yaml`.
✅ porte passée, ❌ non passée ; chaque porte donne sa preuve. Score = portes passées sur 6.

| Jeu | Score | % | C | B | R | P | J | G |
|---|---|---|---|---|---|---|---|---|
| basketvibe | 3/6 | 50 % | ✅ | ❌ | ✅ | ❌ | ❌ | ✅ |
| hockeynation | 1/6 | 17 % | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
| hardwood | 2/6 | 33 % | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ |
| derbymanager | 2/6 | 33 % | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ |
| teamsoccer | 2/6 | 33 % | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ |
| sixzeroleague | 2/6 | 33 % | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ |

## basketvibe — 3/6 (50 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ✅ | rythme quotidien ; bronze.raw_pages : dernière capture il y a 1 h ; une capture chacun des 7 jours du 14/12 au 20/12 |
| B base | ❌ | contrat_core.py : 1 contrôle ❌ (staff fraîcheur 57 j) |
| R règles et fiche | ✅ | 9 skills, 73 références ; docs/fiches/basketvibe/resume.md |
| P plan quotidien | ❌ | outputs/basketvibe/ du 15/12 au 21/12 : 6/7 que-faire (manquants : 19/12) ; base-indisponible le 15/12 |
| J jugé | ❌ | docs/jugements/basketvibe.yaml : 2 jours jugés sur 3 |
| G gain en jeu | ✅ | kpi_hebdo.py, lundi 21/12 contre 23/11 : rang 8 → 5 (gagné), force 52,5 → 55,4 (+2,9) |

## hockeynation — 1/6 (17 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ❌ | rythme quotidien ; bronze.raw_pages : dernière capture il y a 3 h ; jours sans capture : 17/12 |
| B base | ❌ | contrat_core.py : 4 contrôles ❌ (player_daily fraîcheur 5 j; standing fraîcheur 5 j; finance_daily fraîcheur 12 j, +1) |
| R règles et fiche | ✅ | 9 skills, 35 références ; docs/fiches/hockeynation/resume.md |
| P plan quotidien | ❌ | outputs/hockeynation/ du 14/12 au 20/12 : 1/7 que-faire (manquants : 14/12, 15/12, 17/12, 18/12, 19/12, 20/12) |
| J jugé | ❌ | docs/jugements/hockeynation.yaml : aucun jour jugé |
| G gain en jeu | ❌ | non mesurable |

## hardwood — 2/6 (33 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ✅ | rythme hebdomadaire (capture de moins de 7 j) ; bronze.raw_pages : dernière capture il y a 1 j (19 h) |
| B base | ❌ | contrat_core.py : 2 contrôles ❌ (standing fraîcheur 25 j; staff fraîcheur 50 j) |
| R règles et fiche | ✅ | 4 skills, 32 références ; docs/fiches/hardwood/resume.md |
| P plan quotidien | ❌ | outputs/hardwood/ du 14/12 au 20/12 : 0/7 que-faire |
| J jugé | ❌ | docs/jugements/hardwood.yaml : aucun jour jugé |
| G gain en jeu | ❌ | non mesurable |

## derbymanager — 2/6 (33 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ✅ | rythme hebdomadaire (capture de moins de 7 j) ; bronze.raw_pages : dernière capture il y a 1 j (31 h) |
| B base | ❌ | contrat_core.py : 7 contrôles ❌ (player_daily fraîcheur 24 j; fixture fraîcheur 45 j; standing fraîcheur 43 j, +4) |
| R règles et fiche | ✅ | 4 skills, 33 références ; docs/fiches/derbymanager/resume.md |
| P plan quotidien | ❌ | outputs/derbymanager/ du 14/12 au 20/12 : 0/7 que-faire |
| J jugé | ❌ | docs/jugements/derbymanager.yaml : aucun jour jugé |
| G gain en jeu | ❌ | non mesurable |

## teamsoccer — 2/6 (33 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ✅ | rythme hebdomadaire (capture de moins de 7 j) ; bronze.raw_pages : dernière capture il y a 1 j (17 h) |
| B base | ❌ | contrat_core.py : 5 contrôles ❌ (finance_daily fraîcheur 47 j; market_listing fraîcheur 47 j; staff fraîcheur 52 j, +2) |
| R règles et fiche | ✅ | 7 skills, 54 références ; docs/fiches/teamsoccer/resume.md |
| P plan quotidien | ❌ | outputs/teamsoccer/ du 14/12 au 20/12 : 0/7 que-faire |
| J jugé | ❌ | docs/jugements/teamsoccer.yaml : aucun jour jugé |
| G gain en jeu | ❌ | non mesurable |

## sixzeroleague — 2/6 (33 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ✅ | rythme hebdomadaire (capture de moins de 7 j) ; bronze.raw_pages : dernière capture il y a 2 j (43 h) |
| B base | ❌ | contrat_core.py : 3 contrôles ❌ (market_listing fraîcheur 44 j; training_plan fraîcheur 44 j; facility fraîcheur 44 j) |
| R règles et fiche | ✅ | 6 skills, 45 références ; docs/fiches/sixzeroleague/resume.md |
| P plan quotidien | ❌ | outputs/sixzeroleague/ du 14/12 au 20/12 : 0/7 que-faire |
| J jugé | ❌ | docs/jugements/sixzeroleague.yaml : aucun jour jugé |
| G gain en jeu | ❌ | non mesurable |

## Jeux lite (pipelines/jeux_lite.py etat)

Pas de score sur 6. Niveau 1 = captures, pages de règles et fiche.

| Jeu | Captures (dernière) | Pages de règles | Fiche | Niveau 1 | Prochaine action |
|---|---|---|---|---|---|
| hattrick | 18 (2026-12-20) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| sokker | 108 (2026-12-20) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| trophymanager | 11 (2026-12-20) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| dugout | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| finalwhistle | 46 (2026-12-19) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| fmp | 228 (2026-12-20) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| rockingsoccer | 55 (2026-12-20) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| itsagoal | 27 (2026-12-20) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| footballlegacy | 33 (2026-12-20) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| teamhb | 5 (2026-12-20) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| vmmanager | 41 (2026-12-19) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| worldaces | 73 (2026-12-20) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| redzoneaction | 16 (2026-12-20) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| fromthepavilion | 4 (2026-12-20) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| myracingcareer | 211 (2026-12-20) | 1 | non | ❌ | exporte le Discord en .txt dans data/discord/myracingcareer/ puis python pipelines/import_discord.py myracingcareer |
| cyclingsimulator | 19 (2026-12-20) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| tenniswebmanager | 23 (2026-12-18) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |

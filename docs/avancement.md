# Avancement par jeu

Généré le 28/12/2026 à 22:17 (Paris) par `python -I pipelines/avancement.py` ; règles des portes : `docs/attentes/avancement.yaml`.
✅ porte passée, ❌ non passée ; chaque porte donne sa preuve. Score = portes passées sur 6.

| Jeu | Score | % | C | B | R | P | J | G |
|---|---|---|---|---|---|---|---|---|
| basketvibe | 4/6 | 67 % | ✅ | ✅ | ✅ | ❌ | ❌ | ✅ |
| hockeynation | 4/6 | 67 % | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| hardwood | 2/6 | 33 % | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ |
| derbymanager | 2/6 | 33 % | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ |
| teamsoccer | 2/6 | 33 % | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ |
| sixzeroleague | 2/6 | 33 % | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ |

## basketvibe — 4/6 (67 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ✅ | rythme quotidien ; bronze.raw_pages : dernière capture il y a 1 h ; une capture chacun des 7 jours du 21/12 au 27/12 |
| B base | ✅ | contrat_core.py : aucun ❌ |
| R règles et fiche | ✅ | 9 skills, 73 références ; docs/fiches/basketvibe/resume.md |
| P plan quotidien | ❌ | outputs/basketvibe/ du 22/12 au 28/12 : 7/7 que-faire ; base-indisponible le 23/12 |
| J jugé | ❌ | docs/jugements/basketvibe.yaml : 2 jours jugés sur 3 |
| G gain en jeu | ✅ | kpi_hebdo.py, lundi 28/12 contre 30/11 : rang 8 → 3 (gagné), force 54,9 → 56,1 (+1,2) |

## hockeynation — 4/6 (67 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ✅ | rythme quotidien ; bronze.raw_pages : dernière capture il y a 0 h ; une capture chacun des 7 jours du 21/12 au 27/12 |
| B base | ✅ | contrat_core.py : aucun ❌ |
| R règles et fiche | ✅ | 9 skills, 35 références ; docs/fiches/hockeynation/resume.md |
| P plan quotidien | ✅ | outputs/hockeynation/ du 22/12 au 28/12 : 7/7 que-faire |
| J jugé | ❌ | docs/jugements/hockeynation.yaml : aucun jour jugé |
| G gain en jeu | ❌ | non mesurable |

## hardwood — 2/6 (33 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ✅ | rythme hebdomadaire (capture de moins de 7 j) ; bronze.raw_pages : dernière capture il y a 0 j (0 h) |
| B base | ❌ | contrat_core.py : 1 contrôle ❌ (standing fraîcheur 28 j) |
| R règles et fiche | ✅ | 4 skills, 32 références ; docs/fiches/hardwood/resume.md |
| P plan quotidien | ❌ | outputs/hardwood/ du 22/12 au 28/12 : 1/7 que-faire (manquants : 22/12, 23/12, 24/12, 25/12, 26/12, 27/12) |
| J jugé | ❌ | docs/jugements/hardwood.yaml : aucun jour jugé |
| G gain en jeu | ❌ | non mesurable |

## derbymanager — 2/6 (33 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ✅ | rythme hebdomadaire (capture de moins de 7 j) ; bronze.raw_pages : dernière capture il y a 2 j (37 h) |
| B base | ❌ | contrat_core.py : 7 contrôles ❌ (player_daily fraîcheur 31 j; fixture lignes 0; standing lignes 0, +4) |
| R règles et fiche | ✅ | 4 skills, 33 références ; docs/fiches/derbymanager/resume.md |
| P plan quotidien | ❌ | outputs/derbymanager/ du 21/12 au 27/12 : 0/7 que-faire |
| J jugé | ❌ | docs/jugements/derbymanager.yaml : aucun jour jugé |
| G gain en jeu | ❌ | non mesurable |

## teamsoccer — 2/6 (33 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ✅ | rythme hebdomadaire (capture de moins de 7 j) ; bronze.raw_pages : dernière capture il y a 1 j (32 h) |
| B base | ❌ | contrat_core.py : 5 contrôles ❌ (standing fraîcheur 9 j; finance_daily lignes 0; market_listing lignes 0, +2) |
| R règles et fiche | ✅ | 7 skills, 54 références ; docs/fiches/teamsoccer/resume.md |
| P plan quotidien | ❌ | outputs/teamsoccer/ du 21/12 au 27/12 : 0/7 que-faire |
| J jugé | ❌ | docs/jugements/teamsoccer.yaml : aucun jour jugé |
| G gain en jeu | ❌ | non mesurable |

## sixzeroleague — 2/6 (33 %)

| Porte | | Preuve |
|---|---|---|
| C collecte fraîche | ✅ | rythme hebdomadaire (capture de moins de 7 j) ; bronze.raw_pages : dernière capture il y a 4 j (99 h) |
| B base | ❌ | contrat_core.py : 4 contrôles ❌ (fixture colonnes vides non déclarées my_result, my_score, opp_score; market_listing lignes 0; training_plan lignes 0, +1) |
| R règles et fiche | ✅ | 6 skills, 45 références ; docs/fiches/sixzeroleague/resume.md |
| P plan quotidien | ❌ | outputs/sixzeroleague/ du 21/12 au 27/12 : 0/7 que-faire |
| J jugé | ❌ | docs/jugements/sixzeroleague.yaml : aucun jour jugé |
| G gain en jeu | ❌ | non mesurable |

## Jeux lite (pipelines/jeux_lite.py etat)

Pas de score sur 6. Niveau 1 = captures, pages de règles et fiche.

| Jeu | Captures (dernière) | Pages de règles | Fiche | Niveau 1 | Prochaine action |
|---|---|---|---|---|---|
| hattrick | 21 (2026-12-24) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| sokker | 130 (2026-12-24) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| trophymanager | 19 (2026-12-24) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| dugout | 0 | 0 | non | ❌ | installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu |
| finalwhistle | 139 (2026-12-24) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| fmp | 267 (2026-12-24) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| rockingsoccer | 87 (2026-12-24) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| itsagoal | 33 (2026-12-24) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| footballlegacy | 39 (2026-12-24) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| teamhb | 10 (2026-12-24) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| vmmanager | 191 (2026-12-24) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| worldaces | 89 (2026-12-24) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| redzoneaction | 23 (2026-12-24) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| fromthepavilion | 5 (2026-12-24) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| myracingcareer | 230 (2026-12-24) | 1 | non | ❌ | exporte le Discord en .txt dans data/discord/myracingcareer/ puis python pipelines/import_discord.py myracingcareer |
| cyclingsimulator | 25 (2026-12-24) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |
| tenniswebmanager | 159 (2026-12-28) | 0 | non | ❌ | ouvre le manuel, la FAQ, le guide |

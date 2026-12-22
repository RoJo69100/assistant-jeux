# Hockey Nation — intersaison S27 → S28 (22/12/2026, jour 59)

Sources : `silver.hn_players` (PRO 22/12 ; FRM, U21, U17 du 16/12), `gold.hn_draft_board`, `gold.hn_potential`, `gold.hn_cap_outlook`, import et choix de draft (API). Potentiel = fourchette calculée, pas une promesse. Âges donnés au 22/12 (+1 à la nouvelle saison). Les échanges sont proposés par toi, aucun ici.

## Actions, dans l'ordre

| Priorité | Catégorie | Action |
|---|---|---|
| 🟥 URGENT | Export | Exporte Contract talks, Salary cap et Draft picks (relevés du 25/11, 20/12 et 09/12) |
| 🟥 URGENT | Académie/Draft | Mets les scouts sur la ligue du choix n° 32 (rangs 25 à 40) : 1 seul joueur repéré sur 100 |
| 🟥 URGENT | Académie/Draft | Saisis les pré-instructions (tableau Draft) avant le 26/12 20:00 |
| 🟧 IMPORTANT | Finances | Ne prolonge ni Blednov ni Seppälä |
| 🟧 IMPORTANT | Finances | Signe en ELC Koukal (LD) et Arnold (ailier droit, U21) |
| 🟧 IMPORTANT | Finances | Signe en Farm Roponen et Daněk ; libère Stampfli et Berg avant (15 attaquants FRM au plus) |
| 🟧 IMPORTANT | Finances | Signe en Farm Krejčí (G) et Drouin (LD) |

## Draft (26/12 21:00, pré-instructions avant 20:00)

Score sur 100, le même pour tous (`pipelines/draft_score_hockeynation.py`) : 50 points par match U17, 30 potentiel, 20 besoin au poste (« plus de stats »). Le club d'origine ne compte pas. Gardiens écartés.

Joueurs de 27 ans ou moins à potentiel max 75+ : LW 7, C 6, RW 8, LD 4, RD 3.

| Choix | Cible 1 | Cible 2 | Cible 3 |
|---|---|---|---|
| n° 8 | Levi Freitag RD (85 ; 0,70 pt/m) | Danil Orlov LW (78 ; 1,10) | Lucas Wagner RD (77 ; 0,81 ; potentiel inconnu) |
| n° 28 | René Bubeník LD (75 ; 0,81) | Roy Daigle RD (72 ; 0,77 ; inconnu) | Barry Dellandrea LW (71 ; 0,93) |
| n° 32 (autre ligue) | repli : mieux classé disponible | | |
| n° 48 | Vladimirs Kūla RD (74 ; 0,80 ; inconnu) | Donald Samson RD (72 ; 0,77 ; inconnu) | Denis Vodopivec LW (70 ; 0,88) |
| n° 68 | Rory Hardie RW (62 ; 0,85) | Dylan Alberink LD (57 ; 0,60 ; inconnu) | Christian Tessier RW (54 ; 1,02 ; inconnu) |
| n° 88 | Jesse Higgins LD (62 ; 0,57) | Ben Pfeiffer RD (56 ; 0,57) | Slavomír Obšut C (47 ; 0,60 ; inconnu) |

Un potentiel inconnu (jamais scouté) compte 0,30 sur 1.

## Import Draft

Mička (C, DEF et FOF, 44-101) est déjà sélectionné : on garde. L'autre option est Hettinger (G, 57-66), plus sûr mais plafonné bas.

## Contrats PRO qui finissent

| Joueur | Âge | Note | Salaire | Décision |
|---|---|---|---|---|
| Blednov (RW/C) | 33 | 74 | 4,37 M | laisser partir (ta décision) |
| Seppälä (LD) | 32 | 73 | 4,40 M | laisser partir |
| Bélanger (LW) | 24 | 63 | déjà prolongé à 1,96 M | rien |

S28 : 50,88 M déjà engagés (22 contrats, 2,9 M de rachats) ; plafond S28 absent de la base.

## Lineup S28 sans Blednov ni Seppälä

| Ligne | LW | C | RW | LD | RD |
|---|---|---|---|---|---|
| 1 | Conte | de Bruin | Spinka | Munk | Nokelainen |
| 2 | Hakkarainen | Papež | Lubowitz | Burns | Marquardt |
| 3 | Yokoyama | Flink | Stone | Koukal | Kabát |
| 4 | Bélanger | Jasiński | Arnold | | |
| G | Kovalev | Lauper | | | |

Contrôle des trous, pas une lineup à saisir. Arnold : 54 aujourd'hui, potentiel 60-88.

## U21 et U17 à la nouvelle saison

| Groupe | Qui | Décision |
|---|---|---|
| U21 de 21 ans (partent sans contrat) | Roponen (pot. 88), Daněk (74), Krejčí (66), Drouin (62) | Farm |
| U21 de 21 ans | Cooper (61), Öhgren (50), Arhosuo (47) | laisser partir |
| U17 de 17 ans | Dunn, Duguay, Hardie | à reprendre à la draft |
| U17 de 17 ans | Klose (68), Adams (56), van Hoorn (56), Marchenko (86) | pas de choix réservé |
| U21 de 20 ans | Arnold (pot. 88) en PRO ; Francis (83), Hrdlička (76) restent en U21 |

FRM après ces mouvements : 23 joueurs, 14 attaquants, 6 défenseurs, 3 gardiens (Koukal parti en PRO).

## Non vérifié

- Pré-instructions déjà saisies ou non (relevé du 09/12).
- Prix des ELC de Koukal et Arnold, et plafond S28.
- Niveau réel des remplaçants en PRO (Koukal 63, Arnold 54).

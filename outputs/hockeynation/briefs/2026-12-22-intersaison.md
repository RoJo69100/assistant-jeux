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
| 🟧 IMPORTANT | Finances | Signe en Farm Roponen et Daněk ; libère Stampfli, Edward Berg, Gmür et Ahmala |
| 🟧 IMPORTANT | Académie/Draft | Redescends Kaneda (ELC) en U21 |
| 🟥 URGENT | Académie/Draft | Import Draft : sélectionne Lamb à la place de Mička, avant le 26/12 |
| 🟧 IMPORTANT | Finances | Signe en Farm Krejčí (G) et Drouin (LD) |

## Draft (26/12 21:00, pré-instructions avant 20:00)

Score sur 100 (`pipelines/draft_score_hockeynation.py`) : 50 points par match U17, 30 potentiel, 20 besoin au poste. Écartés : talent faible DEF (défenseur) ou SHO/PAS (attaquant), ou aucun talent fort clé. Talents vérifiés d'abord ; le club d'origine ne compte pas ; gardiens écartés.

| Choix | Cible 1 | Cible 2 | Cible 3 | Repli (talents non vus) |
|---|---|---|---|---|
| n° 8 | Levi Freitag RD (85 ; SKA+CHK) | Danil Orlov LW (78 ; PWR+PAS) | Steven Boutin LW (72 ; PWR+SHO) | Lucas Wagner RD |
| n° 28 | René Bubeník LD (75 ; SKA+PAS) | Barry Dellandrea LW (71 ; SHO+PAS) | Curt Mackenzie RD (66 ; PAS+CHK) | Roy Daigle RD |
| n° 32 (autre ligue) | mieux classé disponible | | | |
| n° 48 | Denis Vodopivec LW (70 ; END+PAS) | Jorge Rosenbaum RW (59 ; PWR+PAS) | Mika Öysti C (51 ; SKA+DSC ; potentiel 41) | Vladimirs Kūla RD |
| n° 68 | Clinton Huel C (42 ; END+FOF) | Leopold Potraviny RW (35 ; PAS+DSC) | Lee Pfeffer RW (32 ; SKA+PAS) | Dylan Alberink LD |
| n° 88 | Vasyl Vydra C (36 ; SHO+PAS) | Oscar de Man LW (34 ; SKA+DEF) | Kevin Uden LW (32 ; PAS+FOF) | Slavomír Obšut C |

Sortent avec la règle : Ma, Hardie, Higgins, Pfeiffer. Rôles et endurance par ligne : [grille](2026-12-22-roles.md).

## Import Draft

Avec la règle des talents, Mička (sélectionné) sort : faible en SHO. Choix : Lamb (RD, forts PWR et CHK ; potentiel 39-91). Christiansen (LD) passe aussi, mais son point faible est END.

## Contrats PRO qui finissent

| Joueur | Âge | Note | Salaire | Décision |
|---|---|---|---|---|
| Blednov (RW/C) | 33 | 74 | 4,37 M | laisser partir (ta décision) |
| Seppälä (LD) | 32 | 73 | 4,40 M | laisser partir |
| Bélanger (LW) | 24 | 63 | déjà prolongé à 1,96 M | rien |

S28 : 50,88 M déjà engagés (22 contrats, 2,9 M de rachats) ; plafond S28 absent de la base.

## Compositions S28

[Les 4 équipes à 20](2026-12-22-compos-s28.md) (remplace la lineup et le tableau U21/U17 ci-dessous).

## Non vérifié

- Pré-instructions déjà saisies ou non (relevé du 09/12).
- Prix des ELC de Koukal et Arnold, et plafond S28.
- Niveau réel des remplaçants en PRO (Koukal 63, Arnold 54).

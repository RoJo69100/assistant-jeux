# Analyste PRO — série de 6 défaites de ligue (24/11 au 30/11), brief du 2026-12-01 ~20:00 Paris

Horizon : tout se saisit aujourd'hui (verrouillage du match du 02/12 18:00 = 02/12 17:00 ; cible = levice). Heures de Paris.
Sources lues ce tour : `silver.hn_games` (`my_result`), `silver.hn_game_detail` (teams.stats, periods, boxscore, players, summary.scoring[].strength), `silver.hn_api` /game/:id (Goal, Penalty, Substitution, Shot.goalie), `silver.hn_lineups` (1 seul jour en base : 30/11), fiche tactique du 30/11, étude événements du 01/12, skill match-calendrier 07 et 08.
Limites : (1) `match_engine_etat.py` a expiré (statement timeout), je n'ai donc pas relu le registre ; je m'appuie sur ce que tu m'as donné (réalisation, pas volume ; PK 75,5 % contre 87,0 %) et je le recoupe avec mes requêtes. (2) Le match du **01/12 18:45 contre Essen n'est pas en base** (`hn_games` : statut `upcoming`, dernier relevé 17:24 UTC ; aucun /game/:id). (3) Le détail du **30/11 22:00 (Palm Desert) n'a été capté qu'à la fin de P1** (21:21 UTC) : P1 seule (tirs 5-8, but contre en PP à 15:28) ; score final 3-4 lu dans `hn_games`.
Périmètre : la série compte 6 défaites (le 24/11 18:00, 0-6 à Kocúrkovo, précède ta liste ; je l'inclus). Deux sont des défaites aux tirs au but (25/11, 26/11) : 2 points pris, mais `my_result` = L.

## 1. Par match et par période (nous – eux, à forces égales sauf mention)
| match (Paris) | score | buts P1 / P2 / P3 | tirs P1 / P2 / P3 (total) | PP nous | PP eux | PIM nous – eux | gardien (arrêts) |
|---|---|---|---|---|---|---|---|
| 24/11 18:00 @Kocúrkovo | 0-6 | 0-4 / 0-1 / 0-1 | 13-14 / 11-5 / 12-10 (36-29) | 0/4 | 0/1 | 2 – 8 | Kovalev 7/10 (sorti à 14:59, 3 buts), Lauper 16/19 |
| 25/11 23:30 @Forest Hills | 3-4 (TaB) | 0-0 / 3-2 / 0-1, prol. 0-0 | 10-9 / 16-16 / 9-20 / 3-3 (38-48) | 0/5 | 1/3 | 6 – 10 | Lauper 45/48 (93,8 %) |
| 26/11 18:15 vs Grande Cache | 3-4 (TaB) | 0-0 / 2-3 / 1-0, prol. 0-0 | 16-13 / 22-9 / 5-9 / 3-1 (46-32) | 1/2 | 0/3 | 6 – 4 | Lauper 29/32 (90,6 %) |
| 29/11 00:45 @Roswell | 3-5 | 1-2 / 1-0 (but 3-3 à 46:30) / 1-3 | 9-15 / 10-7 / 15-14 (34-36) | 1/7 | 0/0 | 0 – 16 | Lauper 31/36 (86,1 %) |
| 29/11 18:45 vs Dallas | 1-5 | 0-3 / 0-0 / 1-2 | 12-16 / 11-14 / 11-9 (34-39) | 0/3 | 0/1 | 2 – 8 | Lauper 8/11 (sorti à 13:35, 3 buts), Kovalev 26/28 |
| 30/11 22:00 @Palm Desert | 3-4 | P1 0-1 (détail P1 seul) | P1 5-8 | ? | PP contre 1/2 (Stibor, 15:28, après pén. de Burns à 13:36) | 4 – ? | Kovalev (titulaire) ; arrêts P1 non lus |
Lecture : sur les 5 matchs complets, tirs 188-184 (50,5 %), buts 10-22 en temps réglementaire. Nous avons eu 21 supériorités (2 buts) et subi 8 infériorités (1 but en PP encaissé) ; en plus, 1 but encaissé en infériorité adverse (« SH », Jaquet à Roswell) pendant une de nos supériorités.
- **Réalisation** : 10 buts sur 188 tirs = 5,3 %. Notre taux S27 sur 25 matchs de ligue détaillés = 10,2 % (87/856) : on en attendait 19,2 ; z = −2,2.
- **Défense/gardien** : 22 buts sur 184 tirs = 88,0 % d'arrêts contre 89,2 % sur S27 (88 buts / 818 tirs) : on en attendait 19,9 ; écart de 2 buts, ordinaire.
- **PP** : 2/21 = 9,5 % contre 18,3 % pour la ligue S27 (164/896, 101 matchs) et 16,7 % pour nous (16/96) : attendu 3,5-3,8 buts, écart de 1,5 à 1,8.
- **PK (série)** : 1 but sur 8 (87,5 %) : la PK n'explique PAS cette série (le 75,5 % en défaite du registre vient des défaites d'avant : voir §5).
- Écart de réalisation = ≈ −9 buts, défense ≈ −2, PP ≈ −1,7 (chevauchement : le PP fait partie des 10 buts). La série est d'abord un déficit de finition.

## 2. Séries décisives (minute de jeu, mm:ss depuis le début du match)
| match | série | contexte juste avant |
|---|---|---|
| 24/11 | 0-4 de 9:07 à 16:48 (4 buts à forces égales sur 14 tirs, Miller ×2, Gerber, Šimčík) ; 0-5 à 38:30, 0-6 à 45:32 | une seule pénalité adverse avant (2:15) ; Kovalev sorti après le 3e but (14:59) |
| 25/11 | menait 3-2 à 35:36 ; égalisation adverse en **PP à 50:44** (Westra) | pénalité de Nokelainen (holding) à 49:46 ; P3 : tirs 9-20 ; puis prol. 0-0, TaB perdus |
| 26/11 | 0-3 de 24:22 à 35:56 (3 buts sur 9 tirs, P2 où nous tirions 22-9) ; remontée 3-3 (Lubowitz en PP 39:23, Lubowitz 42:40) | 2 pénalités de Lubowitz en P1 (1:20, 17:58) ; TaB perdus |
| 29/11 00:45 | 3-3 à 46:30 puis **4-3 à 51:37 but en infériorité adverse (Jaquet)** à 15 s d'une de nos supériorités (pén. adverse à 51:22), 5-3 à 59:14 (Jaquet : triplé) | notre PP : 1/7 sur le match |
| 29/11 18:45 | 0-3 en 13:35 (0:13, 2:16, 13:35, Lauper sorti) ; **0-4 à 50:13 et 0-5 à 50:21, deux buts en 8 s** (Kovalev dans le but) | notre pén. (Papež) à 11:14 puis but adverse à 13:35 juste après la fin de l'infériorité ; 3 pénalités adverses en P2 sans but pour nous (0/3) |
| 30/11 | 0-1 en PP à 15:28 | 2 pénalités nôtres (Spinka 5:49, Burns 13:36) en P1 |
Constat : 9 buts encaissés en P1 en 5 matchs (10 en 6) pour 1 but marqué ; P3 : 3-7. Les deux matchs « domination de tirs » (26/11 +14, 24/11 +7) sont perdus par des séries de 3-4 buts sur peu de tirs adverses. Deux égalisations adverses clés viennent d'une pénalité de notre côté (25/11, 30/11).

## 3. Joueur par joueur (nos 18 patineurs ont joué les 25 matchs S27 : aucun changement de composition depuis le 01/11)
Joueurs avec +/- ≤ −2 ou PIM ≥ 4 dans la série (boxscore) :
| match | joueur (poste) | min | +/- | PIM | tirs | note |
|---|---|---|---|---|---|---|
| 24/11 | de Bruin (C) | 21 | −3 | 0 | 4 | |
| 24/11 | Nokelainen (RD) | 21 | −3 | 0 | 0 | |
| 24/11 | Seppälä (LD) | 24 | −3 | 0 | 2 | fatigue 35 |
| 24/11 | Spinka (RW), Yokoyama (LW) | 18, 19 | −3 | 0 | 1, 3 | |
| 24/11 | Kabát (RD), Munk (LD) | 13, 14 | −2 | 0 | 2, 1 | |
| 26/11 | Flink (C), Hakkarainen (LW), Jasiński (RW) | 9, 8, 6 | −3 chacun | 0 | 3, 2, 1 | L4 sur la glace pour 3 buts en 6-9 min |
| 26/11 | Burns (LD), Marquardt (RD) | 23, 22 | −2 | 0 | 0, 1 | |
| 26/11 | **Lubowitz (RW)** | 14 | +1 | **4** | 6 | 2 buts, 2 pénalités |
| 29/11 00:45 | Burns −3 ; Marquardt −3 ; Blednov, de Bruin, Hakkarainen, Lubowitz −2 | 15-24 | | 0 | | |
| 29/11 18:45 | Nokelainen −3 ; Seppälä −3 (25 min, fatigue 37) ; Bélanger, de Bruin (7 tirs), Papež (2 PIM), Spinka, Stone, Yokoyama −2 | | | | | |
(25/11 : aucun joueur ≤ −2 ni PIM ≥ 4. 30/11 : boxscore P1 seul, non évalué.)
Cumul des 5 matchs complets :
- **Plus fort** : Kabát (RD, END 2) 3 buts sur 10 tirs, +/- 0,0 par match ; Conte (+0,2), Blednov (0,0), Lubowitz (0,0, 2 buts, mais 6 PIM), Munk (0,0) : la L3 et la paire D3 sont à 0 quand tout le reste est à −1,2 environ.
- **Plus faible** : de Bruin (C1, 22,4 min) 31 tirs, **0 but**, −1,4 par match ; Seppälä −1,4 ; Nokelainen, Yokoyama, Spinka, Marquardt, Hakkarainen −1,2.
- **Anomalie** : Seppälä (END 4) joue 25,7 min en série (23,6 en victoire) et finit à fatigue 36 en moyenne contre 8-25 pour tous les autres (Kabát 23, Lubowitz 25) ; il porte aussi PP1-D, PK3-2 et 4v4-2. Sa fatigue est plus du double de celle de Nokelainen (9), son partenaire.
- Finition de la L1 (Yokoyama, de Bruin, Spinka) : 51 tirs, 1 but (2 %) en 5 matchs.
Sur 25 matchs S27 (+/- par 60 min de glace) : Conte +2,16, Munk +1,28, Blednov +1,22, Lubowitz +1,19, Kabát +1,05 ; Papež −0,43, de Bruin −0,92, Seppälä −0,89 ; L4 : Hakkarainen −2,10, Jasiński −1,98, Flink −1,24. Attention : ces +/- sont des petits nombres (le registre classe chaque unité « indéterminé », IC95 contient 0).
Gardiens, S27 (matchs ≥ 30 min de glace) : Kovalev 464/510 = 91,0 % (17 matchs), Lauper 222/249 = 89,2 % (8 matchs). Kovalev à repos ≤ 24 h : 90,3 % (10 matchs) contre 91,8 % à repos > 24 h (7) : la fatigue du gardien ne se voit pas. Titulaires de la série : Kovalev 24/11 et 30/11, Lauper 25/11, 26/11, 28/11, 29/11 (Lauper démarre aussi 11/05 V, 11/12 D, 11/18 D : bilan Lauper titulaire 1 V – 6 D, Kovalev 8 V – 11 D ; écart non significatif, n trop petit).

## 4. Adversaires
- 22 buts contre répartis sur 19 buteurs : Jaquet (Roswell) 3 le 28/11 (dont le but en infériorité adverse à 51:37), Jurčo (Dallas) 2, Miller (Kocúrkovo) 2 ; tous les autres 1. Aucun joueur clé récurrent, aucune cible à marquer individuellement.
- Focus / tactique adverse : inconnus (aucune donnée) ; notre réglage n'a pas varié (voir §6). Je n'en déduis aucun effet.

## 5. Comparaison avec le reste de la saison S27 (ligue, matchs détaillés ≥ 3 périodes)
| mesure | 5 matchs de série (D) | 11 autres D | 9 V | sépare V et D ? |
|---|---|---|---|---|
| part des tirs | 50,5 % (188-184) | 48,0 % (353-383) | 55,6 % (315-251) | oui, mais la série est dans la moyenne des D |
| réalisation | 5,3 % | 9,1 % | 14,3 % | oui ; la série est pire que les autres D |
| arrêts du gardien | 88,0 % | 87,7 % | 92,4 % | oui (en partie résultat) ; série = autres D |
| PP | 2/21 = 9,5 % | 8/41 = 19,5 % | 6/34 = 17,6 % | **ne sépare pas** (V 17,6 contre D autres 19,5) |
| PK (buts encaissés/infériorités) | 1/8 (87,5 % d'arrêts) | 10/34 (70,6 %) | 3/27 (88,9 %) | oui sur les 11 autres D, **pas sur la série** |
| PIM par match | 3,2 | 7,7 | 6,8 | ne sépare pas |
| pertes de palet par match | 7,0 | 8,3 | 8,2 | ne sépare pas |
| tirs bloqués par match | 13,0 | 10,3 | 8,2 | non lisible (sens ambigu) |
Part des tirs par période, toutes défaites S27 (série comprise) contre victoires : P1 45,5 % contre 54,1 % ; P2 51,1 % contre 55,4 % ; P3 49,7 % contre 57,3 % : l'écart est surtout en P1 et P3. Buts encaissés en P1 par match : D 1,75 (28/16) contre V 0,44 (4/9) ; en partie circulaire (un but en P1 fait la défaite), mais le fait que les 3 buts en 13:35 du 29/11 et les 4 du 24/11 tombent tous à forces égales reste notable.
Cause retenue : **déficit de finition ES et PP** (réalisation 5,3 % contre 10,2 % ; PP 9,5 % contre 18,3 %). Causes écartées parce qu'elles ne séparent pas : discipline (PIM), pertes, gardien (88,0 % contre 88,2 % ailleurs), repos entre matchs (buts en P1 ≥ 3 avec 18, 20, 24, 28, 48 h de repos), gardien titulaire (P1 : 1,26 but contre/match avec Kovalev, 1,29 avec Lauper).
Écart SO : TaB et prolongation de 2 des 6 défaites sont du hasard (aucun signal).
Volume : S26 (30 matchs) part des tirs 58,6 % / 58,2 % / 63,8 % par période ; S27 (25 matchs) 48,5 % / 52,6 % / 52,3 %. Changements entre les deux saisons : effectif, staff et présences courtes (29/10) : **trois facteurs mélangés, aucune conclusion causale possible** sur cette baisse de 7,6 points.

## 6. Ce qui a changé depuis le match précédent
- Patineurs : aucun changement (18 mêmes noms dans les 25 matchs S27). Plan de jeu : identique depuis le 31/10 (mentalité offensive, tempo normal, agressivité calme, pression normale, présences courtes, retrait du gardien 1 but « parfois », 2 buts « toujours »).
- Gardien titulaire : Lauper a démarré 4 des 5 derniers matchs complets ; lineup saisie le 30/11 = Kovalev titulaire, Lauper remplaçant.
- Historique des lineups avant le 30/11 : **non conservé en base** (`silver.hn_lineups` = 1 jour). Je ne peux pas dire si les unités PP/PK ont changé pendant la série.

## Points d'amélioration (3, tous à confiance faible : ce sont des TESTS, pas des décisions)
Aucun point ne dit « refaire la structure » : la série est un déficit de finition (z = −2,2 sur 188 tirs) et la structure produit 50,5 % des tirs et un xG supérieur (3,89 contre 3,46, donné par toi). Les trois tests ci-dessous sont indépendants (chacun a sa propre mesure).
| # | réglage exact à l'écran (à saisir aujourd'hui, avant 17:00 le 02/12) | chiffre qui le justifie | confiance | ce qui prouvera qu'il est faux |
|---|---|---|---|---|
| 1 | **Lineup A, attaque : échanger L2 et L3.** L2 = Conte (LW) – Blednov (C) – Lubowitz (RW) ; L3 = Bélanger (LW) – Papež (C) – Stone (RW). Paires D, PP, PK et plan inchangés. | +/- par 60 min S27 : Conte +2,16, Blednov +1,22, Lubowitz +1,19 contre Bélanger −0,29, Papež −0,43, Stone −0,14 ; notes 73/74/66 contre 62/70/65 ; L3 joue 15:04 contre 16:54 pour L2. Contre-argument : END 4/5/4 sous le seuil L2 (6+ toléré à 5), le registre classe les deux lignes « indéterminé » (+0,36 contre −0,06 par match, IC95 contiennent 0). | faible | Le nouvel L2 (Conte, Blednov, Lubowitz) finit avec un +/- moyen < −1 par joueur et par match sur les 3 matchs du 02/12, 03/12 et 05/12, ou une fatigue moyenne > 25 (boxscore `tiredness`, aujourd'hui 17-24) ; test de `silver.hn_game_detail.boxscore`. |
| 2 | **PP1 : mettre Bélanger en LW à la place de Hakkarainen ; Hakkarainen passe en PP2 LW.** Reste de PP1 (de Bruin C, Lubowitz RW, Seppälä D, Blednov ANY) et PP2 inchangé. | Buts en PP S27 : de Bruin 5, Lubowitz 4, **Bélanger 4**, Hakkarainen 1 (16 en tout) ; tirs/buts S27 : Bélanger 75 tirs 12 buts (16 %), Hakkarainen 32 tirs 2 buts (6 %) ; Hakkarainen END 2 déjà sur L4 et PP1 (fatigue 22). Réserve : l'unité qui a marqué n'est pas prouvée (lineups d'avant le 30/11 absents) ; C-059 proposait l'inverse sur la formule SHO+PAS+SKA (24 contre 19). | faible | PP < 1 but sur les 12 premières supériorités (3 matchs) ; le test est de faible puissance, la décision réelle attend 87 supériorités (registre). |
| 3 | **Plan de jeu : durée des présences « short » → « normal » (41-49 s).** Rien d'autre ne change. | Seul réglage de plan modifié depuis S26 (29/10) ; part des tirs 51,1 % en S27 contre 60,2 % en S26 (1315-868), effectif et staff changés aussi : facteurs mélangés, d'où le test. Test déjà proposé le 27/11, non saisi. | faible | Part des tirs sur les 3 matchs du 02/12, 03/12, 05/12 < 51,1 % (somme `teams.*.stats.shots`, notre côté), ou arrêts du gardien < 88 % (sa valeur S27 : 89,2 %). |
Ne pas toucher : gardiens (Kovalev titulaire, 91,0 % contre Lauper 89,2 %, indéterminé sur 249 tirs ; repos sans effet), PK (87,5 % en série), pénalités (PIM bas), mentalité/agressivité. Seppälä (fatigue 36, 25 min) est signalé mais je ne propose pas de changer la paire : les seuls remplaçants à gauche (Burns 66, Munk 66) sont notés 7 points en dessous et les +/- par minute de Seppälä (−0,89) ne le séparent pas de de Bruin (−0,92). Si les points 1 à 3 sont saisis ensemble, lis leurs trois mesures séparément (+/- de la nouvelle L2, PP, part des tirs) ; ne pas attendre plus de 3 matchs (02/12, 03/12, 05/12 : dernière journée le 05/12).

## Il me manque
- Le match du 01/12 contre Essen : exporter la page du match (aujourd'hui, après le coup d'envoi 18:45 ; le relevé de matchs de 19:44 UTC n'y est pas) pour compter qui a joué et si la série continue.
- Le détail complet du 30/11 contre Palm Desert : ré-exporter la page du match terminé (le relevé en base s'arrête à la fin de P1) pour avoir périodes 2-3, boxscore et gardien.
- Historique des lineups PRO : un export Lineups par jour (aujourd'hui, un seul jour en base) pour relier unités PP/PK et buts.
- Le registre `match_engine_etat.py` : expiré, à relancer quand la base répond.

## Propositions
| id | date | texte | mesure | statut |
|---|---|---|---|---|
| C-063 | 2026-12-01 | Lineup A : L2 = Conte–Blednov–Lubowitz, L3 = Bélanger–Papež–Stone | `boxscore` 02/12, 03/12, 05/12 : +/- ≥ −1 par joueur et par match ; tort si fatigue > 25 | ouvert (test) |
| C-064 | 2026-12-01 | PP1 LW = Bélanger, PP2 LW = Hakkarainen (remplace C-059) | PP ≥ 1 but sur 12 supériorités ; `summary.scoring` strength PP | ouvert (test) |
| C-065 | 2026-12-01 | Plan de jeu : présences « normal » (court → normal) | part des tirs ≥ 51,1 % et arrêts ≥ 88 % sur 3 matchs | ouvert (test) |
| L-020 | 2026-12-01 | Série 24/11-30/11 (5 matchs complets, 6 défaites) : tirs 188-184, réalisation 5,3 % contre 10,2 % en S27 (z −2,2), PP 2/21 contre 18,3 % de ligue, PK 7/8, gardien 88,0 % contre 89,2 % : déficit de finition, pas de structure ni de PK. | `silver.hn_game_detail` | à surveiller |
| L-021 | 2026-12-01 | S27 : part des tirs 51,1 % contre 60,2 % en S26 ; P1 et P3 séparent défaites et victoires (45,5 % / 49,7 % contre 54,1 % / 57,3 %) ; cause non isolée (effectif, staff, présences courtes). | 25 + 30 matchs | hypothèse |

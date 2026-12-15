# BasketVibe — tous nos amicaux depuis le 24/10 : où le travail des tests est perdu (15/12/2026)

Demande de l'utilisateur, 15/12 : « c'est le 20e amical au moins que je fais avec des tests ». Le code comptait 3 amicaux vérifiés
pour E1 et l'étude du 09/12 disait « l'expérience n'avance plus » depuis le 20/11. Ce document compte **tous** les amicaux joués
(`core.fixture`, `played`, depuis le 24/10), pas seulement ceux de la file, et dit pour chacun pourquoi il compte ou non.
Ce sont des **associations, pas des causes** (adversaires différents d'un match à l'autre, réglages choisis et non tirés au sort).

Script : `python -I pipelines/etudes/amicaux_tous.py lire <cache>` (9 requêtes, une à la fois, le 15/12 vers 15 h Paris), puis
`… inventaire <cache> 2026-12-15`. Tests : `pipelines/etudes/test_amicaux_tous.py`. Registre lu : `outputs/basketvibe/fait-*.md`
sur main (73da59a, qui contient la fusion de `claude/passage-quotidien` du 15/12).

## 1. Inventaire (53 amicaux joués du 24/10 au 15/12)

Colonnes : version = `groupe()` (point 2 ; « (v6 ?) » = 29/11–04/12, v5 ou v6 non prouvé) ; page = match `finished` dans
`silver.bv_matches` et partie `period-box` dans `silver.bv_fixture_api` ; box = période 0 dans `silver.bv_match_player_stats` ;
Q1-Q4 = quarts présents ; pbp = partie `play-by-play` ; tactique = ligne de `silver.bv_match_tactics` (page « réglages utilisés ») ;
agressivité = cran API (écran = cran + 1) de nos cinq de chaque quart (cinq de départ du quart × consigne du joueur) ; zone, tir
cran 4 (joueurs), quarts Primary = `gold.bv_amical_reglage` ; écran contrôlé = `gold.bv_saisie_joueurs` (amical, `sauvegarde_match`
vrai sur toutes les lignes ; « - » = aucune ligne) ; déduit (18/11) = `experiences_deduites.etiqueter` au jour du match avec les
lignes du registre antérieures ; balise = `[expérience=…]` du registre ; compté = règle en vigueur jusqu'au 15/12
(`aujourdhui.verifier` : balise + réglage conforme + `debut` 10/11 + une expérience après l'autre) ; raison = UNE raison, dans
l'ordre : avant `debut`, page absente, tactique absente, sans balise, réglage non conforme, autre.

| date | adversaire | rés. | version | page (statut) | box | Q1-Q4 | pbp | tactique | agressivité par quart (nos cinq) | zone | tir cran 4 | quarts Primary | écran contrôlé | déduit (18/11) | balise | compté | raison |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 24/10 | キャットフードが大好きです。 | L | v4 amical | oui | oui | 4/4 | oui | oui | cran 0 partout | Middle | 1 | 0 | oui | aucune | non | non | avant debut |
| 25/10 | Aquile La Spezia | W | v4 amical | oui | oui | 4/4 | oui | oui | cran 2 partout | Middle | 1 | 0 | - | E5:B | non | non | avant debut |
| 26/10 | Debrecen Ravens | L | v4 amical | oui | oui | 4/4 | oui | oui | cran 2 partout | Middle | 0 | 0 | oui | E5:B | non | non | avant debut |
| 27/10 | New Generation | W | v4 amical | oui | oui | 4/4 | oui | non | inconnue | - | - | - | oui | aucune | non | non | avant debut |
| 28/10 | Mallorca Waves | L | v5 amical | non (absent de silver.bv_matches) | non | 0/4 | non | non | inconnue | - | - | - | - | aucune | non | non | avant debut |
| 29/10 | BC Statyba Telsiai | L | v5 amical | oui | oui | 4/4 | oui | oui | Q1 00002 Q2 00000 Q3 00002 Q4 00002 | Middle | 1 | 0 | - | aucune | non | non | avant debut |
| 30/10 | Istanbul Cobras | W | v5 amical | oui | oui | 4/4 | oui | oui | Q1 00002 Q2 00000 Q3 00022 Q4 00022 | Perimeter | 1 | 0 | oui | aucune | non | non | avant debut |
| 31/10 | BC Calije | L | v5 amical | oui | oui | 4/4 | oui | oui | Q1 00002 Q2 00000 Q3 00022 Q4 00022 | Rim | 1 | 0 | non | aucune | non | non | avant debut |
| 01/11 | Granada Sentinel | W | v5 amical | oui | oui | 4/4 | oui | oui | Q1 00002 Q2 00000 Q3 00022 Q4 00022 | Perimeter | 1 | 0 | - | aucune | non | non | avant debut |
| 02/11 | Galit sa gobyerno | L | v5 amical | oui | oui | 4/4 | oui | oui | Q1 00002 Q2 00000 Q3 00022 Q4 00022 | Middle | 1 | 0 | - | aucune | non | non | avant debut |
| 03/11 | NY Lighters | L | v5 amical | oui | oui | 4/4 | oui | oui | cran 0 partout | Perimeter | 0 | 0 | - | aucune | non | non | avant debut |
| 04/11 | baker street | W | v5 amical | oui | oui | 4/4 | oui | oui | Q1 00002 Q2 00000 Q3 00002 Q4 00002 | Middle | 2 | 1 | - | aucune | non | non | avant debut |
| 05/11 | /HAVEX/ | L | v5 amical | oui | oui | 4/4 | oui | oui | cran 0 partout | Perimeter | 1 | 0 | oui | aucune | non | non | avant debut |
| 06/11 | The Bombers | L | v5 amical | oui | oui | 4/4 | oui | oui | Q1 00002 Q2 00000 Q3 00002 Q4 00002 | Middle | 2 | 1 | - | aucune | non | non | avant debut |
| 07/11 | Knight Jays | L | v5 amical | oui | oui | 4/4 | oui | oui | cran 0 partout | Perimeter | 0 | 0 | - | aucune | non | non | avant debut |
| 08/11 | New York City Cyclones | L | v5 amical | oui | oui | 4/4 | oui | oui | cran 0 partout | Perimeter | 0 | 0 | - | aucune | non | non | avant debut |
| 09/11 | Garden City | L | v5 amical | oui | oui | 4/4 | oui | oui | cran 0 partout | Perimeter | 1 | 0 | non | aucune | non | non | avant debut |
| 10/11 | Opper Cards | W | v5 amical | non (absent de silver.bv_matches) | non | 0/4 | non | non | inconnue | - | - | - | - | aucune | non | non | page absente |
| 11/11 | Launceston Ligers | L | v5 amical | oui | oui | 4/4 | oui | oui | Q1 00002 Q2 00000 Q3 00002 Q4 00002 | Middle | 2 | 1 | non | aucune | non | non | sans balise (écran sauvegardé non contrôlé) |
| 12/11 | San Junipero Bytes | W | v5 amical | oui | oui | 4/4 | oui | oui | Q1 00002 Q2 00000 Q3 00002 Q4 00002 | Middle | 2 | 1 | - | aucune | non | non | sans balise (écran sauvegardé non contrôlé) |
| 13/11 | Hapoel Nehamia(Galil) | W | v5 amical | oui | oui | 4/4 | oui | oui | Q1 00000 Q2 00000 Q3 00000 Q4 00002 | Middle | 2 | 1 | - | aucune | non | non | sans balise (écran sauvegardé non contrôlé) |
| 14/11 | Artificial Instinct | W | v5 amical | oui | oui | 4/4 | oui | oui | cran 2 partout | Perimeter | 1 | 0 | oui | E1:A | E1:A | oui | — |
| 15/11 | Hapoel Nehamia(Galil) | W | v5 amical | oui | oui | 4/4 | oui | oui | Q1 00002 Q2 00000 Q3 00002 Q4 00002 | Middle | 2 | 1 | - | aucune | non | non | sans balise (écran sauvegardé non contrôlé) |
| 16/11 | Hapoel Nehamia(Galil) | W | v5 amical | oui | oui | 4/4 | oui | oui | Q1 00002 Q2 00000 Q3 00002 Q4 00002 | Middle | 2 | 1 | - | aucune | non | non | sans balise (écran sauvegardé non contrôlé) |
| 17/11 | Union Heidelberg | W | v5 amical | oui | oui | 4/4 | oui | oui | Q1 00002 Q2 00000 Q3 00002 Q4 00002 | Middle | 2 | 1 | - | aucune | non | non | sans balise (écran sauvegardé non contrôlé) |
| 18/11 | Union Heidelberg | L | v5 amical | oui | oui | 4/4 | oui | oui | cran 2 partout | Perimeter | 0 | 0 | oui | E1:A | E1:A (5 lignes) | oui | — |
| 19/11 | BG Bangers | L | v5 amical | oui | oui | 4/4 | oui | oui | cran 2 partout | Middle | 0 | 0 | oui | E5:B | E5:B | non | autre : pas ouverte : E1 non terminée |
| 20/11 | FuzzyTeam | L | v5 amical | oui | oui | 4/4 | oui | oui | cran 4 partout | Perimeter | 0 | 0 | oui | E1:B | E1:B | oui | — |
| 21/11 | General Mines Ironmasters | W | v5 amical | non (scheduled_lineups) | non | 0/4 | non | non | inconnue | - | - | - | oui | aucune | non | non | page absente |
| 22/11 | Milano Jazz | W | v5 amical | oui | oui | 4/4 | oui | oui | cran 2 partout | Middle | 0 | 0 | - | E5:B | non | non | sans balise (écran sauvegardé non contrôlé) |
| 23/11 | CB Pilaristas | W | v5 amical | oui | oui | 4/4 | oui | oui | cran 2 partout | Middle | 0 | 0 | - | E5:B | non | non | sans balise (écran sauvegardé non contrôlé) |
| 24/11 | Kaunas | W | v5 amical | oui | oui | 4/4 | oui | non | inconnue | - | - | - | oui | aucune | non | non | tactique absente |
| 25/11 | SC Barcelona | W | v5 amical | oui | oui | 4/4 | oui | non | inconnue | - | - | - | oui | aucune | non | non | tactique absente |
| 26/11 | Garden City | L | v5 amical | oui | oui | 4/4 | oui | non | inconnue | - | - | - | oui | aucune | non | non | tactique absente |
| 27/11 | Janusz Team | W | v5 amical | oui | oui | 4/4 | oui | non | inconnue | - | - | - | oui | aucune | non | non | tactique absente |
| 28/11 | Saile C.B. | W | v5 amical | oui | oui | 4/4 | oui | oui | cran 2 partout | Perimeter | 0 | 0 | oui | E5:A | E5:A | non | autre : pas ouverte : E1 non terminée |
| 29/11 | LA TreePlanter | L | v5 amical (v6 ?) | oui | oui | 4/4 | oui | oui | cran 2 partout | Perimeter | 0 | 0 | oui | E5:A | E5:A | non | autre : pas ouverte : E1 non terminée |
| 30/11 | Real Clube Garça e Laço | W | v5 amical (v6 ?) | oui | oui | 4/4 | oui | oui | cran 2 partout | Middle | 0 | 0 | - | E5:B | non | non | sans balise (écran sauvegardé non contrôlé) |
| 01/12 | Cordoba Knicks | L | v5 amical (v6 ?) | oui | oui | 4/4 | oui | oui | cran 2 partout | Perimeter | 0 | 0 | oui | aucune | non | non | sans balise (aucune expérience en cours pour ce réglage (file de la règle du 18/11)) |
| 02/12 | Benyo Fighters | W | v5 amical (v6 ?) | oui | oui | 4/4 | oui | oui | cran 2 partout | Perimeter | 0 | 0 | oui | aucune | non | non | sans balise (aucune expérience en cours pour ce réglage (file de la règle du 18/11)) |
| 03/12 | Hannover Gamblers | W | v5 amical (v6 ?) | oui | oui | 4/4 | oui | oui | cran 2 partout | mixte | 0 | 0 | oui | aucune | non | non | sans balise (aucune expérience en cours pour ce réglage (file de la règle du 18/11)) |
| 04/12 | Juve Caserta Fidenza | W | v5 amical (v6 ?) | oui | oui | 4/4 | oui | oui | cran 2 partout | Perimeter | 0 | 0 | oui | aucune | non | non | sans balise (aucune expérience en cours pour ce réglage (file de la règle du 18/11)) |
| 05/12 | Wrzos Zmigrod | L | v6 amical | non (scheduled_lineups) | non | 0/4 | non | non | inconnue | - | - | - | oui | aucune | non | non | page absente |
| 06/12 | Pikl.lt | L | v6 amical | oui | oui | 4/4 | oui | non | inconnue | - | - | - | - | aucune | non | non | tactique absente |
| 07/12 | Team Voltz | L | v6 amical | oui | oui | 4/4 | oui | non | inconnue | - | - | - | - | aucune | non | non | tactique absente |
| 08/12 | Macabi Afula | W | v6 amical | oui | oui | 4/4 | oui | non | inconnue | - | - | - | - | aucune | non | non | tactique absente |
| 09/12 | Olala Parker | L | v6 amical | oui | oui | 4/4 | oui | non | inconnue | - | - | - | - | aucune | non | non | tactique absente |
| 10/12 | ZDANES BC | L | v6 amical | oui | oui | 4/4 | oui | oui | cran 2 partout | mixte | 0 | 0 | oui | aucune | non | non | sans balise (aucune expérience en cours pour ce réglage (file de la règle du 18/11)) |
| 11/12 | Haifa Suns | W | v6 amical | oui | oui | 4/4 | oui | oui | cran 2 partout | Perimeter | 0 | 0 | oui | aucune | non | non | sans balise (aucune expérience en cours pour ce réglage (file de la règle du 18/11)) |
| 12/12 | GAMIADES | L | v6 amical | non (absent de silver.bv_matches) | non | 0/4 | non | non | inconnue | - | - | - | - | aucune | non | non | page absente |
| 13/12 | MairenaBasket | W | v6 amical | oui | oui | 4/4 | oui | oui | cran 2 partout | Middle | 0 | 0 | - | E5:B | non | non | sans balise (écran sauvegardé non contrôlé) |
| 14/12 | Olympiacos bc | W | v6 amical | oui | oui | 4/4 | oui | oui | cran 2 partout | Middle | 0 | 0 | - | E5:B | non | non | sans balise (écran sauvegardé non contrôlé) |
| 15/12 | Paris LBoys | W | v6 amical | oui | oui | 4/4 | oui | oui | cran 2 partout | Middle | 0 | 0 | - | E5:B | non | non | sans balise (écran sauvegardé non contrôlé) |

| raison | amicaux |
|---|---|
| sans balise | 18 |
| avant debut | 17 |
| tactique absente | 8 |
| page absente | 4 |
| oui | 3 |
| autre | 3 |
| **total** | **53** |

| dont « sans balise » | amicaux |
|---|---|
| écran sauvegardé non contrôlé | 12 |
| aucune expérience en cours pour ce réglage (file de la règle du 18/11) | 6 |

Contrôle : comptés par expérience ici {'E1': 3} = aujourdhui.verifier {'E1': 3}. Requêtes : 9.

### Pourquoi 3 sur 53 (règle en vigueur jusqu'au 15/12)
- **39 amicaux ont tout ce qu'il faut en base** (page, box, Q1 à Q4, play-by-play et réglages utilisés) ; 3 seulement comptaient.
- **Avant `debut` (17)** : la règle M4 écarte tout amical d'avant le 10/11, même au réglage d'une expérience. 15 d'entre eux ont page
  et réglages ; 8 ont une agressivité uniforme (cran 0 le 24/10 et du 03 au 09/11, cran 2 les 25 et 26/10).
- **Sans balise (18)** : depuis le 18/11, seul `experiences_deduites.py` écrit les balises. Il n'a rien écrit pour 18 amicaux complets :
  - **12** : écran sauvegardé non contrôlé (aucune ligne ou une ligne fausse dans `gold.bv_saisie_joueurs`) ; la règle du 18/11 exige
    ce contrôle avant toute balise, alors que le réglage joué est en base ;
  - **6** (01/12 au 04/12, 10 et 11/12) : réglage tout neutre, mais pour `experiences_deduites` E1 est « finie » : il compte chaque
    ligne du registre, et `fait-2026-11-18.md` porte **5 lignes identiques** pour l'amical du 18/11 (déduites les 19, 20, 21, 22 et
    23/11 ; cause des répétitions non prouvée, historique git réécrit le 09/12). E1 a donc 7 lignes pour lui (≥ 4), puis E5 3 lignes
    (19/11, 28/11, 29/11 : « finie ») ; l'expérience en cours devient E2, qu'un réglage neutre ne sert pas.
- **Blocage** : `aujourdhui.verifier` compte, lui, chaque match une fois : E1 = 3 sur 4. Il n'ouvre E5 qu'à la fin de E1, donc les 3
  balises E5 ne comptent pas (« autre », 3), et `experiences_deduites` n'écrit plus jamais de balise E1 : E1 reste à 3 depuis le 20/11.
- **Tactique absente (8)** : la page « réglages utilisés » n'est pas en base pour les amicaux du 24 au 27/11 et du 06 au 09/12 (et du
  27/10). `gold.bv_captures_manquantes` ne la signale pas (elle ne liste ce 15/12 que GAMIADES 12/12 et Wrzos Zmigrod 05/12) et
  `aujourdhui.lecteurs_page_amical` ne demande la page d'un amical que pour le dernier joué ou un conseil ouvert (« le play-by-play
  d'un amical n'est lu par rien », justifié par le périmètre « v4 ligue » de l'étude).
- **Page absente (4)** : 10/11 et 12/12 absents de `silver.bv_matches` ; 21/11 et 05/12 restés au statut `scheduled_lineups`.
- **Réglage non conforme (0)** : aucun amical balisé n'a été joué autrement que sa balise.
- Agressivité réellement jouée (39 amicaux avec réglages) : cran 2 uniforme sur 19, cran 4 sur **1** (20/11), cran 0 uniforme sur 6,
  non uniforme sur 13 (29/10 au 17/11). Le niveau B de E1 (cran 4) n'a été joué qu'une fois.

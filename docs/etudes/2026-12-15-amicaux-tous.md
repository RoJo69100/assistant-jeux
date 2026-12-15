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

## 2. Versions du moteur (`docs/attentes/moteur-versions.yaml`, lu par `groupe()`)

Posts lus le 15/12 dans `silver.bv_news` (heures UTC). Citations mot pour mot.

| type | version | début | prouvé | phrase qui date l'entrée en vigueur (source) |
|---|---|---|---|---|
| ligue | v3 | 07/09 | non | aucune date ; « since v3, which was running in league games » (15bcf5cc…, 24/10 21:46). 07/09 = premier match en base |
| ligue, coupe | v4 | 27/10 | oui | « Tuesday, 27.10: the v4 engine goes live for all match types. » (15bcf5cc…, 24/10 21:46) ; confirmé le 27/10 16:44 : « The v4 engine now runs in league, cup and friendly games. » |
| ligue, coupe | v5 | 27/11 | **non** | « Engine v5 which was active in friendly games for quite some time get activated in all competitions. » (22f97f1d…, 27/11 06:55) : pas de date, publication = borne basse. Le 17/11 (9936581e…) : « The changes will take effect **at mid-season, after Round 11, alongside engine v5**. » Journée 11 = 25/11, journée 12 = 28/11 : aucun match de ligue les 26-27/11, le classement ne dépend pas du jour exact |
| amical | v3 | 10/10 | non | aucune ; 10/10 = premier amical en base |
| amical | v4 | 11/10 | non | « And first v4 engine changes enabled only in friendly games. » (8e897dc9…, 11/10 09:24) : publication = borne basse |
| amical | v5 | 28/10 | oui | « The v5 engine starts today in friendly games, focused on making the end of every quarter feel like real basketball. » (c1b0b64f…, 28/10 22:38) ; l'heure n'est pas écrite (amical du 28/10 à 08:00, absent de la base) |
| amical | v6 | 05/12 | **non** | « Let me summarize change which were already introduced in v6 engine enabled in friendly games » (1d0c9190…, 05/12 22:26) : publication = borne basse **comme demandé**, mais « already introduced » veut dire début au plus tard le 05/12 ; au plus tôt après le 28/11 23:54 (« v6 engine work started », c6c7f183…). Amicaux du 29/11 au 04/12 : v5 ou v6 non prouvé, hors de tout effectif d'expérience |

Ce qui change : la ligue du 27/11 au 14/12 (journées 12 à 18) n'est plus « v4 ligue » mais « v5 ligue ». **Le périmètre « v4 ligue »
de l'étude du 09/12 (508 matchs, du 02/11 au 07/12) mêlait donc v4 et v5** (matchs du 28/11 au 07/12) ; ses chiffres A, B1, B2 et C, et
l'effet d'un Intense recopié dans la fiche de ligue (−9,79), sont à refaire par version (non refait ici). `core.engine_version`
(base) n'a ni v5 ligue ni v6 amical : lecture seule ce jour, non corrigé ; `revue_hebdo.py` le lit.

### Appelants de `groupe()` et « v4 ligue » / « v5 amical » écrits en dur (15/12, après correction)
| endroit | rôle | décide ? | suite |
|---|---|---|---|
| `pipelines/etude_evenements_basketvibe.py:20-56` | `groupe()`, `version_incertaine()`, `GROUPES` | oui | **corrigé** : lit le YAML, plus de date dans le code |
| `pipelines/me_veille.py:67-80, 99-104` | déclencheur hebdomadaire de l'agent data-scientist, comptait « v4 ligue » | oui | **corrigé** : groupe de ligue en vigueur ; changement de version = déclencheur (sinon, avec moins de matchs v4 qu'à l'état du 02/12, plus jamais d'étude) |
| `pipelines/me_veille.py:122-134, 138-144` | consigne de l'agent et texte de `resume.md` (« v4 ligue », « moteur v4 ») | oui | **corrigé** : groupe passé en paramètre |
| `pipelines/etudes/match_engine_2026_12_02.py:24` | `GROUPE_ETUDE = "v4 ligue"` (périmètre A, B, C) | oui (via la consigne) | **corrigé** : `ME_GROUPE` le remplace ; défaut « v4 ligue » = 27/10 → 26/11 désormais |
| `.claude/agents/data-scientist.md:39` | liste des groupes de l'agent | oui | **corrigé** : renvoie au YAML et à `version_incertaine()` |
| `pipelines/aujourdhui.py:1065` (+ `pipelines/test_couverture_captures.py:72`) | la page d'un amical n'est demandée que pour le dernier amical ou un conseil, « périmètre v4 ligue » | oui (exports) | **non corrigé** : demander les pages anciennes et la page « réglages utilisés » suppose de changer `gold.bv_captures_manquantes` (base interdite en écriture ce tour) ; cause de 8 amicaux sans réglages |
| `pipelines/etudes/premier_essai_communs.py:16, 45, 73, 109`, `premier_essai_a_joueurs.py:103`, `premier_essai_b_minutes.py:117` | études datées du 16/11 | non | suivent `groupe()` ; relancées, elles découpent v4 / v5 ligue |
| `pipelines/etudes/match_engine_2026_12_09.py:50-51` ; `match_engine_2026_12_02.py:49-50, 110, 169` | études du 02/12 et du 09/12 | non (résultats publiés) | suivent `groupe()` |
| `pipelines/etude_evenements_calculs.py:17, 370` | `GROUPES` écrit à la main (étude du 10/11) | non | laissé : les groupes v5 ligue et v6 amical en sortent, sans mélange |
| `pipelines/etudes/complement_match_basketvibe.py:66` (`V4_LIGUE_DEBUT`), `exclusion_intense_basketvibe.py:25` (`debut="2026-10-27"`) | études datées (09/12) | non | laissés ; leur ligue « v4 » va jusqu'au 07/12 et mêle v5 : à dire si elles sont relancées |
| `docs/attentes/jeux/basketvibe.yaml:285, 480`, `docs/fiches/basketvibe/resume.md:37-42` | textes (« ligue v4 », acquis du 02/12) | non | laissés (hors fichiers autorisés) ; les acquis « v4 ligue » du 02/12 mêlent v4 et v5 depuis la journée 12 |
| `pipelines/etudes/amicaux_tous.py:121` | inventaire et comptage des amicaux | oui | lit `groupe()` et `version_incertaine()` |

## 3. Règle de comptage (compteur unique `experiences_deduites.compter`, 15/12)

Un amical compte pour une expérience selon le **réglage réellement joué en base** (`gold.bv_amical_reglage`, lu dans
`silver.bv_match_tactics`), jamais selon une ligne écrite dans `fait-*.md` : la balise `[expérience=…]` reste une annotation.
- **Relâché** :
  - la balise, puisque le réglage joué est en base ;
  - `debut` (10/11) : les amicaux d'avant comptent, étiquetés par leur réglage et leur version (cran 0 uniforme le 24/10 et du
    03 au 09/11, cran 2 les 25 et 26/10) ;
  - « au plus une dimension ≠ neutre » ;
  - l'ordre de la file (E5 attendait la fin de E1) ;
  - le contrôle de l'écran sauvegardé (`gold.bv_saisie_joueurs`), qui disait seulement que la saisie était faite ; le réglage joué
    le prouve.
  Pourquoi : la base donne, pour chaque match, l'agressivité de chaque joueur, la zone, les tireurs au cran 4 et les quarts
  Primary. L'effet d'une dimension se sépare des autres à l'analyse (point 4 : comparaison à zone égale, ou au sein d'un même
  joueur) au lieu d'écarter le match. Un même amical sert donc plusieurs expériences.
- **Gardé** :
  - la dimension doit être lisible au niveau du match : E1 = agressivité **uniforme** sur nos cinq (sinon deux niveaux se mêlent
    dans le même match ; 13 amicaux exclus de E1) ; E5 = une seule zone (2 « mixte » exclus) ; E3 = Primary aux 4 quarts (A) ou à
    aucun (B : 8 amicaux à 1 quart exclus) ; E2 = au moins 2 tireurs au cran 4 (A) ou au plus 1 (B) ;
  - une version par effectif : `groupe()`, et les amicaux du 29/11 au 04/12 (v5 ou v6 non prouvé) forment leur propre groupe.
- Les niveaux hors file sont gardés sous leur nom (« cran 0 » pour E1).

Tests d'abord, sur les 39 amicaux réels du point 1 (`pipelines/test_experiences_deduites.py`, qui échoue sur le code d'avant) :

| expérience | avant (compté, toutes versions) | après : v4 amical | après : v5 amical | après : v5 ou v6 (non prouvé) | après : v6 amical | après : total |
|---|---|---|---|---|---|---|
| E1 | 3 | A 2, cran 0 1 | A 6, B 1, cran 0 5 | A 6 | A 5 | 26 |
| E5 | 0 | B 3 | A 11, B 13, C 1 | A 4, B 1 | A 1, B 3 | 37 |
| E2 | 0 | B 3 | A 8, B 17 | B 6 | B 5 | 39 |
| E3 | 0 | B 3 | B 17 | B 6 | B 5 | 31 |
| E4 | 0 | habituel 3 | habituel 25 | habituel 6 | habituel 5 | 39 |

(E1 A = cran 2, B = cran 4 ; E5 A = Perimeter, B = Middle, C = Rim ; E2 A = 2 tireurs ou plus au cran 4 ; E3 A = Primary aux
4 quarts : **jamais joué**.) Les 14 amicaux sans réglages en base (page ou « réglages utilisés » absente) ne comptent nulle part.
`experiences_deduites.plan` compte aussi chaque ligne répétée une seule fois.

## 4. Premiers résultats (associations, pas causes)

`python -I pipelines/etudes/amicaux_tous.py effets <cache> 2000 20261116` (même cache que le point 1, aucune requête de plus).
**Ce sont des associations, pas des causes** : les adversaires changent, le réglage est choisi, pas tiré au sort.

- **Méthode de l'étude du 09/12** : bootstrap par match (grappes = matchs), graine 20261116, 2 000 tirages, IC à 95 % aux
  percentiles ; moins de 8 matchs au plus petit niveau = indéterminé (`premier_essai_communs.verdict`). Une version à la fois.
- **Mesures** : le mode `e1` de `match_engine_2026_12_02.py` (repris le 09/12) ne fait que **compter** les amicaux vérifiés ; il
  ne définit aucune mesure d'effet. Celles d'ici viennent de la carte du 10/11 (`docs/etudes/2026-11-10-carte-faisabilite.md`,
  1d) et du fichier d'expériences : E1 réussite adverse, plus les lancers francs adverses pour 100 tirs (skill
  basketvibe-tactique, 03-consignes-par-joueur) ; E5 réussite adverse à 2 points ; E2 tirs à 3 points des tireurs ; E3 tirs du
  joueur Primary par quart.
- **Ajustement** : E1 compare à zone égale (zone en covariable) ; E5 à agressivité moyenne égale (moyenne des crans pondérée par
  les minutes) ; E2 et E3 au sein d'un même joueur (effet fixe joueur), un joueur ne comptant que s'il a joué les deux crans.
- **Statut** : confirmé si l'IC exclut zéro du côté annoncé par le skill, infirmé s'il l'exclut de l'autre, sinon indéterminé.
- **n requis** : n × (2,8 × erreur type / estimé)², erreur type = largeur de l'IC / 3,92, soit 95 % et puissance 80 %, matchs des
  deux niveaux ensemble, jamais moins de 16 (8 par niveau). Un niveau à 1 match : variance non estimable, pas de n requis.
- **D'où venait le « 24 »** : carte de faisabilité du 10/11, ligne 1d « E1 agressivité (réussite adverse) : 24 (12 par niveau) »,
  reprise le 18/11. Formule de la carte : n par bras = 2 × (1,96 × sigma / effet)², **puissance 50 %**, avec 0 amical de la file :
  sigma et effet minimal d'E1 ne sont pas écrits, le script de calcul n'est plus dans le dépôt. Il est remplacé ci-dessous par la
  variance observée.

### E1 — agressivité défensive uniforme

n par niveau (point 3) : v4 A 2, cran 0 1 ; v5 A 6, B 1, cran 0 5 ; v5 ou v6 (non prouvé) A 6 ; v6 A 5.

| mesure (niveau − cran 2) | version | n niveau / réf. | estimé | IC 95 % | statut |
|---|---|---|---|---|---|
| réussite adverse (pts de %), cran 0 | v4 amical | 1 / 2 | +5,9 | - | indéterminé : 1 match au niveau, variance non estimable |
| lancers francs adverses / 100 tirs, cran 0 | v4 amical | 1 / 2 | −12,0 | - | indéterminé : idem |
| réussite adverse, B (cran 4) | v5 amical | 1 / 6 | +0,6 | - | indéterminé : idem |
| lancers francs adverses / 100 tirs, B (cran 4) | v5 amical | 1 / 6 | +32,6 | - | indéterminé : idem (un seul match, le 20/11) |
| réussite adverse, cran 0 | v5 amical | 5 / 6 | −2,3 | [−12,7 ; +5,6] | **indéterminé : n = 11, il en faut ≈ 352** |
| lancers francs adverses / 100 tirs, cran 0 | v5 amical | 5 / 6 | −3,6 | [−15,1 ; +9,4] | **indéterminé : n = 11, il en faut ≈ 264** |

v5 ou v6 (non prouvé) et v6 : cran 2 seul joué (A 6 et A 5), aucun contraste possible. Le cran 4 (B) n'a été joué qu'une fois
(20/11, v5) : **E1 niveau B reste à jouer, en v6** ; le cran 2 est déjà à 5 matchs en v6.

### E5 — zone défensive

n par niveau : v4 B 3 ; v5 A 11, B 13, C 1 ; v5 ou v6 (non prouvé) A 4, B 1 ; v6 A 1, B 3.

| mesure (niveau − Perimeter) | version | n niveau / réf. | estimé | IC 95 % | statut |
|---|---|---|---|---|---|
| réussite adverse à 2 pts (pts de %), Middle | v5 amical | 13 / 11 | +0,1 | [−5,3 ; +5,8] | **indéterminé : n = 24, il en faut plus de 1 000** (écart observé ≈ 0) |
| réussite adverse à 2 pts, Rim | v5 amical | 1 / 11 | +5,7 | - | indéterminé : 1 match au niveau |
| réussite adverse à 2 pts, Middle | v5 ou v6 (non prouvé) | 1 / 4 | −10,9 | - | indéterminé : 1 match au niveau |
| réussite adverse à 2 pts, Middle | v6 amical | 3 / 1 | −2,0 | - | indéterminé : 1 match de référence |

En v5, Middle et Perimeter donnent la même réussite adverse à 2 points (+0,1 point, IC ±5,5) : un écart de plusieurs points,
comme celui de la leçon proposée (Perimeter 45-55 %, Middle 64-66 %), n'est pas retrouvé. En v6, rien n'est mesurable.

### E2 — focus de tir de deux tireurs

n par niveau (matchs) : v4 B 3 ; v5 A 8, B 17 ; v5 ou v6 (non prouvé) B 6 ; v6 B 5. Mesure au joueur : un tireur au cran 4 contre
le même joueur au cran 2 (période 0, au moins 10 minutes).

| mesure (cran 4 − cran 2, même joueur) | version | matchs cran 4 / cran 2 | estimé | IC 95 % | statut |
|---|---|---|---|---|---|
| tirs à 3 pts / 36 min (1 joueur, 3 joueurs-matchs) | v4 amical | 2 / 1 | +6,0 | - | indéterminé : 1 match de référence |
| tirs à 3 pts / 36 min (2 joueurs, 28 joueurs-matchs) | v5 amical | 16 / 4 | +4,9 | [+0,6 ; +9,1] | **indéterminé : n = 20, il en faut ≈ 31** (4 matchs au cran 2 < 8) |
| part des tirs à 3 pts (pts de %) | v5 amical | 16 / 4 | +13,6 | [−2,5 ; +33,5] | **indéterminé : n = 20, il en faut ≈ 72** |

En v5, l'IC des tirs à 3 points exclut zéro dans le sens annoncé (plus de tirs au cran 4), mais 4 matchs seulement au cran 2
pour ces deux joueurs : pas de verdict sous la règle des 8 matchs. Aucun joueur n'a joué les deux crans en v6.

### E3 — focus offensif Primary

Le niveau A du fichier (Primary aux 4 quarts) n'a **jamais été joué** ; 8 amicaux v5 ont eu un Primary sur 1 quart. Mesure au
quart : le joueur Primary contre le même joueur au focus Normal.

| mesure (Primary − Normal, même joueur) | version | matchs Primary / Normal | estimé | IC 95 % | statut |
|---|---|---|---|---|---|
| tirs / 12 min dans le quart (1 joueur, 11 joueurs-quarts) | v5 amical | 8 / 2 | +2,5 | [−0,9 ; +4,9] | **indéterminé : n = 10, il en faut ≈ 28** |

v4, v5 ou v6 (non prouvé) et v6 : aucun joueur n'a joué les deux focus, rien de mesurable.

### E4 — réglage habituel

n : v4 3, v5 25, v5 ou v6 (non prouvé) 6, v6 5. Sa mesure (pente réussite à 3 points / compétence Trois points, 871 tirs requis
en v5 d'après le fichier d'expériences) demande les tirs du play-by-play : **non calculée ici**.

### Indice de version (pas une preuve)

Réussite aux lancers francs, deux équipes, moyenne par match : v4 67,6 % (3) ; v5 68,3 % (25) ; v5 ou v6 non prouvé 66,9 % (6) ;
v6 73,9 % (5). Le groupe du 29/11 au 04/12 ressemble au v5 plutôt qu'au v6, sans le prouver (6 et 5 matchs).

## 5. Porte et que-faire : un seul compteur

`experiences_deduites.etats(amicaux, conf, jour)` est la seule fonction lue par la porte matchengine
(`python -I pipelines/avancement.py --porte matchengine`) et par la ligne d'état du test d'amical du que-faire
(`aujourdhui.plan`) : `compter()` sur `gold.bv_amical_reglage` (même requête `REQUETE_REGLAGE`), dans la version des amicaux du
jour. Le n de la porte vient de ce compteur, plus du YAML ; verdict et source restent dans `docs/attentes/avancement.yaml`.
Test de cohérence : `pipelines/test_experiences_deduites.py` (`cas_coherence`), même texte dans la preuve de la porte et dans la
ligne du que-faire. Porte lancée le 15/12 sur la base : fermée (aucun verdict) ; compteur v6 : E1 2 sur 4 (A 5, B 0 ; manque B),
E5 2 sur 3 (A 1, B 3, C 0 ; manque C), E2 0 sur 3 (manque A), E3 0 sur 7 (manque A), E4 5 sur 16.

**Non changé** (hors des points 1 à 5) : le choix du niveau à jouer (`aujourdhui.test_en_cours`) suit encore le registre et
`verifier` ; il peut proposer E1 niveau A alors que la ligne d'état dit « manque B ». Même chose pour `revue_hebdo.py`.

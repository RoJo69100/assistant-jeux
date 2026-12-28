# Règles de l'utilisateur : tests de comportement (28/12/2026)

Source : `docs/regles-utilisateur.md` (136 lignes datées). Tests : `pipelines/test_regles_comportement.py`. Rien n'est tranché ici.

| Lignes | Nombre |
|---|---|
| Testées | 113, dont 18 en partie |
| Sans code | 15 |
| Remplacées par une règle plus récente, testée elle | 8 |

## Règles sans code (15 lignes)

| Date | Règle | Ce que fait le code |
|---|---|---|
| 21/12 | « on s'en fout du gros montant » | seuil fixe de 250 000 toujours appliqué (`police.SEUIL_GROS_MONTANT`) |
| 21/12 | « si ça existe pas tu fais la chose qui existe simplement » | consigne de session |
| 21/12 | Amical sans aucun export | Roster de moins de 72 h exigé, page du dernier amical demandée |
| 30/11 | Un achat nomme la vente qui suit | l'offre nomme le joueur qui sort du cinq, pas la vente |
| 30/11 | Pas de branches | consigne de session |
| 17/11 | Un traitement global | principe de conception |
| 19/11 | Équipe toutes les 168 h, « Mes enchères » si enchère ouverte | Équipe demandée après 24 h, « Mes enchères » jamais |
| 02/12 | « Droit au but » | consigne de réponse |
| 02/12 | Hockey Nation : réponse courte | « à brancher dans forme.py », pas fait |
| 22/12 | Plan quotidien pour deux jeux seulement | aucun interrupteur par jeu |
| 22/12 | Tâche planifiée quotidienne, « Programmer le plan HN » (2 lignes en double) | hors du dépôt |
| 22/12 | Exception acceptée | exception pour un seul achat |
| 23/12 | « On devrait pas utiliser ces infos » | le script capte encore les styles et mises des autres joueurs |

## Contradictions entre règles, sans remplacement écrit (12)

| Règle A | Règle B | Ce que fait le code |
|---|---|---|
| 02/12 et 22/12 : plafond jamais au-dessus de la médiane | Paragraphe « Plafond d'enchère » (04/12) : jeune = p75 des ventes | p75 pour un jeune |
| 21/12 : aucun seuil fixe de gros montant | 19/11 : police au-dessus de 250 000 | 250 000 |
| 21/12 : l'amical ne demande aucun export | 30/11 : porte de fraîcheur (Roster de l'amical) | porte appliquée |
| 30/11 : push direct sur `main`, sans branche | 21/12 : porte de tests avant fusion | porte appliquée |
| 19/11 : Équipe toutes les 168 h | 30/11 : Roster de moins de 24 h pour la ligue | 24 h |
| 19/11 : « Mes enchères » si une enchère est ouverte | 30/11 : « oublie Mes enchères » | jamais demandée |
| 03/12 : amélioration, puis jeune, puis revente | 04/12 : jeune, puis revente, puis amélioration | ordre du 04/12 |
| 26/11 : ne jamais ignorer un High | 21/12 : 17 ans au plus et prospective | règle du 21/12 |
| 21/12 : un non testé n'est jamais « ignoré » | 17/11 et 10/12 : hors taille ou test non rentable = « ignorer » | académie : « ne pas tester », sauf hors taille ; marché : « ignorer » |
| 10/12 : aucune ligne « Vendre » avant validation | 22/12 : vente décidée sur la rotation | ventes de rotation affichées |
| 22/12 : ne proposer aucun échange Hockey Nation | 22/12 : tout surplus nommé « échange ou sortie » | surplus nommé, aucun échange proposé |
| 22/12 : aucun filtre de rang à la draft | 22/12 : cibles jusqu'à 30 rangs après notre numéro | fenêtre de 30 rangs jusqu'au n° 28 |

## Testées en partie : ce que le code n'applique pas

La liste exacte est l'argument `partiel=` de chaque test. Les écarts de code :

- 22/12 « Je ne génère rien, moi » : la ligne Entraînement et l'alerte police écrivent encore « python -I pipelines/… ».
- 22/12 « toujours la médiane au plus » : le plafond d'un jeune est le p75.
- 21/12 Entraînement : la consigne est dans le plan, pas en première ligne.
- 22/12 point d'intersaison Hockey Nation : aucun déclencheur automatique.
- 22/12 endurance des lignes 3 et 4 : seuils « à appliquer après validation ».

## Exemple « Finances de 3 jours, un mardi »

Le test prend une capture du dimanche 05:00 lue le mardi 23:00 : pas demandée. Trois jours pleins avant un mardi tombent le samedi, avant
le traitement du dimanche 04:00 : dans ce cas la règle écrite, et le code, demandent l'export.

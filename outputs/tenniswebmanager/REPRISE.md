# Tennis Web Manager : reprendre le suivi

État au 29/12/2026 (saison 1, semaine 31). Le dépôt est public : ni nom, ni e-mail, ni messages du Discord, ni exports ici.

## 1. Pour reprendre dans une nouvelle session

Coller ceci, avec le CSV de l'export en pièce jointe :

> Lis outputs/tenniswebmanager/REPRISE.md et programme.md, puis reprends le suivi Tennis Web Manager. Voici mon export.

| Fichier | Contenu |
|---|---|
| `REPRISE.md` (ici) | contexte, demandes, état, règles, formules, erreurs corrigées |
| `fiche-AAAA-MM-JJ.md` | **à suivre** : programme de chaque semaine, écrit par `pipelines/aujourdhui_tenniswebmanager.py` |
| `etat.json` | état des joueurs, un relevé par passage, et réponse sur la moulinette |
| [programme.md](programme.md) | raisons du programme, lectures de la moulinette, requête d'export |
| [discord-2026-12-29.md](discord-2026-12-29.md) | ce que disent l'administrateur et les joueurs |
| [echanges-2026-12-28-29.md](echanges-2026-12-28-29.md) | toute la conversation, pour l'historique (contient des erreurs corrigées ensuite) |
| [retour-premier-passage-2026-12-23.md](retour-premier-passage-2026-12-23.md) | premier rapport ; voir § 9 pour ce qui n'est plus vrai |
| `simulation/` | les calculs |

## 2. Les joueurs

| | ATP | WTA |
|---|---|---|
| Nom | Rami (Maroc) | Ragnheiður (Islande) |
| Identifiant dans le jeu | 64 | 65 |

## 3. Ce qui est demandé

- Jeu simple : pas d'export tous les jours, un suivi **le lundi et le jeudi matin, après le tour de 8 h** (tâche planifiée à 8 h 23), avec des formules poussées.
- Saison 1 : plus aucun objectif.
- Saison 2 : **Rami** gagne en indoor et à **Casablanca** (Grand Prix Hassan II, S15). **Ragnheiður** gagne **Roland-Garros et Wimbledon**, les deux sont gardés, avec 10 de mise à chacun.
- Forme au maximum au début d'un Grand Chelem. Repos seulement quand la forme arrive vers 70. La forme peut descendre : le but est un très gros mental.
- Aide aux pronostics et profils types d'adversaires ; les bots à part.
- **Ne pas se servir des styles ni des mises des autres joueurs** (règle du 23/12).
- **Ne pas lire Supabase** : l'utilisateur lance les requêtes et joint les CSV.
- Ne pas modifier le script de collecte. Réponses en français, courtes et simples.

## 4. État des joueurs (fiches du 23/12, dernières capturées)

| | Rami | Ragnheiður |
|---|---|---|
| Forme / usure | 89,6 / 14 | 89,9 / 18 |
| Mental courant / max | 107 / 109,6 | 110,1 / 111,7 |
| Énergie | 70 | 67 |
| Service / Retour | 24 / 24 | 24 / 0 |
| Coup droit-revers / Effet | 61 / 61 | 43 / 0 |
| Volée / Déplacement | 0 / 24 | 0 / 56 |
| Puissance / Résistance | 0 / 0 | 0 / 58 |
| XP à répartir | 10 (en Puissance) | 10 (en Retour) |
| Sang froid / Dernier carré | 7 / 6 | 6 / 6 |
| Premiers tours / Coupeur de têtes | 3 / 2 | 3 / 3 |
| Indoor / Adversité / Rivalité | 0 / 0 / 0 | 0 / 0 / 0 |
| Classement Live | 46e, 1150 pts (30e : 1530) | 79e-80e, 902 pts (30e : 1475) |

Au 23/12, du coaching mental était programmé des S30 à S34 pour les deux, et Rami était inscrit à Umag (S30). Ce qui a été fait depuis n'est pas connu : le prochain export le dira.

## 5. Questions ouvertes

| Question | Pourquoi ça compte | Comment répondre |
|---|---|---|
| **Moulinette** : combien de points en saison 2 ? | décide la fin de saison 1 et l'ordre des XP | demander à l'administrateur (texte dans [programme.md](programme.md)) |
| La forme revient-elle à 100 à l'intersaison ? | repos ou non en S47 | même message |
| Règles de la saison 2, surtout l'emplacement des rabots de mental | un rabot après Roland-Garros change le plan de Ragnheiður | suivre le Discord |
| Coaching : point **et** déplacement, ou l'un des deux ? | Indoor de Rami | voir ci-dessous |
| Barème des pronostics | optimiser les pronostics | capture de « Barème des points » |
| Coupe Davis / BJK Cup (dès la saison 2) | semaines, surface, capitaine (candidature en pré-saison et semaine 0) | pas encore dans le plan |

Coaching : la règle dit « +1 point, et possibilité d'en déplacer 1 », et le journal des deux joueurs crédite **1 point et 1 déplacement** à chaque coaching du 30/11 au 17/12. Mais le 23/12 l'utilisateur disait « l'un ou l'autre », et un déplacement non fait avait disparu. Tranché par l'utilisateur (23/12, redit le 31/12) : l'un ou l'autre, pas les deux ; on pose le point.

## 6. Règles utiles

### Niveau et match

- 8 compétences, poids **Dur / Terre / Herbe** : Service 2/1/2, Retour 2/1/2, Coup droit-revers 2/2/1, Effet 1/2/2, Volée 1/1/2, Déplacement 1/2/1, Puissance 2/1/1, Résistance 1/2/1.
- Niveau = Σ poids × compétence + Forme + Énergie + Automatismes + dispositions. Sur les points importants (balles de break, de set, de match, tie-break), le mental remplace la forme (« la technique puis le mental »).
- 1 point d'énergie **misé** vaut 5. Plafond : 10 en Grand Chelem, Masters 1000 et Finals ; 5 en 500 et 250.
- Table écart → chances : 0 : 50 %, 25 : 54 %, 50 : 56,5 %, 100 : 59 %, 200 : 61,5 %, 300 : 64 %, puis +2,5 par 100, plafond 95 %.
- 2 sets gagnants (3 en Grand Chelem hommes). Tie-break à 7, ou 10 au 5e set.

### Chaque semaine

| Action | Effet |
|---|---|
| Repos | forme à 103 − usure/10 (100 au plus), mental courant au maximum, soigne tout |
| Entraînement général | 8 XP |
| Entraînement de surface | 0 XP, +15 d'automatismes |
| Coaching mental | 0 XP, +1 disposition ou 1 déplacement, pas les deux |
| Tournoi | XP, mental, classement ; coûte forme, 1 énergie, usure |
| Rien de programmé | 4 XP répartis d'office |

### Styles

| Style | Niveau | Forme par jeu | Mental max par point important | Automatismes par match |
|---|---|---|---|---|
| En avant | +20 | 0,12 | 0,10 | 3 |
| Sprinter | +20 / +13 / +6 / −1 / −8 par set | 0,10 | 0,10 | 3 |
| Marathonien | 0 / +7 / +14 / +21 / +28  ; l'adversaire perd 50 % de forme en plus | 0,10 | 0,10 | 3 |
| Prudence | −20 | 0,08 | 0,10 | 3 |
| Repérage | −15 | 0,10 | 0,10 | 6 |
| Mental d'acier | points importants : technique + 80 % du mental | 0,10 | 0,15 | 3 |
| Aucun | 0 | 0,10 | 0,10 | 3 |

Un style joué à l'événement précédent (tournoi ou Coupe Davis) est interdit au suivant. Il se choisit la semaine d'avant ; sur 2 semaines, il peut changer jusqu'aux huitièmes.

### Dispositions

Bonus par rang 0 à 10 : 0, 5, 10, 15, 20, 25, 29, 33, 36, 38, 40. 10 au plus par disposition, **30 au plus sur les 7** ; au-delà, points perdus.
Adversité (3e match et plus contre le même adversaire dans la saison), Coupeur de têtes (non tête de série contre tête de série), Dernier carré (demie, finale), Premiers tours (2 premiers tours, 3 sur 2 semaines), Sang froid (set décisif), Indoor, Rivalité (12e match et plus en carrière).

### Forme, santé, mental, automatismes

- Forme : −0,10 par jeu ; usure +1 par match, remise à 0 chaque saison.
- Risque par jeu : (80 − forme) ‰ sous 80, +10 ‰ à énergie 0. Fatigué −50, Diminué −100, et −1 point d'une compétence à chaque dégradation. Sous 60, une dégradation blesse directement. Blessé : seul le coaching reste possible.
- Mental : +0,1 par point important. Les 2/3 au-dessus de 100 sautent après Miami, Wimbledon et l'US Open. Le courant baisse à chaque match (GC 1,5 / 2,5 / 4 / 6 ; M1000 et Finals 1 / 1,5 / 2 / 3 ; 500 0,5 / 1 / 1,5 / 2 ; 250 0,5 / 1 / 1 / 1,5) et remonte au repos.
- Automatismes : +3 par match, 30 au plus, −5 par semaine sur les surfaces non jouées.
- Érosion par semaine : partie entière (compétence / 25). Jusqu'à 24, rien ne s'use.

### XP, inscriptions, classement

| Sortie au tour | 5 tours | 6 tours | 7 tours (2 semaines) |
|---|---|---|---|
| 1 et 2 | 10 | 10 | 10 |
| 3 | 10 | 11 | 11 |
| 4 | 9 | 10 | 10 |
| 5 | 9 | 9 | 10 |
| 6 et plus | — | 9 | 9 |

Sur 2 semaines : +7 si on atteint la 2e ; sinon la 2e semaine est libre (un entraînement : +8).
Inscriptions 5 semaines avant, tableau figé 1 semaine avant. 18 meilleurs résultats comptent en ATP, 16 en WTA (17 avec les Finals). Top 30 Live en fin de saison : Grands Chelems et certains Masters 1000 obligatoires la saison suivante (dès la saison 2).

### Intersaison

- Usure et automatismes à 0, mental max à 100, **énergie gardée** (la page des règles dit aussi, plus haut, « le compteur repart de zéro » : à confirmer), moulinette sur les compétences.
- Moulinette : `((XP total − 200) / 2,5) + 120` (page des règles lue le 29/12), à redistribuer dans les compétences remplies, sans dépasser leur valeur de fin de saison.
- Dispositions, selon l'année de carrière : +3 (années 1 à 3), +2 (4-5), −2 (6-7), −3 (8-9), 0 ensuite.

## 7. Formules mesurées

- Niveau affiché : vérifié au dixième sur les deux fiches, sur les 3 surfaces (23/12).
- Approximation d'un match : `P ≈ 1 / (1 + 10^(−écart/80))`.
- Écart effectif = niveau + 5 × mise + bonus de style + dispositions − malus de condition.
- Gain de mental max par match ≈ 0,1 × 0,76 × nombre de jeux.
- Sur 250 matchs de Wimbledon (hors abandons), le niveau le plus haut gagne 85 % des matchs.

Deux modèles de match collent aux 736 sets de Wimbledon :

| Victoire du mieux classé, selon l'écart | 0-25 | 25-50 | 50-100 | 100-150 | 150+ |
|---|---|---|---|---|---|
| Observé | 59 % | 79 % | 88 % | 95 % | 100 % |
| A. Jeu en 4 points, `table(0,40 × écart) + 0,06` au service (utilisé) | 59 % | 77 % | 89 % | 96 % | 99 % |
| B. Table telle quelle, serveur 1 tirage gagnant, relanceur 2 (analyse d'un joueur) | 64 % | 83 % | 91 % | 95 % | 98 % |

A a deux réglages calés (échelle 0,40 entre 0,35 et 0,45 ; service 0,07 entre 0,03 et 0,08). B n'en a aucun, son meilleur calage retombe sur 1 et 0, et il colle presque aussi bien. B est donc sans doute proche du vrai moteur ; la simulation utilise encore l'approximation tirée de A. Différence pratique : avec 10 à 50 d'écart, B donne le favori un peu plus fort.

## 8. Choix retenus et raisons

- **Rami, indoor** : peu de joueurs le viseront, et Indoor 8 après l'intersaison (+36) : 2 coachings après le 28/12, sans déplacement (31/12) (simulation du 29/12).
- **Casablanca** : 250 sur terre en S15, mise 5 (le maximum).
- **Ragnheiður, Roland-Garros puis Wimbledon** : XP en Effet d'abord (poids 2 sur terre et herbe). Plusieurs joueurs doutent que le doublé reste possible.
- **Repos vers 70** et pas avant : chaque repos évité fait un entraînement ou un tournoi de plus.
- **Mental** : jouer beaucoup et perdre n'est pas grave ; Prudence sur les premiers tours économise la forme.
- **Énergie** : rien misé d'ici la fin de la saison 1, mise maximale sur chaque objectif en saison 2.

## 9. Ce qui a été dit puis corrigé

| Dit | Vrai |
|---|---|
| L'énergie repart à 0 à l'intersaison (règles fournies, rapport du 23/12) | elle est **gardée** (29/12) |
| L'énergie de départ est 40 | 50 (les deux avaient aussi misé 10 à Roland-Garros) |
| Finir la saison à 199 points évite de perdre | **incertain**, voir la moulinette |
| Moulinette + 100 (jusqu'au 29/12) | **+ 120** (page des règles) |
| Pas de total maximum de dispositions | **30** (page des règles) |
| Coaching : point ou déplacement (23/12) | règle et journal : les deux ; voir § 5 |
| Se reposer entre 71 et 92 de forme (12 repos) | vers 70 (7 repos pour Rami, 5 pour Ragnheiður) |
| Dépenser l'énergie dans des tournois en fin de saison 1 | retiré |
| Styles et mises des finalistes (rapport du 23/12) | à ne pas utiliser |

## 10. Suivi, pronostics, profils

- Routine et requête SQL : fin de [programme.md](programme.md).
- Pronostics : pour chaque tour, `P_r(i) = P_{r−1}(i) × Σ_j P_{r−1}(j) × P(i bat j)`, puis le plus probable de chaque section. Détail et rejeu sur Wimbledon : [rapport du 23/12](retour-premier-passage-2026-12-23.md), § 4.
- Profils d'adversaires : même section. Pas encore appliqués à des adversaires précis.

## 11. Calculs

Python 3, sans paquet à installer, depuis `outputs/tenniswebmanager/simulation/` :

| Commande | Ce qu'elle fait |
|---|---|
| `python -I simulation_saison2.py --chances` | redonne les tableaux de saison 2 et la chance de titre par objectif |
| `python -I moteur.py` | moteur de match exact (modèle A) et ses contrôles |
| `python -I calib.py <export.csv>` | calage du modèle A sur les scores |
| `python -I calib_jeu.py <export.csv>` | comparaison des modèles A et B (environ 2 min) |
| `python -I dispo.py <export.csv>` | quelle disposition augmente le plus la chance de titre |

`load.py` lit un export en retirant tout de suite les styles et les mises des autres joueurs. Les exports CSV ne vont jamais dans le dépôt.

## 12. Ce qui n'est pas dans le dépôt

- Les exports CSV (Supabase) et les messages du Discord (données d'autres joueurs).
- Le texte complet des règles : page des règles du site (il refuse la lecture automatique).
- Les données brutes restent dans la base de l'utilisateur : `bronze.raw_pages` et `bronze.discord_messages`, jeu `tenniswebmanager`.

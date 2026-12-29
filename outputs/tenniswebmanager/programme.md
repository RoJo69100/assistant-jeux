# Tennis Web Manager : programme (fin de saison 1 et saison 2)

Mis à jour le 29/12/2026. Pour reprendre le suivi : [REPRISE.md](REPRISE.md).

**Depuis le 29/12, le programme à suivre est la fiche du jour** (`fiche-AAAA-MM-JJ.md`, toutes les semaines), écrite par `python -I pipelines/aujourdhui_tenniswebmanager.py`. Ce fichier garde les raisons et la requête d'export.

## À faire avant jeudi 31/12 à 8 h

1. **Placer les points du coaching en cours**, avant jeudi 8 h : **Rami** +1 Indoor (si un déplacement est proposé, 1 point de Coupeur de têtes vers Indoor) ; **Ragnheiður** +1 Dernier carré.
2. **Programmer le tour du 31/12** : Rami coaching mental, Ragnheiður entraînement général (8 XP en Effet).
3. Jeudi après 8 h : export (voir « Suivi »).

## La moulinette

Page des règles, lue le 29/12 : `((XP total de fin de saison − 200) / 2,5) + 120`, appliquée à tous (décision du 29/12). Chaque XP gagné en garde 0,4. Dispositions : 10 au plus chacune, **30 au plus en tout**.

## Fin de la saison 1

Simulations du 29/12 (`simulation/coaching_saison2.py` pour Rami, `coaching_ou_xp.py` pour Ragnheiður).

| Joueur | Tours | Action |
|---|---|---|
| Rami | S32 et S33 | coaching, +1 Indoor, et 1 point de Coupeur de têtes vers Indoor tant qu'il en reste |
| Rami | S34 à S46 | entraînement : Puissance 24, Résistance 24, Volée 24, puis Service et Retour vers 49 |
| Ragnheiður | S32 à S42 | entraînement : Effet 24, Volée 24, Retour 24, Puissance 24, puis Effet vers 49 |
| Ragnheiður | S43 à S46 | coaching, +1 Coupeur de têtes (entraînement si elle doit finir tête de série) |
| les deux | S47 | repos ; entraînement si la forme revient à 100 toute seule |
| les deux | intersaison (3 points) | Rami : Indoor (8). Ragnheiður : Coupeur de têtes (10) |

### Dans tous les cas

- **Ne rien miser d'ici la S48.** L'énergie est gardée d'une saison à l'autre (texte des règles cité sur Discord le 27/12). Ils démarreront vers 90 (Rami) et 87 (Ragnheiður).
- Dates des tours : S32 31/12, S33 04/01, S34 07/01, S35 11/01, S36 14/01, S37 18/01, S38 21/01, S39 25/01, S40 28/01, S41 01/02, S42 04/02, S43 08/02, S44 11/02, S45 15/02, S46 18/02, S47 22/02, S48 25/02, pré-saison 01/03, S0 04/03, S1 de la saison 2 le 08/03.

## Saison 2 : objectifs

**Saison 2 fixée le 29/12** : Rami démarre à **142** points, Ragnheiður à **127**. Chances calculées avec des adversaires rabotés comme eux.

| Joueur | Cible | Mise | Chances |
|---|---|---|---|
| Rami | Rotterdam S6 | 5 | 73 % |
| Rami | Marseille S7 | 5 | 82 % |
| Rami | Casablanca (Grand Prix Hassan II) S15 | 5 | 61 % |
| Rami | US Open S36 | 10 | 24 % |
| Rami | Bruxelles S43 / Stockholm S46 | 5 / 5 | 85 % / 80 % |
| Rami | Paris S45 | 10 | 64 % |
| Rami | ATP Finals S48 (si qualifié) | 10 | 50 % |
| Ragnheiður | Roland-Garros S22 | 10 | 28 % |
| Ragnheiður | Wimbledon S27 | 10 | 27 % |
| Ragnheiður | US Open S36 (en plus) | 10 | 30 % |
| Ragnheiður | WTA Finals S47 (si qualifiée) | 10 | 18 % |

Répartition prévue à l'intersaison :

| Joueur | Service | Retour | CD/Revers | Effet | Volée | Déplacement | Puissance | Résistance |
|---|---|---|---|---|---|---|---|---|
| Rami | 24 | 24 | 24 | 24 | 22 | 0 | 24 | 0 |
| Ragnheiður | 24 | 24 | 24 | 24 | 24 | 7 | 0 | 0 |

Ces chiffres viennent d'une simulation avec un niveau d'adversaires **supposé** : ne pas les lire au point près.

## Saison 2 : comment lire les tableaux

- **Forme, mental max, énergie** : valeurs attendues au départ de la semaine. Les vraies seront dans l'export.
- **Inscription** : elle ouvre 5 semaines avant le tournoi.
- **Style « A puis B »** : A sur les premiers tours, B sur les tours difficiles.
- **Tournoi sur 2 semaines** : si sorti avant les huitièmes, la 2e semaine devient un entraînement.
- **★** : objectif.
- Les tableaux partent de 142 (Rami) et 127 (Ragnheiður) points. Le calendrier, les repos, la forme, le mental et l'énergie n'en dépendent pas dans la simulation.

## Saison 2 : Rami

7 repos, 15 entraînements, 17 tournois. Indoor 6.
XP : Puissance, puis Service, Retour, CD/Revers (jusqu'à 49).

| S | Date | Inscription / action | Style | Mise | Forme | Mental max | Énergie |
|---|---|---|---|---|---|---|---|
| 1 | 08/03 | entraînement |  |  | 100 | 100 | 90 |
| 2 | 11/03 | entraînement |  |  | 100 | 100 | 90 |
| 3 | 15/03 | entraînement |  |  | 100 | 100 | 90 |
| 4 | 18/03 | entraînement |  |  | 100 | 100 | 90 |
| 5 | 22/03 | entraînement |  |  | 100 | 100 | 95 |
| 6 | 25/03 | **Rotterdam 500** ★ | Prudence puis En avant | 5 | 100 | 100 | 95 |
| 7 | 29/03 | **Marseille 250** ★ | Mental d'acier puis Sprinter | 5 | 90 | 107 | 89 |
| 8 | 01/04 | entraînement |  |  | 80 | 117 | 83 |
| 9 | 05/04 | entraînement |  |  | 80 | 117 | 88 |
| 10-11 | 08/04 | Indian Wells | Prudence | 0 | 80 | 117 | 88 |
| 12-13 | 15/04 | Miami | Mental d'acier | 0 | 72 | 124 | 87 |
| 14 | 22/04 | **repos** |  |  | 66 | 111 | 91 |
| 15 | 26/04 | **Grand Prix Hassan II (Casablanca) 250** ★ | Prudence puis En avant | 5 | 100 | 111 | 91 |
| 16 | 29/04 | entraînement |  |  | 90 | 118 | 85 |
| 17-18 | 03/05 | Madrid | Mental d'acier | 0 | 90 | 118 | 90 |
| 19-20 | 10/05 | Rome | Prudence | 0 | 79 | 131 | 89 |
| 21 | 17/05 | **repos** |  |  | 71 | 139 | 93 |
| 22-23 | 20/05 | Roland-Garros | Mental d'acier | 0 | 100 | 139 | 93 |
| 24 | 27/05 | entraînement |  |  | 81 | 160 | 92 |
| 25 | 31/05 | entraînement |  |  | 81 | 160 | 97 |
| 26 | 03/06 | entraînement |  |  | 81 | 160 | 97 |
| 27-28 | 07/06 | Wimbledon | Prudence | 0 | 81 | 160 | 97 |
| 29 | 14/06 | **repos** |  |  | 69 | 124 | 100 |
| 30 | 17/06 | entraînement |  |  | 99 | 124 | 100 |
| 31-32 | 21/06 | Canada | Mental d'acier | 0 | 99 | 124 | 100 |
| 33-34 | 28/06 | Cincinnati | Prudence | 0 | 87 | 137 | 100 |
| 35 | 05/07 | **repos** |  |  | 79 | 145 | 99 |
| 36-37 | 08/07 | **US Open** ★ | Mental d'acier puis En avant | 10 | 98 | 145 | 99 |
| 38 | 15/07 | entraînement |  |  | 76 | 121 | 93 |
| 39 | 19/07 | entraînement |  |  | 76 | 121 | 93 |
| 40 | 22/07 | Pékin 500 | Prudence | 0 | 76 | 121 | 93 |
| 41 | 26/07 | entraînement |  |  | 71 | 127 | 97 |
| 42 | 29/07 | **repos** |  |  | 71 | 127 | 97 |
| 43 | 02/08 | **Bruxelles 250** ★ | Mental d'acier puis En avant | 5 | 97 | 127 | 97 |
| 44 | 05/08 | **repos** |  |  | 85 | 136 | 91 |
| 45 | 09/08 | **Paris Masters** ★ | Prudence puis Sprinter | 10 | 96 | 136 | 96 |
| 46 | 12/08 | **Stockholm 250** ★ | Mental d'acier puis En avant | 5 | 86 | 145 | 85 |
| 47 | 16/08 | **repos** |  |  | 74 | 154 | 79 |
| 48 | 19/08 | **ATP Finals (si qualifié)** ★ | Prudence puis Sprinter | 10 | 95 | 154 | 79 |

## Saison 2 : Ragnheiður

5 repos, 15 entraînements, 17 tournois. XP jusqu'à Roland-Garros : Effet, puis Déplacement, Service, Résistance. Après : Service, Retour, Volée.

| S | Date | Inscription / action | Style | Mise | Forme | Mental max | Énergie |
|---|---|---|---|---|---|---|---|
| 1 | 08/03 | entraînement |  |  | 100 | 100 | 87 |
| 2 | 11/03 | entraînement |  |  | 100 | 100 | 87 |
| 3 | 15/03 | entraînement |  |  | 100 | 100 | 87 |
| 4 | 18/03 | entraînement |  |  | 100 | 100 | 87 |
| 5 | 22/03 | entraînement |  |  | 100 | 100 | 92 |
| 6 | 25/03 | entraînement |  |  | 100 | 100 | 92 |
| 7 | 29/03 | Doha 1000 | Mental d'acier | 0 | 100 | 100 | 92 |
| 8 | 01/04 | entraînement |  |  | 90 | 111 | 91 |
| 9 | 05/04 | entraînement |  |  | 90 | 111 | 96 |
| 10-11 | 08/04 | Indian Wells | Prudence | 0 | 90 | 111 | 96 |
| 12-13 | 15/04 | Miami | Mental d'acier | 0 | 81 | 120 | 95 |
| 14 | 22/04 | **repos** |  |  | 71 | 111 | 99 |
| 15 | 26/04 | Charleston 500 | Prudence | 0 | 100 | 111 | 99 |
| 16 | 29/04 | entraînement |  |  | 94 | 117 | 98 |
| 17-18 | 03/05 | Madrid | Mental d'acier | 0 | 94 | 117 | 100 |
| 19-20 | 10/05 | Rome | Prudence | 0 | 82 | 130 | 99 |
| 21 | 17/05 | **repos** |  |  | 74 | 138 | 100 |
| 22-23 | 20/05 | **Roland-Garros** ★ | Mental d'acier puis En avant | 10 | 100 | 138 | 100 |
| 24 | 27/05 | Queen's 500 | Prudence | 0 | 86 | 149 | 89 |
| 25 | 31/05 | Berlin 500 | Mental d'acier | 0 | 80 | 156 | 93 |
| 26 | 03/06 | **repos** |  |  | 72 | 165 | 92 |
| 27-28 | 07/06 | **Wimbledon** ★ | Prudence puis En avant | 10 | 99 | 165 | 92 |
| 29 | 14/06 | entraînement |  |  | 87 | 125 | 86 |
| 30 | 17/06 | entraînement |  |  | 87 | 125 | 86 |
| 31-32 | 21/06 | Canada | Mental d'acier | 0 | 87 | 125 | 86 |
| 33-34 | 28/06 | Cincinnati | Prudence | 0 | 75 | 138 | 90 |
| 35 | 05/07 | **repos** |  |  | 69 | 144 | 89 |
| 36-37 | 08/07 | **US Open** ★ | Mental d'acier puis En avant | 10 | 97 | 144 | 89 |
| 38 | 15/07 | entraînement |  |  | 83 | 119 | 83 |
| 39 | 19/07 | entraînement |  |  | 83 | 119 | 83 |
| 40-41 | 22/07 | Pékin | Prudence | 0 | 83 | 119 | 83 |
| 42 | 29/07 | Wuhan 1000 | Mental d'acier | 0 | 75 | 127 | 87 |
| 43 | 02/08 | **repos** |  |  | 68 | 136 | 86 |
| 44 | 05/08 | Tokyo 500 | Prudence | 0 | 96 | 136 | 86 |
| 45 | 09/08 | entraînement |  |  | 89 | 142 | 90 |
| 46 | 12/08 | entraînement |  |  | 89 | 142 | 90 |
| 47 | 16/08 | **WTA Finals (si qualifiée)** ★ | Mental d'acier puis En avant | 10 | 89 | 142 | 90 |


## Règles à garder en tête

- Il doit toujours rester au moins 1 d'énergie après la mise et le coût du tournoi (à 0 : +1 % de risque de blessure par jeu).
- L'énergie est plafonnée à 100 et gardée d'une saison à l'autre. Au-dessus de 95, miser sur le tournoi **avant** la prochaine semaine 4, 8, 12… : sinon les +5 sont perdus (le gain passe avant le retrait de la mise).
- **Repos seulement quand la forme arrive vers 70** (tournoi sans étoile : sous 70, repos à la place). Sous 60 : blessure directe possible.
- Après une alerte kiné : repos à la première semaine sans objectif.
- Exception : le repos de Rami en S44 ne rend qu'environ 11 de forme, mais il protège Paris et Stockholm.
- Un style joué à un tournoi ne peut pas être repris au tournoi suivant.
- Un joueur dans le top 30 en fin de saison doit jouer les Grands Chelems (dont l'Open d'Australie, S3).
- Les dates de la saison 2 sont approximatives (S1 supposée au 08/03/2027).

## Suivi : deux fois par semaine

Les tours changent le lundi et le jeudi à 8 h. Le point se fait juste après : tâche planifiée le **lundi et le jeudi à 8 h 23** (demande du 29/12), export à ce moment-là.

1. Dans le jeu, script actif : ouvrir les deux fiches, le journal, le calendrier et les tournois inscrits.
2. Dans Supabase (SQL Editor), lancer la requête puis télécharger le CSV :

```sql
select captured_at, page_type, source, source_url, payload
from bronze.raw_pages
where game = 'tenniswebmanager' and captured_at > now() - interval '5 days'
order by captured_at
limit 10000;
```

3. Joindre le CSV à Claude. Réponse attendue : les choix des deux joueurs pour le tour.

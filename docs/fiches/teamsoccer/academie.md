# Team Soccer — fiche Académie et Haute Performance

Lue par l'agent `academie` après `commun.md`. Case E9 de la checklist Team Soccer.

## Skills à lire
- `.claude/skills/teamsoccer-entrainement/SKILL.md` (§ Académie des jeunes, § Centre de Haute Performance)
- `.claude/skills/teamsoccer-joueurs/SKILL.md` (talents, compétences clés par poste)

## Règles propres au jeu
1. 16 jeunes par club, 10 compétences cachées ; **1 révélation par jour** [U:2026-11-04] (3 avant), remise à zéro 01:00 UTC [P:Académie]. Un jeune complet = 10 jours.
2. Révéler d'abord les 4 compétences de poste (Gardien, Défense, Conduite, Finition) pour repérer vite un bon jeune (déduction, pas une règle du jeu).
   **Finir un jeune avant d'en commencer un autre** (u 30/12) : d'abord celui à qui il manque le moins de compétences ; chaque jeune à 10/10 monte ou part. Le 30/12 le plan avait proposé Adrien Leroy (0/10) parce qu'il écartait tout jeune dont la compétence du poste était sous celle du titulaire le plus faible, même à 9/10.
   **Endurance basse (étude du 30/12, « que si endurance pourrie on les vire ??? »)** : à 30 ou moins, le jeu ne laisse entraîner que l'Endurance, et débloque au-dessus de 30 [annonce 108, 2026-09-26]. Elle se remonte : **pas un motif de vente ni de départ**. On la règle à l'entraînement jusqu'à plus de 30. Vitesse de remontée pas encore mesurée chez nous (barème BETA : quelques points par semaine) : à lire sur Celeste Mehta (23 le 30/12) après le vendredi.
3. Jeune complet : monter (effectif ≤ 24), vendre ou libérer. Aucune compétence > 75 à la création ; le niveau de l'académie monte avec le nombre de jeunes complétés.
4. Talent (7 %, Magique 3 %) visible seulement après la montée.
5. **Haute Performance** : paiements hebdomadaires de 0, 10, 25 ou 50 TSC, 3 compétences au choix ; **50 TSC minimum** pour recevoir le jeune, sinon aucun remboursement : le recruteur continue la saison suivante avec les TSC déjà payés ; un joueur HPC toutes les deux saisons (dès la saison 4) ; compétences > 60, 70 à 100 selon les paiements, promotion à la semaine 9 [manuel du jeu « Manual HPC », exporté le 30/12 ; remplace le forum du 10/10]. Le jeu ne publie aucune table TSC → niveau ; la page affiche « Palier actuel : 50-80 » à 60 et à 75 TSC (interprétation : palier suivant au-delà de 80, non vérifiée). Les TSC sont ceux du **compte**, partagés entre les deux clubs. **Décision du 30/12 : on vise le jeune du centre** (« ça donne un très bon joueur, donc on doit vraiment le faire »), chez Donkey ; chaque versement garde son accord. Page lue le 30/12 : total visé 150 TSC (le maximum avec les 83 du compte : 50 lundi 04/01 puis 25 le 11/01), dans `outputs/teamsoccer/hpc-bareme.json`.

## Données
- `gold.ts_academy` : par jeune `revealed_count`, `avg_revealed`, `best_revealed`, `hidden_skills`, et par club `team_reveals_left_today`.
- `silver.ts_youth_players` (compétences révélées dans `revealed_skills` ; les valeurs des compétences non révélées sont dans l'API mais **ne doivent pas être utilisées** : le jeu ne les montre pas), `silver.ts_youth_academies`.
- `gold.ts_hpc_status` : `total_tsc`, `account_tsc`, `tsc_needed`, `can_complete`, `mondays_left`, `week_options`.

## Livrable
1. La révélation du jour pour chaque club (jeune et compétence).
2. Jeunes complets : monter, vendre ou libérer, avec la place disponible dans l'effectif.
3. HPC : état et options, sans décider à la place de l'utilisateur.

## Constat au 2026-10-19 [Obs SQL]
- 45 TSC sur le compte, 0 investi : un seul des deux clubs peut viser le joueur HPC, et il manque 5 TSC pour atteindre 50.

# Suivi des fiches sur les matchs officiels — conception (26/12/2026, approuvée par l'utilisateur : « Coder la ligne »)

## Pourquoi
L'utilisateur, le 26/12 : « on a aucune piste d'amélioration », « je pensais qu'on était proche de la vérité ». Le plan compare déjà les
réglages joués à la fiche, mais sur 24 h : rien ne dit, match après match, si suivre la fiche va avec de meilleurs résultats.

## Ce que montre l'essai sur les 10 derniers officiels (02/12 → 25/12, lecture seule)
| Groupe | Matchs | Bilan | Marge moyenne |
|---|---|---|---|
| Fiche suivie (au moins 80 % des réglages) | Póvoa +7, Naked Spartans −9, Gelrode +12, Águias −21, Žirmūnai +8 | 3 V 2 D | −0,6 |
| Fiche peu suivie (8 réglages sur 28) | Landis Club −14 | 0 V 1 D | −14 |
| Sans fiche | BC KIT +31, Astur Hoops +21, Granada +33, Wrzos +14 | 4 V 0 D | +24,8 |

- Par rapport au match aller contre le même club : +3,2 points avec fiche suivie (5 matchs), +21,8 sans fiche (4 matchs).
- Les 3 matchs avec un joueur à plus de 36 min sont tous sans fiche et tous gagnés (+31, +21, +14).
- Trop peu de matchs pour conclure ; domicile, forme et force du moment non contrôlés. Mais rien ne montre que les fiches aident.
- Fiche absente : exports manquants ou trop vieux signalés avant BC KIT (plan du 06/12), Astur Hoops (11/12) et Wrzos (18/12) ;
  Granada : plan du 13/12 resté à « à générer ».

## Approches
1. **Une ligne dans le plan de 10:40 (choisie par l'utilisateur le 26/12)** : vue chaque jour, rien à saisir ; peu de détail.
2. Une page le lundi, match par match : meilleure pour les tendances, une fois par semaine. Écartée.

## Ce qui s'affiche
Sous « Match du jour », ou seule en tête s'il n'y a pas de match :

    10 officiels depuis le 02/12 : fiche suivie 5 (3 V 2 D, −0,6) · peu suivie 1 (0 V 1 D, −14) · sans fiche 4 (4 V 0 D, +24,8)
    · plus de 36 min 3 (3 V 0 D, +22) — trop peu pour conclure

## Règles (choix de Claude, à corriger)
- Officiels = ligue et coupe ; les amicaux sont des tests, exclus.
- Suivie = au moins 80 % des réglages égaux (focus offensif, rôle, tir, agressivité) chez les joueurs entrés en jeu et prévus à la fiche.
- Fiche lue = la plus récente à la date du match, avec la lecture existante (`etat_jour.lire_fiche`).
- Page du match absente : groupe « inconnu », jamais compté comme suivi.
- « trop peu pour conclure » tant qu'un des deux groupes « suivie » et « sans fiche » a moins de 10 matchs.
- Fenêtre : tous les officiels depuis le 02/12 (10 à ce jour), pas les 10 derniers : sur 10 matchs glissants, le seuil ne serait
  jamais atteint.
- Aucun conseil n'est tiré de la ligne ; elle compte, elle n'explique pas.

## Construction
- `pipelines/suivi_fiches.py`, appelé par `pipelines/plan_court.py`, un test hors base écrit avant le code.
- Requête lue à part du lot commun (une requête en échec dans ce lot supprime le plan) : « non calculé », le plan sort quand même.
- Règle de l'utilisateur ajoutée dans `docs/regles-utilisateur.md`. Ni export, ni agent, ni migration.

## Hors périmètre
Pourquoi les fiches feraient moins bien (étude à part) ; générer la fiche malgré des exports trop vieux ; Hockey Nation.

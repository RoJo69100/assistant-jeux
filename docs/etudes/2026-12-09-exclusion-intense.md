# Règle d'exclusion de l'Intense — mesure du 09/12/2026

Règle mesurée (L-043, consigne du 03/12) : un adversaire joué dans moins de 2 de ses 3 derniers matchs officiels est écarté de l'Intense.
Erreur : un joueur écarté qui joue ensuite au moins 24 min contre nous et prend au moins 15 % des tirs de son équipe (cas Cichy, 05/12).
Calcul : `python -I pipelines/etudes/exclusion_intense_basketvibe.py` (lecture seule, une semaine de lignes par requête) ; tests :
`pipelines/test_exclusion_intense_basketvibe.py`. Effectif d'un adversaire = ses lignes dans notre match (0 min comprises), à la place
de l'aperçu d'avant-match, absent de la base pour les matchs anciens.

## Résultat (base du 09/12, nos 16 matchs de ligue v4)

```
- Nos matchs de ligue v4 mesurés : 16.
- Écartés par la règle (joués dans moins de 2 des 3 derniers matchs) : 9 sur 74 (12,2 %) ont ensuite joué ≥ 24 min et pris ≥ 15 % des tirs de leur équipe contre nous.
- Parmi les écartés qui auraient eu une part de tirs connue (≥ 3 matchs avant le nôtre) : 4 sur 14 (28,6 %).
  - 04/11 Eindhoven Wizards : Herman Huisman (0 des 1 derniers) → 36 min, 28,4 % des tirs
  - 09/11 Naked Spartans : Jaime Delgado (0 des 3 derniers) → 24 min, 15,5 % des tirs
  - 16/11 Astur Hoops : César Boada (1 des 3 derniers) → 36 min, 18,2 % des tirs
  - 25/11 Žirmūnai : Aurimas Kavaliauskas (1 des 3 derniers, candidat) → 36 min, 17,3 % des tirs
  - 28/11 Chara legends : Benjamín Moreno (1 des 3 derniers, candidat) → 48 min, 22,0 % des tirs
  - 28/11 Chara legends : Edmundo Navarro (0 des 3 derniers) → 48 min, 23,0 % des tirs
  - 05/12 Naked Spartans : Eustachy Cichy (0 des 3 derniers) → 36 min, 24,1 % des tirs
  - 07/12 BC KIT : Leonid Koval (1 des 3 derniers, candidat) → 48 min, 16,8 % des tirs
  - 07/12 BC KIT : Maksym Dudko (1 des 3 derniers, candidat) → 48 min, 15,8 % des tirs
- Seuil d'ajustement : 25 % (sur les candidats : la règle ne change la cible que pour eux) → dépassé.
- Seuils comparés sur les 113 candidats-matchs (écarté à tort : ≥ 24 min et ≥ 15 % ; gardé à tort : 0 min) :
  - joué dans au moins 2 des 3 derniers : 14 écartés dont 4 à tort ; 99 gardés dont 15 à tort ; total 19
  - joué dans au moins 1 des 3 derniers : 4 écartés dont 0 à tort ; 109 gardés dont 19 à tort ; total 19
  - joué dans au moins 0 des 3 derniers : 0 écartés dont 0 à tort ; 113 gardés dont 22 à tort ; total 22
- Proposition (non appliquée, à valider) : seuil « au moins 2 des 3 derniers » (identique à la règle : aucun seuil ne fait moins d'erreurs).
```

## Lecture
- Taux sur tous les écartés : 12,2 % (74), sous les 25 %. Sur les seuls candidats (part de tirs connue, les seuls dont la règle change
  la cible) : 28,6 % (14), au-dessus.
- Aucun seuil ne fait moins d'erreurs : « au moins 1 des 3 » supprime les 4 écartés à tort mais garde 4 joueurs de plus qui ne jouent
  pas (19 contre 19). Règle gardée ; à remesurer quand l'échantillon aura grandi.
- Cichy (05/12) n'est pas un candidat : jamais entré en jeu pour Naked Spartans avant notre match, sa part de tirs était inconnue.
  La règle d'exclusion n'y change rien : c'est la règle « part inconnue = pas d'Intense » qui l'a laissé de côté.
- Limite : les erreurs comptent tous les candidats, pas seulement le plus gros volume (la cible réelle de l'Intense) ; un échantillon
  restreint à la cible serait trop petit (16 matchs).

# Tactique BasketVibe mesurée — conception (22/12/2026, à valider par l'utilisateur)

## Pourquoi
L'utilisateur trouve les curseurs irréguliers, la compo aveugle à la défense adverse, et veut savoir après chaque match si le réglage
a fait ce qu'on attendait. Mesures : `docs/etudes/2026-12-22-curseurs-et-defense.md`.

## Approches
1. **Mesurer au joueur (proposée)** : chaque match donne environ 8 joueurs à nous et 8 adversaires, comparés à eux-mêmes.
2. Mesurer au match (méthode actuelle E1, E5) : environ 352 amicaux pour l'agressivité, plus de 1 000 pour la zone. Trop lent.
3. Garder les seuils et ajouter des cas à la main : ne dit jamais si c'est juste. Écartée.

## Lot 1 — Curseurs (ligue et coupe)
Seuils fixés par Claude à partir de l'étude, à valider.
- **Tir** : écart de points par tir (3 pts − 2 pts) des 60 derniers jours : ≤ −0,15 → 1 ; de −0,15 à +0,10 → 2 ; au-dessus → 3.
  Moins de 40 tirs à 3 : règle actuelle sur les compétences. Jamais 4 ou 5 sans écart prouvé.
- **Rôle** : points par tir, classés entre les joueurs alignés : deux meilleurs → 5 et 4 ; milieu → 3 ; plus faibles → 2 ;
  meneur meilleur passeur → 1. Les rebondeurs peu adroits tirent donc moins (demande de l'utilisateur).
- **Off. focus, Agressivité** : règles actuelles.

## Lot 2 — Contrer leur défense (ligue et coupe)
- Leurs réglages ne sont sur aucune page : ils se déduisent (indice de neutralisation existant).
- Toujours : au moins deux des quatre meilleurs marqueurs sur le terrain à chaque quart.
- Indice « neutralise plus que la ligue » : le marqueur visé passe à Rôle 3 et focus 3 (leurre), le deuxième marqueur prend le 5.

## Lot 3 — Défense (ligue et coupe)
- Perimeter si la part de tirs à 3 de l'adversaire dépasse 40 % (53 % aujourd'hui) ; Rim si elle est sous 10 % (29 % aujourd'hui) ;
  sinon Middle.
- Intense sur le plus gros tireur : inchangé (−6,3 pts/36 mesurés).

## Lot 4 — Prévision et verdict
- Chaque fiche écrit ses prévisions chiffrées avec intervalle : tirs et part à 3 de nos joueurs réglés, points du joueur en Intense,
  réussite à 2 et à 3 des adversaires par zone.
- Le rapport d'après-match les juge une par une : dans l'intervalle, au-dessus, en dessous. Le plan du jour affiche le total par réglage.
- L'étude est relancée chaque lundi ; un seuil ne change qu'avec l'accord de l'utilisateur.

## Lot 5 — Vente
Règle du 22/12 : 10 places (2 par poste) ; celui qui reste dehors est à vendre ; un 16-18 ans à talent estimé 8 ou plus est gardé ;
9 joueurs disponibles au moins ; aucune vente sans accord écrit.

## Hors périmètre
Compo des amicaux (validée telle quelle), achats, lecture des réglages adverses.

## Ce qui prouverait que c'est faux
Après 10 matchs de ligue ou de coupe : moins de 80 % des prévisions dans leur intervalle, ou points par tir de l'équipe en baisse.

## Ordre
Lots 1 et 3 (seuils), puis 4, 2, 5. Un commit et un test par lot.

# Tennis Web Manager : premier passage (23/12/2026)

Sources : règles fournies ; export du 18/12 (semaine 28, saison 1) : 2 fiches, calendrier ATP, Wimbledon ATP et WTA (252 matchs). Nous sommes en S29 (rythme lundi/jeudi). **Ton état a pu changer depuis le 18/12.**

## 1. À faire avant jeudi 8 h

| Prio | Qui | Action |
|---|---|---|
| 1 | ATP | S'inscrire au Masters du Canada (S31) s'il ne l'est pas : le tableau se fige à la S30 |
| 1 | WTA | Même chose pour le 1000 de la S31 (calendrier WTA non capturé : à vérifier) |
| 1 | ATP | Umag (S30) : style **En avant** (Sprinter si En avant a servi au tournoi précédent), mise d'énergie 0 |
| 2 | ATP | XP disponible : Résistance jusqu'à 24, puis Puissance 24, puis Déplacement et Résistance vers 49 (voir § 8) |
| 2 | WTA | XP disponible : Effet jusqu'à 24, puis Retour 24, Puissance 24, puis Effet et CD/Revers vers 49 (voir § 8) |
| 1 | WTA | S30 : garder le coaching mental programmé, point sur Dernier carré |
| 2 | les deux | Disposition : toujours ajouter, ne pas déplacer (voir § 6) |

## 2. Ce qui était faux dans l'ancien plan

| Conseil suivi | Verdict |
|---|---|
| Marathonien pour la joueuse | Faux. En 2 sets gagnants, En avant (+20/+20/+20) fait mieux que Marathonien (0/+7/+14) : 63 % contre 55 % à niveau égal |
| Monter CD/Effet ou Déplacement/Résistance au-delà de 24 en laissant des cases à 0 | Faux. Jusqu'à 24, l'XP ne s'érode pas |
| Jouer peu pour se préserver | Faux. Un tournoi donne 9 à 11 XP contre 8 à l'entraînement ; risque de blessure nul si forme ≥ 80 et énergie ≥ 1 |
| Dernier carré 5 et Sang froid 5 | Juste pour gagner des titres (voir 3.7) |
| Dates des baisses de mental (Miami, Wimbledon, US Open) | Juste |

Ta question « tout à 23, juste sous le seuil ? » : oui sur le fond. Le seuil est 24.

## 3. Formules

### 3.1 Niveau (vérifié au dixième sur tes deux fiches, 3 surfaces)
```
N           = Σ poids × compétence + Forme + Énergie + Automatismes
N_important = Σ poids × compétence + Mental courant + Énergie + Automatismes
```
Une énergie de 66 vaut donc +66 de niveau, comme 33 XP sur une compétence de poids 2.

### 3.2 Point et match (calé sur 252 matchs)
```
P(point serveur)    = table(0,40 × écart) + 0,06
P(point relanceur)  = table(0,40 × écart) − 0,06
```
- La table des règles appliquée telle quelle (sans le 0,40) colle beaucoup moins aux scores.
- L'avantage serveur n'est pas dans les règles. Entre joueurs proches : 22 % de sets en 7-6, contre 12 % attendus sans lui.
- Forme courte : `P(victoire) ≈ 1 / (1 + 10^(−Δ/75))`

| Écart Δ | 0 | 10 | 25 | 50 | 100 | 150 |
|---|---|---|---|---|---|---|
| Victoire | 50 % | 58 % | 68 % | 82 % | 96 % | 99 % |

```
Δ effectif = niveau affiché + 5 × mise + bonus de style du set + dispositions − malus de condition
```
Le « niveau » des tableaux n'inclut pas la mise : chaque point misé pèse environ 5 (mise sans effet : rejetée par les scores).

### 3.3 XP et érosion
```
perte hebdo d'une compétence x = partie entière (x / 25)
valeur tenable au sommet du palier k = 24 × (k+1), coût k XP/semaine
total tenable avec I XP/semaine = 192 + 24 × I
```
Ordre optimal (optimisation exacte, semaines 29 à 48) :
1. Remplir toutes les cases jusqu'à 24.
2. Compléter les paliers déjà payés (49, 74).
3. N'ouvrir un palier que sur un poids 2 des surfaces à venir.
4. Monter les plafonds d'intersaison seulement en S47-48.

La terre s'arrête après la S30 côté ATP ; ensuite tout est sur dur (Service, Retour, CD, Puissance = poids 2). L'Effet peut s'éroder.

Gain moyen face à l'ancien plan (S30 à S48, 10 XP/semaine, sans contrainte de plafonds d'intersaison) : **+54 de niveau (ATP), +103 (WTA)**. Garder des plafonds à 49 pour la saison 2 en réduit une partie.

### 3.4 Forme
```
coût d'un match ≈ 2,4 (2 sets gagnants) ou 4 (3 sets gagnants) ; × 1,2 avec En avant
risque par jeu = (80 − forme) ‰ + 10 ‰ si énergie = 0
après repos = min(100 ; 103 − usure/10)
```

### 3.5 Mental
```
gain de maximum par match (simulation) ≈ +2,1 à +2,6 (2 sets gagnants) ; +3,3 à +4,3 (3 sets)
après Miami, Wimbledon, US Open : M' = 100 + (M − 100)/3
courant = maximum au dernier repos − usure des matchs joués depuis
```
- Le mental courant ne remonte que par un repos : **repos la semaine avant l'objectif** (S35 pour l'US Open).
- Maximum estimé après Wimbledon : ATP 122,6 → 107,5 ; WTA 131,7 → 110,6.
- +10 de mental ≈ +2 points de victoire ; +10 de niveau ≈ +7.
- Mental d'acier : −20 % du mental sur les points importants, +50 % de gain. À utiliser quand Δ ≥ 100 (coût < 1 point face à Aucun, 2 à 3 points face à En avant).

**Roland-Garros** (sortie ATP en 32e) : le modèle ne confirme pas que le mental seul l'explique (20 de moins ≈ −4 points en 3 sets gagnants). Il me faut le match. Réserve : la règle « la technique puis le mental » pourrait peser plus que ce que je modélise.

### 3.6 Styles (victoire à niveau égal)

| Style | 2 sets gagnants | 3 sets gagnants |
|---|---|---|
| En avant | 63 % | 66 % |
| Sprinter | 59 % | 55 % |
| Marathonien | 55 % | 62 % |
| Aucun | 50 % | 50 % |
| Repérage | 40 % | 38 % |
| Prudence | 37 % | 34 % |

Alternance : En avant ↔ Sprinter (2 sets) ; En avant ↔ Marathonien (Grand Chelem masculin).

### 3.7 Dispositions
```
P(titre) = Π_tours P(victoire | Δ_tour + bonus actifs à ce tour)
set décisif : P = s² + 2s(1−s) × s(Δ + bonus Sang froid)
```
- Objectif = le titre, pas le bonus moyen par match. Les premiers tours sont les plus nombreux mais les plus faciles.
- Ordre : **Dernier carré jusqu'à 10, puis Sang froid jusqu'à 8**, Premiers tours en dernier. Dernier carré est le meilleur point suivant dans les 6 scénarios (favori, prétendant, niveau actuel × 250/500, tournoi en 2 semaines), pour les deux joueurs.
- 7 points, profil prétendant (Δ de +80 à −20), 250/500 ATP : titre 35 % → 43 % (Dernier carré puis Sang froid), contre 37,5 % avec tout sur Premiers tours.
- Hypothèses non vérifiées : force des adversaires à chaque tour, modèle en 2 sets gagnants.

*Corrigé le 23/12 : la version précédente (« Premiers tours 10 ») maximisait le bonus moyen par match.*

### 3.8 Énergie
- Miser m : +5m sur le tournoi, −m sur tous les matchs suivants.
- Miser si `4 × matchs attendus du tournoi > matchs restants après`.
- Tout est perdu à l'intersaison : remplir à rebours depuis la S48 (10 sur Masters et Grands Chelems, 5 sur 250/500).
- Ne jamais tomber à 0 en cours de saison.

### 3.9 Intersaison (à confirmer, gros enjeu)
```
budget saison 2 = 0,4 × total de compétences + 20   (lecture littérale)
```
Totaux au 18/12 : ATP 198, WTA 186. Pris au pied de la lettre, 200 donne 100 points : il y a une marche. Les règles disent aussi « en dessous d'un certain total, rien ne change » sans donner ce total. Si le seuil est 200, finir entre 200 et 447 donnerait moins que finir à 199. **Demander à l'admin ou regarder la fenêtre d'intersaison.**

## 4. Pronostics

Méthode : probabilité d'atteindre chaque tour par récurrence sur le tableau, puis le plus probable de chaque section.
```
P_r(i) = P_{r−1}(i) × Σ_j P_{r−1}(j) × P(i bat j)     (j dans la moitié opposée)
```
Rejeu sur Wimbledon, avec le niveau seul (rejeu sur les matchs qui ont servi au calage : à revalider sur le prochain tournoi) :

| Bons choix | 8es | Quarts | Demies |
|---|---|---|---|
| ATP, méthode | 11/16 | 6/8 | 2/4 |
| ATP, toi | 11/16 | 6/8 | 2/4 |
| WTA, méthode | 11/16 | 7/8 | 0/4 |
| WTA, toi | 7/16 | 3/8 | 2/4 |

### Archétypes (bots à part)

| Archétype | Repère | Correction de niveau |
|---|---|---|
| Passif | ni style ni mise | 0 |
| Flambeur | mise d'énergie | +5 par point |
| Attaquant | En avant | +20 |
| Sprinter | Sprinter | +20 / +13 / +6 |
| Diesel | Marathonien | 0 / +7 / +14 / +21 / +28 |
| Frein | Prudence ou Repérage | −20 / −15 |
| Gros volume | beaucoup de matchs | +écart de mental sur points importants (environ ¼ du poids) |
| Usé | badge Kiné | −50 à −100 |

Le spécialiste de surface est déjà dans le niveau affiché. Le classement de chaque adversaire dans un archétype viendra de son historique. Je ne sais pas si la mise et le style des autres sont visibles avant la clôture.

## 5. Ce que je ne sais pas

- Seuil de la moulinette.
- Calcul exact des points importants (« technique puis mental »).
- Ordre entre attribution d'XP et érosion (supposé : XP puis érosion).
- Forme plafonnée à 100 ou 103.
- Barème des pronostics (non capturé).
- Calendrier WTA ; poids du double.

## 6. Cap choisi le 23/12 : préparer la saison 2

**Correction du 23/12** : un coaching mental donne +1 point de disposition **ou** 1 déplacement, pas les deux (utilisateur ; fiches du 18/12 et du 23/12 : le point ajouté a consommé le déplacement). Toujours ajouter.

| Point Dernier carré | 7e | 8e | 9e | 10e |
|---|---|---|---|---|
| Niveau gagné en demie et finale | +4 | +3 | +2 | +2 |

- Cible : Dernier carré 10 (3 points libres à l'intersaison + 1 coaching), puis Sang froid 8 (voir 3.7).
- Un tournoi (~10 XP) vaut plus qu'un coaching : +20 de niveau sur dur (poids 2) tout de suite, et +4 points de budget en saison 2 si la moulinette reprend 0,4 par XP.
- **Inconnu décisif** : le seuil de la moulinette. Si la formule s'applique telle quelle à partir de 200, il faut finir à 199 et le coaching redevient le bon choix. À demander à l'admin.
- XP : ordre au § 1. Une compétence à 0 en S48 ne recevra rien en saison 2, et chaque compétence y est plafonnée à sa valeur de fin de saison.

## 7. Exports utiles (pas tous les jours)

1. Fiches des deux joueurs (état réel).
2. Le match de Roland-Garros.
3. Pronostics avec « Barème des points » déplié.
4. Tableau d'Umag.

## 8. Programme si l'objectif est Roland-Garros saison 2 (optimisé le 23/12)

Calcul : calendrier de la saison 1, budget de départ 150, 2,6 matchs par tournoi (3,6 sur 2 semaines). Recherche locale du meilleur calendrier à nombre de tournois imposé. **Les points de classement ne sont pas modélisés.**

| Tournois avant RG | 2 | 4 | 6 | 8 | 10 | 12 | 14 |
|---|---|---|---|---|---|---|---|
| Niveau à RG | 636 | 641 | 638 | 635 | 621 | 597 | 546 |
| Mental courant | 110 | 127 | 126 | 132 | 141 | 148 | 147 |
| Forme | 84 | 93 | 74 | 84 | 93 | 93 | 61 |

**Retenu : 8 tournois** (6 points de moins que l'optimum, deux fois plus de points de classement que 4).

| Semaines | Action |
|---|---|
| S1 à S5 (dont AO) | Entraînement général |
| S6, S7, S8 | Tournois |
| S9 | Repos |
| Indian Wells | Entraînement général |
| Miami | Tournoi |
| S14 | Entraînement général |
| Monte-Carlo / Charleston, S16 | Tournois |
| Madrid | Repos puis entraînement |
| Rome, S21 | Tournois |
| RG | En avant, mise 10 |

**Mental** : +0,1 par point important, soit environ +2,5 par match en 2 sets gagnants et +4 en 3 sets gagnants ; les 2/3 au-dessus de 100 sautent après Miami ; le courant baisse de 0,5 à 1,5 par match et remonte au repos. Il pèse 1/4 d'un point de niveau.

**XP** : les 8 compétences à 24 (aucune érosion), puis CD/Revers, Effet, Déplacement, Résistance à 49, une par une. Cet ordre donne 26 points de niveau de plus que « les 4 compétences terre à 49 d'abord ».

### Styles, fatigue, automatismes (ajout du 23/12)

Un tournoi de 5 tours, à niveau égal :

| Style | Victoire | Titre | Matchs | Forme perdue | Mental max | Automatismes |
|---|---|---|---|---|---|---|
| En avant | 63 % | 9,9 % | 2,4 | 6,9 | +6,0 | +7 |
| Sprinter | 59 % | 7,1 % | 2,3 | 5,4 | +5,6 | +7 |
| Aucun | 50 % | 3,1 % | 1,9 | 4,6 | +4,8 | +6 |
| Mental d'acier | 46 % | 2,0 % | 1,8 | 4,3 | +6,7 | +5 |
| Repérage | 40 % | 1,0 % | 1,7 | 3,9 | +4,1 | +10 |
| Prudence | 37 % | 0,7 % | 1,6 | 3,0 | +3,9 | +5 |

- En avant / Sprinter en alternance. Mental d'acier seulement en net favori (écart >= 100). Prudence seulement pour un tournoi joué pour les XP.
- Automatismes à RG : 24 avec le plan à 8 tournois ; monter à 30 coûte un entraînement de 8 XP (627 au lieu de 635).
- Modélisé : forme, usure, risque de blessure (en espérance), remises à zéro du mental. Non modélisé : état fatigué ou diminué en cours de match, points de classement.

### Si le mental pèse plus que prévu (ajout du 23/12)

Le poids du mental sur les points importants n'est pas chiffré par les règles. Niveau à RG (et mental courant) selon ce poids, avec Mental d'acier à tous les tournois sans perte de matchs (vrai seulement en net favori) :

| Poids d'un point de mental | 4 | 8 | 10 | 12 | 14 tournois |
|---|---|---|---|---|---|
| 0,25 (hypothèse initiale) | 644 (141) | 640 (151) | 626 (163) | 607 (170) | 557 (175) |
| 1 | 750 (141) | 755 (154) | 748 (163) | 734 (170) | 688 (175) |

**Version « mental maximal » (10 tournois)** : S2 (si énergie >= 1), S6, S7, S9, Indian Wells, Miami, Monte-Carlo, S16, Madrid, S21 ; repos en S8, S14 et au début de Rome. À départager avec l'export du match de Roland-Garros.

**Correction** : le tableau ci-dessus applique Mental d'acier partout, ce que les règles interdisent (pas le même style deux événements de suite, Coupe Davis comprise). En alternant : mental 152 au lieu de 163, niveau 623 (poids 0,25) ou 737 (poids 1).

| S2 | S6 | S7 | S9 | IW | Miami | MC | S16 | Madrid | S21 | RG |
|---|---|---|---|---|---|---|---|---|---|---|
| En avant | Acier | En avant | Acier | En avant | Acier | En avant | Acier | En avant | Acier | En avant |

Acier seulement en net favori, sinon Sprinter.

Confirmé par l'utilisateur (23/12) : deux styles utilisés dans un même tournoi sont tous les deux bloqués au suivant.

**Mise** : la simulation ne mise qu'à RG (10 points). Avec 10 tournois, l'énergie avant RG est d'environ 15 : 10 pour RG, environ 4 misables à Miami ou Madrid (+5 de niveau par point sur le tournoi, -1 ensuite). Régénération supposée aux semaines 4, 8, 12, 16, 20.

### Finalistes de Wimbledon et exports à faire (ajout du 23/12)

**Règle du 23/12 (13h04)** : ne plus utiliser les styles ni les mises des autres joueurs lus dans les données du script. Le tableau et les exports ci-dessous qui s'appuient dessus, et le terme Mental d'acier de la section suivante pour les adversaires, sont à ignorer.

| Finaliste | Niveau | Mise | Styles, du 1er tour à la finale |
|---|---|---|---|
| QUETZAL (ATP) | 598 | 10 | Marathonien x3, puis En avant / Marathonien |
| BERGSTRÖM (ATP) | 632 | 10 | Repérage x2, Marathonien x2, En avant x3 |
| NIKIZUWA (WTA) | 588 | 10 | Prudence x2, En avant x5 |
| CARPENTER (WTA) | 609 | 10 | Repérage x4, En avant x3 |

Export pris avant la finale. Un seul tournoi : tendance à confirmer (économiser la forme au début, En avant à la fin).

| Export | Quand | Sert à |
|---|---|---|
| Page Pronostics de chaque tournoi terminé (Grands Chelems et Masters sur terre d'abord) | une fois, puis à chaque tournoi | styles, mise, niveau, scores |
| Fiche des finalistes | après le tournoi | points importants gagnés, nombre de tournois, repos |
| Mes deux fiches et journaux | chaque semaine | évolution forme, mental, XP |
| Mon match de Roland-Garros | une fois | poids réel du mental |

### Deviner le mental d'un adversaire (ajout du 23/12)

```
M = 100 au début de saison
à chaque match : M += 0,1 x 0,76 x jeux du match   (0,15 si Mental d'acier)
après Miami, Wimbledon, US Open : M = 100 + (M - 100) / 3
```

- 0,76 point important par jeu : mes statistiques ATP (263 points importants, 14 matchs, 347 jeux), soit 19 par match et non 25 comme dans la simulation (gain de mental surestimé d'environ 30 %).
- Entrées : les tableaux exportés (scores et styles par tour). La fiche adverse n'est pas nécessaire.
- Test sur mon joueur ATP : 117,9 estimé contre 122,6 réel le 18/12 ; 108,0 contre 109,6 le 23/12. Un seul joueur testé.
- Mental courant (celui du match) : moins fiable, on ne voit pas qui s'est reposé.
- Roland-Garros ATP : défaite contre QUETZAL (finaliste à Wimbledon), 4-6 5-7 6-4 2-6.


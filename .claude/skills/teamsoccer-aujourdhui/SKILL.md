---
name: teamsoccer-aujourdhui
description: Team Soccer — que faire aujourd'hui : plan du jour pour les deux clubs depuis l'agenda et les alertes. Pour tout « que faire », « reprenons » ou plan du jour.
---

# Team Soccer — que faire aujourd'hui

## La commande (pas d'agent, pas de modèle)
1. **Première action, avant toute requête et tout autre outil** : `python -I pipelines/aujourdhui_teamsoccer.py` (lancer avec un délai de 150 s). **Sa sortie est la réponse, telle quelle, affichée une seule fois et en dernier** (après l'envoi sur main et la page), sans reformulation ni tableau de ton cru. Elle écrit aussi `outputs/teamsoccer/que-faire-AAAA-MM-JJ.md` et `fiche-AAAA-MM-JJ.md`.
2. Commit et pousse ces fichiers, `outputs/teamsoccer/etude-me.md` et `outputs/teamsoccer/pages/fiche.html` : sans cela le lien de la fiche ne s'ouvre pas.
- **Page à cases rouges** (u 28/12) : si la commande imprime « Page à publier », publie `pages/fiche.html` (même adresse quand elle est donnée), puis `python -I pipelines/fiche_html_teamsoccer.py --publiee <url>` et relance la commande : elle cite la page.
- La fiche porte **tout** : les actions, la composition de chaque match des 2 prochains jours (u 29/12) et de l'amical, le gymnase ; rouge (🔁) = différent de l'enregistré dans le jeu.
- Elle porte aussi (u 29/12) argent, recrutement, jeunes, règle des consignes ; gymnase dans l'ordre de l'écran ; ligue en vert, coupe en bleu, consolation en violet, amical en jaune.
- Sous le tableau : « Demain » (matchs, routines). Transferts demandés chaque jour, gymnase le jeudi, finances après le lundi.
- « exports » ou « quoi exporter » : même commande avec `--exports` (la liste seule).
- « fait » après des exports : relance la commande, à n'importe quelle heure. Une action déclarée faite va d'abord au registre (skill `deja-fait`), puis relance.
- Base injoignable ou lecture en échec : la sortie le dit et ne décide rien ; relance une fois.

## Ce que la commande applique (chaque point a son test : `pipelines/test_aujourdhui_teamsoccer.py`, `pipelines/test_teamsoccer_sql.py`)
- **Deux clubs**, toujours les deux : Chomelix Cows (18, marché masculin) et Ben Ahmed Donkey (15858, marché féminin).
- **Rendu** : forme commune à tous les jeux, lien de la fiche ; compositions et consignes dans la fiche, jamais dans la réponse.
- **Fiche** : un tableau par club, une ligne par joueur, colonnes `Ultra déf. | Défensive | Médiane | Offensive | Finition` (format validé le 2026-10-31) : toutes les cases remplies, GB « Dégager » partout, Finition « Tirer » pour tous, chaque « Passer » avec sa cible. Banc de 6 qui couvre GB, DC, MC, AC. Les places de la composition enregistrée sont gardées : seuls les changements sont dits.
- **Heures** : heure de Paris, limite de composition = coup d'envoi − 2 h ; rien au-delà de demain.
- **Exports** : seulement s'ils servent au plan du jour (effectif après un match ou l'entraînement, marché de plus de 24 h, finances une fois par semaine). La page de **chaque** match joué est demandée (u 29/12 : l'étude du moteur en a besoin), les plus récentes d'abord, 5 par jour ; jamais une page de `pages-introuvables.txt`.
- **Haute Performance** : signalée seulement quand le compte a des TSC.
- **Argent** : réserve d'une semaine de charges ; aucun achat, vente ou enchère sans accord écrit.

- **Composition déclarée saisie** (29/12) : « rien » seulement si la fiche ne demande aucun changement ; sinon la ligne dit les écarts, et demande l'export Composition quand le relevé est d'avant la déclaration.
- **Moteur de match** (u 29/12) : `pipelines/etude_me_teamsoccer.py` refait l'étude à chaque passage (`etude-me.md`). Une consigne ou une formation mesurée meilleure, et sûre, remplace la règle fixe dans la fiche ; sinon la fiche dit « pas encore mesuré : N sur M ». L'amical contre un BOT porte un test : une seule consigne changée. Bilan le dimanche (jour choisi par Claude).
- **Calendrier et questions** : `outputs/teamsoccer/agenda.txt`. « AAAA-MM-JJ texte » sort ce jour-là ; « AAAA-MM-JJ ? [mot|autre mot] question » revient chaque jour jusqu'à la réponse. La réponse de l'utilisateur va au registre avec un des mots entre crochets (ex. « Suki Ibe : gardée »).

## Choisi par Claude, à changer si l'utilisateur dit autre chose
Un achat du marché par semaine au plus 1,28 fois le prix demandé ; places de stade si remboursées en 21 matchs à domicile ou moins (l'entraîneur avec ce qui reste) ; entraîneur monté tant que l'argent libre paie le niveau suivant ; vente proposée à partir de 24 ans en surnombre ; deux défaites de suite = un milieu de plus, une seule fois par série ; Forme 65 et 78 comme paliers de l'intensité d'entraînement.

## Pas encore fait
Météo et talents non lus ; cartons : seul le marquage « 2 jaunes ».

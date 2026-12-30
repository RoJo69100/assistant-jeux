---
name: teamsoccer-aujourdhui
description: Team Soccer — que faire aujourd'hui : plan du jour pour les deux clubs depuis l'agenda et les alertes. Pour tout « que faire », « reprenons » ou plan du jour.
---

# Team Soccer — que faire aujourd'hui

## La commande (pas d'agent, pas de modèle)
1. **Première action, avant toute requête et tout autre outil** : `python -I pipelines/aujourdhui_teamsoccer.py` (lancer avec un délai de 150 s). **Sa sortie est la réponse, telle quelle, affichée une seule fois et en dernier** (après l'envoi sur main et la page), sans reformulation ni tableau de ton cru. Elle écrit aussi `outputs/teamsoccer/que-faire-AAAA-MM-JJ.md` et `fiche-AAAA-MM-JJ.md`.
2. **Page à cases rouges** : si la commande imprime « Page à publier avant de répondre », publie `outputs/teamsoccer/pages/fiche.html` à l'adresse donnée. La réponse cite déjà cette adresse : **ne relance pas la commande** (u 30/12, « très très long »).
3. Une seule ligne ensuite (sans la première partie quand rien n'était à publier) : `python -I pipelines/fiche_html_teamsoccer.py --publiee <adresse> && git add outputs/teamsoccer && git commit -m "Team Soccer : que faire du jour" && python -I pipelines/fusion_main.py`.
- **Page « Manual HPC »** : la commande imprime elle-même la page exportée (« À FAIRE AVANT DE RÉPONDRE ») : comprends le barème (combien de TSC pour quel niveau), écris `outputs/teamsoccer/hpc-bareme.json` (modèle en tête de `pipelines/manuel_hpc_teamsoccer.py`), note la règle dans `docs/fiches/teamsoccer/academie.md` et relance la commande. Page sans barème chiffré (cas du 30/12) : écris quand même le total que tu proposes (le maximum possible avec les TSC du compte), dis que le jeu ne publie pas la table ; jamais « pas lue » pour une page lue.
- **Analyses** (u 30/12 « lance les tout seuls ») : si la commande imprime « À FAIRE AVANT DE RÉPONDRE : lance l'agent analyste », lance-le sans demander (un seul agent pour tous les matchs cités), puis relance la commande ; les puces « À retenir » arrivent dans la fiche (onglet Analyses).
- La fiche porte **tout** : les actions, la composition de chaque match des 2 prochains jours (u 29/12) et de l'amical, le gymnase ; rouge (🔁) = différent de l'enregistré dans le jeu.
- Elle porte aussi une section « Club » par club (u 30/12 : stade, entraîneur, Centre de Haute Performance ; aujourd'hui, étape suivante, coût, ce qu'il manque), les jeunes, le recrutement, le test du moteur, la règle des consignes ; gymnase dans l'ordre de l'écran ; ligue en vert, coupe en bleu, consolation en violet, amical en jaune.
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
- **Haute Performance** (u 30/12, « on doit vraiment le faire ») : on vise le jeune du centre chez Donkey ; le plan dit combien de TSC verser et quel lundi, avec son accord ; sans barème lu, une phrase honnête et aucun versement.
- **Argent** (u 30/12, « le stade faut le monter, pas de réflexion ») : réserve d'une semaine de charges, puis tout au stade jusqu'au maximum, sans calcul de remboursement ; ensuite l'entraîneur ; ensuite seulement un joueur. Il manque de l'argent : la ligne nomme les joueurs en surnombre à vendre. Aucun achat, vente ou enchère sans accord écrit.
- **Registre des 45 derniers jours** : joueur vendu ou gardé, places achetées, entraîneur monté déclarés comptent tout de suite, jusqu'à l'export plus récent. Écris « Chomelix Cows : entraîneur niveau 3 », « Ben Ahmed Donkey : 2 000 places debout achetées », « Suki Ibe vendue ».
- **Jeunes** (u 30/12) : on finit un jeune avant d'en commencer un autre (celui à qui il manque le moins de compétences ; poste, puis Endurance, puis le reste) ; à 10/10 il monte ou il part. Endurance de 30 ou moins : entraînement Endurance jusqu'à plus de 30, **jamais un motif de vente** (étude du 30/12, fiche academie).
- **Saisie ou vente déclarée** (u 30/12 : « si je te dis saisie tu me crois ») : faite. Aucune vérification, aucun export redemandé pour la prouver ; une vente se vérifie au prochain export Finances de la semaine.

- **Composition déclarée saisie** (29/12) : « rien » seulement si la fiche ne demande aucun changement ; sinon la ligne dit les écarts, et demande l'export Composition quand le relevé est d'avant la déclaration.
- **Moteur de match** (u 29/12) : `pipelines/etude_me_teamsoccer.py` refait l'étude à chaque passage (`etude-me.md`). Une consigne ou une formation mesurée meilleure, et sûre, remplace la règle fixe dans la fiche ; sinon la fiche dit « pas encore mesuré : N sur M ». L'amical contre un BOT porte un test accepté le 30/12 (« Passer ou Dribbler », zone Médiane, un milieu) : une seule consigne changée, dans la section « Test du moteur » ; ne repose pas la question. Bilan le dimanche (jour choisi par Claude).
- **Calendrier et questions** : `outputs/teamsoccer/agenda.txt`. « AAAA-MM-JJ texte » sort ce jour-là ; « AAAA-MM-JJ ? [mot|autre mot] question » revient chaque jour jusqu'à la réponse. La réponse de l'utilisateur va au registre avec un des mots entre crochets (ex. « Suki Ibe : gardée »).

## Choisi par Claude, à changer si l'utilisateur dit autre chose
Un achat du marché par semaine au plus 1,28 fois le prix demandé ; places de stade achetées par 1 000 au moins (sauf pour finir le stade), le type le plus vite remboursé d'abord ; vente proposée à partir de 24 ans, hors titulaires et banc, jamais sous 18 joueurs ; un jeune complet monte s'il vaut le remplaçant le moins bon de sa zone après une saison d'entraînement (3 points par semaine, plus l'entraîneur) ; jeune = 20 ans ou moins ; deux défaites de suite = un milieu de plus, une seule fois par série ; Forme 65 et 78 comme paliers de l'intensité d'entraînement.

## Pas encore fait
Météo et talents non lus ; cartons : seul le marquage « 2 jaunes ».

---
name: sixzeroleague-aujourdhui
description: Six Zero League — que faire aujourd'hui : composition du prochain match, focus d'entraînement, marché, finances et exports depuis la base. Pour tout « que faire », « reprenons » ou plan du jour.
---

# Six Zero League — que faire aujourd'hui

## La commande (pas d'agent, pas de modèle)
1. **Première action, avant toute requête et tout autre outil** : `python -I pipelines/aujourdhui_sixzeroleague.py` (lancer avec un délai de 150 s). **Sa sortie est la réponse, telle quelle, affichée une seule fois et en dernier** (après l'envoi sur main et la page), sans reformulation ni tableau de ton cru. Elle écrit aussi `outputs/sixzeroleague/que-faire-AAAA-MM-JJ.md` et `fiche-AAAA-MM-JJ.md`.
2. Commit et pousse ces deux fichiers, `outputs/sixzeroleague/etude-me.md` et `outputs/sixzeroleague/tests-acceptes.json` : sans cela le lien de la fiche ne s'ouvre pas.
- « exports » ou « quoi exporter » : même commande avec `--exports` (la liste seule).
- « fait » après des exports : relance la commande, à n'importe quelle heure. Une action déclarée faite va d'abord au registre `outputs/sixzeroleague/fait-AAAA-MM-JJ.md` (skill `deja-fait`), puis relance.
- Base injoignable ou lecture en échec : la sortie le dit et ne décide rien ; relance une fois.

## Ce que la commande applique (chaque point a son test : `pipelines/test_aujourdhui_sixzeroleague.py`, `pipelines/test_etude_me_sixzeroleague.py`, `pipelines/test_sixzeroleague_sql.py`)
- **Rendu** : forme commune à tous les jeux, lien de la fiche ; réglages (dans l'ordre de l'écran), sept et remplaçants, focus et marché en tableaux dans la fiche.
- **Composition** : celle du prochain match est la première ligne, rappelée le jour du match et la veille même sans changement. Rôle principal ou appris ; hors poste seulement faute d'autre joueur ; à note égale on garde le joueur enregistré ; blessés et suspendus exclus, joueurs partis ignorés.
- **Calendrier** (page League) : demandé une seule fois par saison (30/12) ; redemandé seulement s'il n'y en a pas en base ou, saison finie, tous les 3 jours jusqu'au nouveau. Le score du dernier match vient de sa page de match.
- **Tactique** : formations, places de défense, direction et agressivité enregistrées sont gardées, sauf le réglage d'un test accepté.
- **Test accepté** (u 30/12 : « lancer le test, c'est bien ») : écrit dans `outputs/sixzeroleague/tests-acceptes.json` (une entrée par test, mêmes champs, la nouvelle à la fin). Déclarée saisie au registre, la case n'est plus rouge ni redemandée (u 30/12 : « juste valide le ») ; un export Équipe → Tactique plus récent qui montre l'ancienne valeur la remet en rouge ; le plan compte les matchs (« 1 match sur 10 »), rend le verdict seul au dernier et ne repose plus la question.
- **Entraînement** : un focus n'est changé que s'il ne sert pas le rôle joué (attaque hors compétences clés, gardien pour un joueur de champ, champ pour un gardien) ou s'il n'y en a pas.
- **Marché** : un achat nommé si une annonce fait au moins +2 au poste, à 28 ans au plus, dans le solde moins les dépenses d'un cycle ; une vente nommée pour un troisième au rôle qui ne couvre aucun rôle mince, seulement après contrôle des annonces de moins de 12 h au même rôle (sinon la ligne dit « pas encore décidable » et demande Transferts). Rien sans accord ; une vente déclarée au registre n'est pas reproposée pendant 7 jours.
- **Infrastructure** (toujours dite) : Arena ou Fan Shop au remboursement le plus court, 27 cycles au plus, dans l'argent disponible ; son argent passe avant un achat, sauf joueur à +5 ou plus. La fiche liste le niveau suivant de chaque installation et pourquoi il n'est pas pris.
- **Fiche et page** : onglets en haut (À faire, Matchs, Tactique, Équipe, Entraînement, Transferts, Infra, Finances, Étude, Calendrier, Exports), rendus par `pipelines/fiche_onglets.py` ; effectif et entraînement avec tous les joueurs, rouge sur les seuls changements ; publie `outputs/sixzeroleague/pages/fiche.html` quand la commande le demande, avant de répondre, puis note l'adresse ; la réponse la cite déjà, ne relance pas la commande (u 30/12).
- **Finances, académie, analyse** : sponsor à signer, solde qui passerait sous zéro, choix U18 ouvert, défaite récente chiffrée, série de 3 défaites signalée.
- **Exports** : seulement s'ils servent (Équipe → Players après un match, aussi quand un blessé est revenu depuis le dernier export, Transferts au-delà de 12 h). Pages de match : une ligne 🟧, le dernier match joué nommé en premier (même si la base n'a pas encore son score), combien il en manque, après tout ce qui a une heure limite ; elle se vide match par match (victoires comprises, forfaits exclus, page prise pendant le match redemandée).
- **Étude du moteur** (`pipelines/etude_me_sixzeroleague.py`, refaite seule à chaque passage) : écrit `outputs/sixzeroleague/etude-me.md`, rend `plan["etude"]` et le prochain test, un seul réglage à la fois. Moteurs d'avant et d'après la 0.6.8 jamais mélangés ; « sûr » seulement si l'intervalle exclut 0. En panne : une phrase, le plan sort en entier.

- **Calendrier des contrôles** : note et section de la fiche sur 7 jours (matchs, entraînement jeudi et dimanche 11:00, rapport financier dimanche 21:00, agents SZL le lundi) et date du prochain choix U18.

## Choisi par Claude, à changer si l'utilisateur dit autre chose
Étude : 8 matchs dont 4 de chaque côté, 30 tirs, effet cherché de 10 points au tir. +2 et 28 ans pour un achat ; annonces comparables à 2 points de note ; réserve d'un cycle de dépenses ; 27 cycles de remboursement et +5 pour passer devant une installation ; compétence proposée par rôle (GK Réflexes, CB Passe, LB, RB, LW, RW Tir, P Force) ; pages redemandées après 24 h (Finances), 48 h (Training), 72 h (Players, Tactique, U18) ou 7 jours (Infrastructure).

## Pas encore fait
Pas d'analyse joueur par joueur contre toute la saison ni de tactique adverse, l'étude ne compare que nos réglages (attentes A-2) ; en série de défaites la commande le dit mais ne choisit pas de nouvelle tactique (A-1) ; pas de formation de rôle ni de comparaison des infrastructures avec les autres clubs (A-8) ; l'adversaire ne change pas la composition. `gold.sz_slot_options` garde encore les joueurs partis (elle lit `silver.sz_players` sans filtrer le dernier relevé) : la commande ne la lit pas.

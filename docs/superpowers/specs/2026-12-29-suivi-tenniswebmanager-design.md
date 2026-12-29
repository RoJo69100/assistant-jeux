# Suivi Tennis Web Manager — conception et plan (29/12/2026)

Demandé par l'utilisateur en réponse à la proposition : « concois un suivi propre codé sur le modèle du reste avec les entraînements, la forme envisagée, l'énergie envisagée, les styles pour les tournois, tout ça […] je veux une fiche avec chaque semaine et le programme jusqu'à la fin de l'année ».

## Approches
1. **Un script qui calcule le tour et écrit la fiche (choisie)** : même format à chaque passage, testé.
2. Relire `programme.md` à la main à chaque passage : écartée, oublis possibles et format variable.

## Ce qui est construit
- `outputs/tenniswebmanager/etat.json` : relevés des deux joueurs (un par passage) et réponse de l'administrateur sur la moulinette.
- `pipelines/aujourdhui_tenniswebmanager.py` : tour à préparer d'après l'heure de Paris, actions, fiche de toutes les semaines (S32 à S48, intersaison, saison 2 entière) avec XP ou disposition, style, mise, forme, mental max, énergie et inscription à faire. La saison 2 vient de `simulation/simulation_saison2.py` (aucune copie du calendrier).
- Page à cases rouges (`fiche_html_tenniswebmanager.py`, rendu commun de Team Soccer) : rouge = à saisir avant la prochaine échéance.
- Skill `tenniswebmanager-aujourdhui`, tâche planifiée du lundi et du jeudi à 8 h 23.
- `simulation/coaching_ou_xp.py` : le calcul qui répond à « pourquoi Ragnheiður ne fait pas de coaching mental ».

## Choix de Claude, à corriger
- Tant que la moulinette est inconnue : Ragnheiður s'entraîne d'abord. Les 8 premiers entraînements sont dans le meilleur plan des trois lectures ; le coaching ne vient après que si la lecture B est confirmée.
- S48 : entraînement (ne rien programmer répartirait 4 XP d'office).

## Blocs du gabarit du que-faire
Exports, à faire aujourd'hui, entraînement, tactique (style), économie (énergie), analyse (prévu contre réel), à valider : construits. Composition d'amical, transferts, académie, personnel : n'existent pas dans ce jeu. Reportés : pronostics (barème inconnu), les meilleurs et failles, moteur de match, Coupe Davis.

## Reporté explicitement
- Lecture automatique du CSV : ses champs ne sont pas connus dans le dépôt ; à coder sur le premier export joint. D'ici là, la session ajoute le relevé dans `etat.json`.
- Repartir de l'état réel en cours de saison 2 : à coder avant le 08/03/2027.

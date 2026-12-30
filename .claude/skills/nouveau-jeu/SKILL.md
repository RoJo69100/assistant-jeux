---
name: nouveau-jeu
description: "Ajouter un jeu à part entière : étapes mesurées (conditions, userscript, exports, fiche, calendrier, fiche rouge, que faire). Pour « nouveau jeu », « on lance <jeu> »."
---

# Nouveau jeu

1. Toujours d'abord : `python -I pipelines/nouveau_jeu.py <slug>` — étapes faites, prochaine action, exports par domaine. La sortie est la réponse.
2. Faire la prochaine étape non cochée, dans l'ordre. Les conditions du jeu passent avant tout script.
3. Chaque règle dite par l'utilisateur : `docs/regles-utilisateur.md` et son test, dans la même session.
4. Toutes les équipes du même jeu (jeunes compris) sont traitées ensemble.
5. Pas de branche git : tout sur `main` (CLAUDE.md règle 8).
6. La fiche à cases rouges a des onglets en haut (équipes, entraînement, infrastructure…) : page rendue par `pipelines/fiche_onglets.py` (`page(texte, titre, description, menu)`), effectif et entraînement avec tous les joueurs.
7. Le userscript capture ce que l'utilisateur ouvre : lui donner la liste des pages des domaines à 0, pour chaque équipe.

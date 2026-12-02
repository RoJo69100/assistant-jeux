---
name: feedback-actions-page-lisible
description: Actions à saisir = page publiée ou tableau lisible, une ligne par joueur, cases à changer en rouge ; jamais de liste en ligne
type: feedback
scope: repo
---

Toute liste d'actions à saisir (entraînement, ordre de choix, lineup) se donne en page publiée (artifact, un tableau par équipe, une ligne par joueur, cases à changer en rouge) ou en tableau lisible ; jamais en liste en ligne séparée par « · ».

**Why:** l'utilisateur, le 02/12/2026 : « c'est horrible comment tu me montres, chaque fois que tu me montres des actions, c'est un lien vers un fichier ou un tableau ». Le même soir, j'avais comparé l'entraînement au journal au lieu du réglage réel (bronze `training-settings`.trainingOn, `coach-pick-order`).

**How to apply:** comparer d'abord à ce qui est saisi en jeu et ne marquer que ce qui change. Règle dans `docs/regles-utilisateur.md`. Voir [[feedback-plan-court]], [[feedback-hn-fiche-complete]].

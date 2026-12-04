# Prompt quotidien BasketVibe

À coller dans Claude (≤ 4 appels d'outil) :

```
Plan BasketVibe du jour. Lance `python -I pipelines/aujourdhui.py basketvibe` et recopie sa sortie telle quelle (≤ 40 lignes : exports, décisions, prochain match, lien de la fiche). Aucun texte entre les appels, 4 appels d'outil au plus, lecture seule sur la base. Ne lance aucun agent ; si une fiche manque, exécute la commande « Fiche : à générer » puis redonne le lien.
```

Usage :
1. Colle le prompt une fois par jour, après tes exports (`--detail` pour le plan complet : prix, annonces, « qui vendre »).
2. Le détail est dans `outputs/basketvibe/plan-detail-<jour>.md`, le bloc de session dans `outputs/basketvibe/session-<jour>.md`.
3. Règle d'argent : jeunes d'abord (jeune > revente > amélioration) ; seuils dans `docs/attentes/jeux/basketvibe.yaml`, section `offres`.

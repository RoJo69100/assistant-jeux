# BasketVibe — composer sur les matchs joués ou sur les compétences ? (22/12/2026)

Étude, lecture seule : `pipelines/etudes/compo_performance.py`. Marge d'un quart expliquée par la somme de l'ajustement au poste et par la
somme de l'évaluation / 36 min des cinq joueurs (leurs autres matchs), dans le même match. Association, pas cause.

```
166 quarts, 53 matchs ; 98 quarts écartés (joueur parti ou composition inconnue)
== tous : 42 matchs, écart type dans le match : ajustement 8.6, évaluation 6.2
ajustement seul | +0.214 [+0.083 ; +0.356] | R² 7.1 %
évaluation seule | +0.262 [+0.024 ; +0.549] | R² 5.5 %
les deux | +0.183 [-0.036 ; +0.440] | +0.054 [-0.326 ; +0.430] | R² 7.2 %
== ligue et coupe : 22 matchs, écart type dans le match : ajustement 7.9, évaluation 4.9
ajustement seul | +0.258 [+0.024 ; +0.529] | R² 7.4 %
évaluation seule | +0.458 [+0.017 ; +0.991] | R² 9.0 %
les deux | +0.125 [-0.156 ; +0.397] | +0.325 [-0.196 ; +1.061] | R² 9.9 %
```
Lecture : chaque mesure seule est liée à la marge. Ensemble, aucune n'est prouvée : les matchs joués n'ajoutent pas d'effet démontré aux
compétences (+0,054 [−0,326 ; +0,430]). Ils servent donc seulement à départager : poids 0,30 (0,054 / 0,183), borné à ± 2 points de fit.

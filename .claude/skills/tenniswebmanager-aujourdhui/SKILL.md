---
name: tenniswebmanager-aujourdhui
description: Tennis Web Manager — que faire du tour (lundi et jeudi 8 h) et programme de chaque semaine. Pour tout « que faire », « reprenons » ou plan.
---

# Tennis Web Manager — que faire

1. **Première action** : `python -I pipelines/aujourdhui_tenniswebmanager.py`. **Sa sortie est la réponse, telle quelle, affichée une seule fois et en dernier.** Elle écrit `que-faire-` et `fiche-AAAA-MM-JJ.md` et la page dans `outputs/tenniswebmanager/`.
2. « Page à publier » affiché : publie la page à la même adresse, note-la (`fiche_html_tenniswebmanager.py --publiee <url>`). La réponse cite déjà cette adresse : ne relance pas la commande.
3. Commit, puis `python -I pipelines/fusion_main.py`.

Tâche planifiée (lundi et jeudi 8 h 23) : session neuve à chaque passage, dépôt attaché à la tâche.

- **CSV joint** : ajoute un relevé à la fin de `etat.json` (tour en cours, date, mêmes clés), dis le prévu contre réel, relance. Ne lis jamais les styles ni les mises des autres joueurs (`simulation/load.py` les retire). Le CSV ne va jamais dans le dépôt. Lecture de Supabase : seulement quand il le demande, pour cette fois.
- **Réponse de l'administrateur sur la moulinette** : `"moulinette"` = `A`, `B` ou `C` dans `etat.json` (sens : `programme.md`), puis relance.
- **« Fait »** : une ligne dans `fait-AAAA-MM-JJ.md` avec le nom du joueur (skill `deja-fait`), puis relance.
- Règles et formules : `outputs/tenniswebmanager/REPRISE.md`.

- **Veille** : la page « simulation par style » est relue à chaque que-faire (`pipelines/veille_tenniswebmanager.py`).

Pas encore codé : lecture automatique du CSV, départ de l'état réel en cours de saison 2, pronostics, Coupe Davis.

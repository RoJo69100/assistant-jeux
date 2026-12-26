# Suivi des fiches sur les matchs officiels — plan de réalisation

**But :** une ligne du plan de 10:40 qui compte les matchs officiels selon que la fiche a été suivie, peu suivie ou absente.

**Architecture :** nouveau fichier `pipelines/suivi_fiches.py` (requête, calcul, texte) ; `aujourdhui.main` lit la requête à part, après le
contrôle des erreurs, car toute requête en échec du lot commun supprime le plan ; `plan_court.construire` place la ligne.

**Spec :** `docs/superpowers/specs/2026-12-26-suivi-fiches-design.md`. Exécution : dans la session, sans agent (« Coder la ligne », 26/12).

## Contraintes
- Officiels = ligue et coupe depuis le 02/12/2026 ; suivie = au moins 80 % des réglages égaux ; plus de 36 min = un joueur au moins.
- « trop peu pour conclure » tant que « suivie » ou « sans fiche » a moins de 10 matchs.
- Requête en échec : « suivi non calculé », le plan sort. Plan court : 40 lignes au plus, inchangé.

## Points de vigilance (chacun a son cas de test)
- Page du match absente : groupe « inconnu », ni suivi ni « plus de 36 min ».
- Fiche du match aller, sans date dans son titre : plus de 7 jours avant le match = pas de fiche.
- Joueur resté sur le banc, ou absent de la fiche : non comparé.
- Aucun match, ou rejeu d'un jour passé : aucune ligne.
- Fiche illisible : le match passe en « inconnu », le plan sort.

## Tâche 1 — calcul et texte
Fichiers : `pipelines/suivi_fiches.py`, `pipelines/test_suivi_fiches.py`.
- `SQL: str`, une ligne par joueur : fixture_id, jour, competition, opponent, my_result, margin, name, min, off, role, tir, agress.
- `classer(joueurs, fiche, jour) -> str` : `suivie`, `peu suivie`, `sans fiche` ou `inconnu`.
- `ligne(donnees, fiche_de) -> str | None` ; `charger(lire_tout, executer, donnees) -> None` remplit `donnees["suivi_officiels"]`.
- [ ] Test écrit, lancé, en échec ; code ; test vert ; commit.

## Tâche 2 — branchement
Fichiers : `pipelines/plan_court.py` (`construire`), `pipelines/aujourdhui.py` (`main`), `docs/regles-utilisateur.md`, le test.
- [ ] Test : la ligne suit « Match du jour », ou ouvre le plan sans match ; elle est avant « Exports à faire ». Rouge, puis vert.
- [ ] Vérification sur la base : la ligne réelle vaut celle de la spec (5 · 1 · 4 · 3) ; porte de tests complète ; commit ; push.

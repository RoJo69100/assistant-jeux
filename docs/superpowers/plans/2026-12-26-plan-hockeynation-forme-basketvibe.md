# Plan court Hockey Nation — forme BasketVibe (exécution)

**Goal:** `que_faire_du_jour` rend la forme de la maquette ; `--temps 2` l'affiche.
**Spec:** `docs/superpowers/specs/2026-12-26-plan-hockeynation-forme-basketvibe-design.md`
**Tech:** Python 3, tests maison `pipelines/test_*.py`. Exécution dans la session (« Construis la maquette »).

## Global Constraints
- Aucune donnée inventée : chaque ligne vient de `donnees` ; donnée absente = « vide : <cause> ».
- `forme.fautes_de(texte, "hockeynation") == []`. BasketVibe inchangé.

## Review Focus
- Aucun match, aucun écart, aucun scout : « Rien à saisir. », jamais de titre vide.
- Match de demain : la date figure dans le titre et l'heure limite.
- Salary cap absent ou négatif : ligne Finances dite dans les deux cas.

## Task 1 — rendu
- Modify `pipelines/aujourdhui_hockeynation.py` : `plan_du_jour` (blocs de saisie), `que_faire_du_jour(jour, jour_saison, urgent,
  blocs, a_faire, donnees, jeux, matchs, inconnus) -> str`, `main` (`--temps 2` imprime `res["que_faire"]`).
- Test `pipelines/test_aujourdhui_hockeynation.py` : groupe `forme_basketvibe` écrit d'abord (échec attendu), puis le code.
- Refiger `pipelines/jeu_essai/parite/hn_*.txt` si le que-faire y est.

## Task 2 — consignes
- `.claude/skills/hockeynation-aujourdhui/SKILL.md`, `docs/regles-utilisateur.md` (ligne du 26/12).
- Tâche planifiée « Hockey Nation plan du jour » : phase 2 = sortie de `--temps 2` telle quelle.

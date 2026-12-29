---
name: retro-session
description: Garder les décisions et corrections de l'utilisateur, tous les jeux : règle générale, contrôle, preuve dans le vrai plan. En début de session, à chaque correction envoyée, en fin de session, ou s'il dit « tu ne t'améliores pas » ou « juge les vieux conseils ».
---

# Garder les décisions, puis rétro

## Début de session (obligatoire, 30 secondes)
Lis `docs/regles/actives.md` et applique-les. Une règle déjà violée deux fois passe dans `CLAUDE.md`.

## À chaque décision ou correction, tous les jeux (29/12, texte voulu par l'utilisateur)
Reprends toutes ses décisions et corrections de la session. Pour chacune :
1. **Écris la règle générale**, pas seulement le cas d'aujourd'hui : quel autre écran, jour ou jeu a le même défaut ? Ses mots vont dans `docs/regles-utilisateur.md`. S'il a dit « juste aujourd'hui » : aucune règle, une ligne dans `outputs/<jeu>/fait-<jour>.md`.
2. **Dis si elle contredit ou gêne une règle déjà gardée** (cherche dans `docs/regles-utilisateur.md`) et règle les deux ensemble. Cas réel : Finances une fois par semaine (25/12) + solde négatif = aucune enchère (29/12) → un solde faux a bloqué les enchères.
3. **Ajoute un contrôle qui échoue si l'erreur revient** (`pipelines/test_regles_comportement.py`).
4. **Refais le vrai plan du jour** du jeu touché et lis dedans que c'est corrigé.

Finis par ce tableau, en mots simples ; ce qui n'est pas gardé = « non » et la raison :

| Décision | Gardée | Contrôle | Preuve dans le vrai plan |
|---|---|---|---|

Exigé par `pipelines/controle.py` (n, après un push) et `pipelines/police.py` (H5).

## Conseils
- Aucun conseil noté sans résultat attendu et date de contrôle. « Juste » = l'effet attendu est mesuré ; un réglage bien saisi ne suffit pas.
- BasketVibe : chaque passage juge les conseils dont le match est passé (`pipelines/juger_conseils_basketvibe.py`).
- « Juge les vieux conseils » : dans `outputs/basketvibe/conseils.yaml`, ceux « clos sans verdict », achats, ventes, académie et entraînement d'abord. Pour chacun, lis `critere_texte`, mesure en base, écris par `conseils_basketvibe.appliquer({id: (statut, [mesure])}, jour)` : conforme, non conforme, ou non testé si la donnée n'existe plus. Rends les comptes et ce qu'on en apprend.

## Fin de session : rétro (avant `/clear`, ou à la demande)
1. Relis ses reproches (« pourquoi », « tu redemandes », « je te l'ai déjà dit »), les corrections d'agents et les erreurs relevées.
2. Pour chaque point : ce qui s'est passé · cause racine en une phrase · règle corrective et où elle vit.
3. Écris `outputs/retro/AAAA-MM-JJ.md` (tableau, plus « ce qui a bien marché »), puis les règles nouvelles en tête de `docs/regles/actives.md` : `Quand <déclencheur> → <action vérifiable>` ; règle déjà récidivée = écris aussi le code ou la vue ; 40 lignes au plus, sans doublon.
4. Modification d'agent ou de skill de quelques lignes : tout de suite ; sinon tâche de conception.
5. Trois lignes à l'utilisateur : mal fait, corrigé, différent demain.

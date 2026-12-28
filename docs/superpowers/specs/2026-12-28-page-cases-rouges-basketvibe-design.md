# Page à cases rouges des fiches BasketVibe — conception et plan (28/12/2026, approuvés par l'utilisateur : « je valide »)

## Pourquoi
« J'aime bien ce format pour les changes » (page Sierra Nevada, faite à la main). Il saisit case par case : il veut voir seulement ce qui change.

## Ce qui est validé
- Rouge = la case diffère de la dernière page du match exportée (sauvegardée ou non), pour la ligue, la coupe et l'amical, zones comprises.
- Page générée avec chaque fiche, même aspect que Sierra Nevada. Après la saisie et un nouvel export : zéro rouge = saisie conforme.
- Aucun export du match : aucun rouge, et la page le dit.
- Lien dans le plan seulement si la page en ligne montre la fiche actuelle. La mise en ligne est faite par la session, pas par le code.

## Approches
1. **Comparer à la dernière page exportée (choisie)** : même règle partout, et sert de contrôle après la saisie.
2. Comparer au preset : écartée, la fiche d'amical n'en part pas.

## Choix de Claude, à corriger
- Un joueur absent de l'export n'a pas de réglage en rouge ; la page donne son nom.
- Le nombre annoncé compte les places de l'Écran 1, les 4 réglages de l'Écran 2 et l'Écran 3 (les quarts de l'Écran 2 répètent l'Écran 1).
- Une page jamais publiée et sans case rouge n'est pas à publier.
- Le lien publié est rangé par match (genre, adversaire, date) : une fiche refaite garde la même adresse.

## Construction (un commit)
1. `pipelines/test_fiche_html_basketvibe.py`, puis `pipelines/fiche_html_basketvibe.py` : `lire_saisie` (vues `gold.bv_saisie_*`, seule lecture
   de la base), `page` (pure), `ecrire`, `lien_page`, `publiee`, `pages_du_passage`.
2. Générateurs de ligue, coupe et amical : page écrite après la fiche ; un échec n'arrête jamais la fiche.
3. Passage quotidien : pages refaites pour chaque fiche à saisir aujourd'hui, consigne de publication, lien dans la réponse finale et le que-faire.
4. Règle du 28/12 : testée au lieu de « sans code ».

Blocs du gabarit du que-faire : seul « À saisir aujourd'hui » (Composition, Tactique) change ; tous les autres sont inchangés.

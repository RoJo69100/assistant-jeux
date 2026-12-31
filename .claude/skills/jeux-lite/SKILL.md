---
name: jeux-lite
description: Jeux lite (Hattrick, Sokker, TrophyManager, Dugout, Final Whistle, FMP, Rocking Soccer, It's a Goal, Football Legacy, TeamHB, VM-Manager, World Aces, RedZone Action, From the Pavilion, My Racing Career, Cycling Simulator) et jeux existants du registre : conseil sur une compo ou une capture depuis la fiche express, « cette semaine : … », « fiche <slug> », état de l'avancement. Pas de plan du jour (FMP a le sien : skill fmp-aujourdhui).
---

# Jeux lite

Registre : `docs/jeux-lite/registre.yaml` (slug, famille, domaines prouvés, rythme). Mode d'emploi : `docs/jeux-lite/README.md`.
Règle de l'utilisateur du 10/12 (`docs/regles-utilisateur.md`, domaine « Jeux lite ») : pas de plan du jour ; un calendrier de la
semaine et la base, pas la perfection ; la règle d'horizon « aujourd'hui » (CLAUDE.md règle 3) ne vaut pas pour ces jeux.
Les autres règles de CLAUDE.md valent (chiffres et « absent » tirés d'une requête du même tour, jamais d'achat ni de vente sans accord écrit).

## 0. Toujours d'abord : l'état mesuré
`python -I pipelines/jeux_lite.py etat` : captures, pages de règles, Discord, fiche, rythme, prochaine action. L'avancement d'un jeu
se lit là, jamais dans une déclaration. Si la demande ne peut pas être servie (pas de fiche, pas de données), répondre par la
« prochaine action » de la ligne du jeu, mot pour mot.

## (a) L'utilisateur donne un jeu lite et sa compo ou une capture
1. Lire `docs/fiches/<slug>/resume.md`. Absente : « pas de fiche pour <jeu> » + la prochaine action de l'état ; aucun conseil inventé.
2. Répondre au format « Rendu » de CLAUDE.md : un tableau priorité (🟥 URGENT / 🟧 IMPORTANT / 🟩 SUIVI) | catégorie
   (Composition · Tactique · Entraînement · Transferts · Académie/Draft · Finances · Export · Question · Analyse) | action, puis 1 à 3 lignes.
3. Chaque conseil cite sa ligne de fiche : « (fiche §2, [M] <url>) » ou « (fiche §3, [D] D#123, dit par 4 joueurs) ». Un avis de joueur
   reste un avis : « des joueurs conseillent… », jamais « la règle dit… ».
4. Ce que la fiche ne couvre pas = « inconnu » + ce qu'il faut ouvrir (page de règles, écran du jeu) ou exporter (Discord) ; aucune déduction.
5. Une capture d'écran collée n'est pas en base : la dire « observation de l'utilisateur du JJ/MM », jamais [O].

## (b) « cette semaine : … »
1. Pour chaque tâche dite : `python -I pipelines/jeux_lite.py ajouter <slug> --jour <lundi…dimanche|AAAA-MM-JJ> --heure HH:MM --quoi "…"`
   (écrit `data/manual/semaine/AAAA-Wnn.yaml`, heure de Paris ; une heure non dite = demander, jamais deviner).
2. Une tâche récurrente (« chaque mardi », « tous les jours ») va dans `rythme` du registre :
   `{jour: mardi|tous, heure: 'HH:MM', quoi: …, source: dit par l'utilisateur le JJ/MM}`.
3. Relancer `python -I pipelines/jeux_lite.py semaine` et coller la sortie telle quelle.

## (c) « fiche <slug> » : fiche express (gabarit `docs/jeux-lite/gabarit-fiche.md`)
1. Seuil, lu dans l'état : Discord ≥ 200 messages OU pages de règles ≥ 3. Sinon pas de fiche : dire quoi exporter ou ouvrir.
2. Volume avant d'écrire : `python -I pipelines/jeux_lite.py volume <slug>` (messages et auteurs par salon, pages de règles) ; afficher
   le volume qui sera lu (messages, salons, pages de règles).
3. Règles d'abord : `python -I pipelines/jeux_lite.py lire-regles <slug>` (texte des pages manuel, FAQ, guide, aide, règles). Source [M] = l'URL de la page.
4. Discord ensuite, par salon : aide, stratégie, débutants d'abord, puis annonces du développeur ; par lots
   (`python -I pipelines/jeux_lite.py lire-discord <slug> --salon "<salon>" [--avant-id N] [--limite 200]`), jamais l'historique entier.
   Source [D] = `D#<id>` + salon + date. Aucun pseudo Discord dans la fiche (dépôt public) : « dit par N joueurs », N compté par
   `python -I pipelines/jeux_lite.py auteurs <id,id,…>` (auteurs distincts).
5. Une règle du jeu n'est jamais déduite d'un avis : §1 ne prend que [M] ou [O] ; une ligne [D] en §2 porte le mot « avis ».
6. Écrire `docs/fiches/<slug>/resume.md` en copiant le gabarit, puis `python -I pipelines/jeux_lite.py verifier-fiches --jeu <slug>` :
   zéro écart avant le commit. Ce qui n'est pas trouvé va en §9 « Inconnu / à vérifier » avec `[?]` et ce qu'il faut ouvrir.

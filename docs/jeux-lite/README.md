# Jeux lite : mode d'emploi

But : une vingtaine de jeux de navigateur au niveau de base (collecte, Discord, fiche express, calendrier de la semaine), sans la
profondeur de BasketVibe ni de Hockey Nation. L'avancement se mesure en base, jamais par déclaration.
Registre : `docs/jeux-lite/registre.yaml`. Skill : `.claude/skills/jeux-lite/SKILL.md`. Code : `pipelines/jeux_lite.py`.

## Les 5 commandes
| Commande | Sert à |
|---|---|
| `python -I pipelines/jeux_lite.py etat` | une ligne par jeu : captures, pages de règles, Discord, fiche, rythme, **prochaine action** |
| `python -I pipelines/jeux_lite.py nouveau <slug> --nom "…" --famille … --domaine d1 [--domaine d2]` | ajoute un jeu : registre, userscript, build, installer.md |
| `python -I pipelines/jeux_lite.py semaine [--jeu slug] [--semaine AAAA-Wnn]` | calendrier lundi → dimanche (heure de Paris) : rythme du registre + lignes de la semaine |
| `python -I pipelines/jeux_lite.py ajouter <slug> --jour mardi --heure 20:00 --quoi "…"` | ajoute une tâche à `data/manual/semaine/AAAA-Wnn.yaml` |
| `python -I pipelines/jeux_lite.py verifier-fiches [--jeu slug]` | contrôle des fiches express : sections, sources, D#id en base, aucun pseudo |

Lecture pour une fiche (procédure du skill, étape c) : `volume <slug>`, `lire-regles <slug>`, `lire-discord <slug> --salon "…"`, `auteurs <id,…>`.
Après un domaine confirmé à la main dans le registre : `generer` (script manquant, build, installer.md). `installer` régénère `installer.md`.

## Ajouter un 21e jeu, en une commande
1. Prouve le domaine : ouvre la page d'accueil et lis son titre (ou, si le site bloque, une page web qui nomme le jeu et son domaine).
2. `python -I pipelines/jeux_lite.py nouveau monjeu --nom "Mon Jeu" --famille football --domaine monjeu.com --preuve-url https://monjeu.com/ --preuve-titre "titre lu"`
   (familles : football, basket, hockey, autres-sports-equipe, cricket, sport-individuel, equipe-courses).
3. La commande écrit le registre, `userscripts/jeux/monjeu.js` (gabarit générique), lance le build et réécrit `installer.md`, puis
   affiche les prochaines actions : installer le script, ouvrir le manuel, exporter le Discord.
4. Tests : `python -I pipelines/test_jeux_lite.py` et `python -I pipelines/test_userscripts.py` ; un commit.

## Étapes d'un jeu (ordre de la « prochaine action »)
adresse prouvée → script installé (captures) → pages de règles ouvertes → Discord exporté et importé
(`data/discord/<slug>/*.txt`, `python pipelines/import_discord.py <slug>`) → fiche express (Discord ≥ 200 messages ou ≥ 3 pages
de règles) → rythme de la semaine → conseils sur compo et captures.

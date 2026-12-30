---
name: hardwood-aujourdhui
description: Hardwood — que faire aujourd'hui : depth chart, Game Tactics, recrues, coachs et exports depuis la base. Pour tout « que faire », « reprenons » ou plan du jour.
---

# Hardwood — que faire aujourd'hui

## La commande (pas d'agent, pas de modèle)
1. **Première action, avant toute requête et tout autre outil** : `python -I pipelines/aujourdhui_hardwood.py` (lancer avec un délai de 150 s). **Sa sortie est la réponse, telle quelle, affichée une seule fois et en dernier** (après l'envoi sur main et la page), sans reformulation ni tableau de ton cru. Elle écrit aussi `outputs/hardwood/que-faire-AAAA-MM-JJ.md` et `fiche-AAAA-MM-JJ.md`.
2. Commit et pousse ces deux fichiers : sans cela le lien de la fiche ne s'ouvre pas.
- « exports » ou « quoi exporter » : même commande avec `--exports` (la liste seule).
- « fait » après des exports : relance la commande, à n'importe quelle heure. Une action déclarée faite va d'abord au registre (skill `deja-fait`), puis relance.
- Base injoignable ou lecture en échec : la sortie le dit et ne décide rien ; relance une fois.

## Ce que la commande applique (chaque point a son test : `pipelines/test_aujourdhui_hardwood.py`, `pipelines/test_hardwood_sql.py`)
- **Rendu** : forme commune à tous les jeux, lien de la fiche ; depth chart, Game Tactics et recrues en tableaux dans la fiche.
- **Depth chart** : boursiers disponibles seulement (ni walk-on, ni blessé, ni redshirt) ; le titulaire de la saison (GS) garde sa place, puis le joueur déjà saisi, puis note et plus/minus ; seuls les changements sont dits.
- **Game Tactics** : plan validé (Pace 0, o, Zone 65, Pressure 15, Extend 0, Staggered C, `outputs/hardwood/learnings.md` L-004, L-005), tableau `Réglage | Actuel | À mettre`. Il ne change que si la saison en base le condamne (plus de défaites que de victoires sur 3 matchs au moins), qu'un autre réglage fait 60 % sur 3 matchs, et que les feuilles sont complètes.
- **Exhibition** : jeunes boursiers titulaires.
- **Aucune bourse la saison prochaine** : les points sont quand même dits et vont aux HS JR et JC FR (autant de cibles que de places et que les points en payent à 7 contacts, grands d'au moins 2,02 m d'abord, 2 équipes au plus, 10 points gardés ; étalement des classes : `outputs/hardwood/plan-recrutement.md`) ; sans ces noms en base, Prospect Search est demandé, case « next year only » décochée, Class Jr puis JC Fr.
- **Recrues** : 4 lignes `Priorité | Poste (qui part) | Cible | Remplaçant 1 | Remplaçant 2`, départs d'abord, au moins un grand d'au moins 2,02 m, jamais de niveau « High », une recrue sortie de la liste disparaît. Points à dépenser et offres de bourse nommés ; pages de recrues à ouvrir quand la note manque.
- **Points de recrutement** : redonnés seulement avec une capture Recruiting d'après la dernière mise à jour du jeu et d'après les points placés au registre.
- **Coachs** : un assistant nommé seulement avant la conférence ou après la saison ; jamais le head coach.
- **Exports** (30/12) : après un match, Alerts et la page de chaque match, nommée (adversaire, date) ; Recruiting après la mise à jour du jour ; Player Development après jeudi et dimanche ; Schedule en début de saison seulement ; Roster une fois par semaine ou si Alerts ne suffit pas ; réglages quand ils sont vieux ; aucune page de walk-on.
- **Blessés** (`pipelines/alertes_hardwood.py`) : lus dans Alerts et la page du match, retirés du depth chart comme si Roster le disait ; page mal comprise = le plan le dit et redemande Roster.
- **Entraînement** (`pipelines/entrainement_hardwood.py`) : réglages à changer (une compétence clé du poste sous 13, sinon la suivante) et évolution entre deux mises à jour du coaching.

## Choisi par Claude, à changer si l'utilisateur dit autre chose
Points de recrutement répartis à parts égales sur les quatre cibles dès 10 points (urgent à 40) ; assistant remplacé à partir de +8 sur le total des six notes ; pages redemandées après 3 jours (Conference), 7 (Roster, Depth Chart, Statistics, Prospect Search, Coaches) ou 14 (Game Tactics, Game Management) ; un grand parmi les 4 lignes même sans départ.

## Pas encore fait
La vraie page Alerts n'a jamais été vue (30/12) : à la première capture, vérifier la ligne « Blessés » du plan. Un focus principal ou secondaire vu sur Player Development est signalé, pas conseillé ; les ajustements de mi-temps ne sont pas comparés ; les joueurs adverses ne sont pas analysés (leur page Statistics n'est pas demandée).

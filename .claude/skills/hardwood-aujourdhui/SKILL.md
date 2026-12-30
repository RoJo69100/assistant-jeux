---
name: hardwood-aujourdhui
description: Hardwood — que faire aujourd'hui : depth chart, Game Tactics, entraînement, recrues, coachs et exports depuis la base. Pour tout « que faire », « reprenons » ou plan du jour.
---

# Hardwood — que faire aujourd'hui

## La commande (pas d'agent, pas de modèle)
1. **Première action, avant toute requête et tout autre outil** : `python -I pipelines/aujourdhui_hardwood.py` (lancer avec un délai de 150 s). **Sa sortie est la réponse, telle quelle, affichée une seule fois et en dernier** (après l'envoi sur main et la page), sans reformulation ni tableau de ton cru. Elle écrit aussi `outputs/hardwood/que-faire-AAAA-MM-JJ.md` et `fiche-AAAA-MM-JJ.md`.
2. La sortie d'erreur dit « Page à publier : … » : publie `outputs/hardwood/pages/fiche.html` (outil Artifact, toujours la même adresse), puis `python -I pipelines/fiche_html_hardwood.py --publiee <url>`. Adresse déjà connue : la réponse la cite, ne relance pas la commande ; première publication : relance-la une fois.
3. Commit et pousse le que-faire, la fiche, la page `outputs/hardwood/page.json` et `outputs/hardwood/pronostics.json` : sans cela le lien de la fiche ne s’ouvre pas et les pronostics ne sont pas comparés.
- « exports » ou « quoi exporter » : même commande avec `--exports` (la liste seule).
- « fait » après des exports : relance la commande, à n'importe quelle heure. Une action déclarée faite va d'abord au registre (skill `deja-fait`), puis relance. Un entraînement déclaré se note avec son nom (« Entraînement : de Shooting à Post Moves ») : c'est de là que la commande sait ce qui est en place quand la page ne le montre pas.
- Base injoignable ou lecture en échec : la sortie le dit et ne décide rien ; relance une fois.

## Ce que la commande applique (chaque point a son test : `pipelines/test_aujourdhui_hardwood.py`, `pipelines/test_hardwood_sql.py`)
- **Rendu** : que-faire court (une ligne par action, jamais Transferts ni Finances, une ou deux phrases sur ce qu'on apprend) ; tout ce qui se recopie est dans la **fiche** (`pipelines/fiche_hardwood.py`), écran par écran, seules les cases à changer en rouge (🔁), l'inconnu en blanc (⬜).
- **Depth chart** : boursiers disponibles seulement (ni walk-on, ni blessé, ni redshirt) ; le titulaire de la saison (GS) garde sa place, puis le joueur déjà saisi, puis note et plus/minus ; seuls les changements sont dits.
- **Game Tactics** (`pipelines/tactique_hardwood.py`) : Game Start, un réglage par ligne, puis les ajustements de mi-temps côte à côte ; un ajustement qui ne peut jamais s'appliquer remonte devant celui qui le masque. Plan validé : Pace 0, o, Zone 65, Pressure 15, Extend 0, Staggered C (`outputs/hardwood/learnings.md` L-004, L-005). Il ne change que si la saison en base le condamne (plus de défaites que de victoires sur 3 matchs au moins), qu'un autre réglage fait 60 % sur 3 matchs, et que les feuilles sont complètes.
- **Exhibition** : jeunes boursiers titulaires.
- **Recrutement** (`pipelines/recrutement_hardwood.py`) : plan sur six saisons recalculé à chaque passage (qui part, places, combien viser et de quelle classe pour que les départs s'étalent) ; points placés en entier dès 10, aucun gardé sauf dans les cinq dernières mises à jour de la saison.
- **Aucune bourse la saison prochaine** : les points vont aux HS JR et JC FR, autant de recrues que de places, au poste de ceux qui partent, celles déjà suivies d'abord, puis USA Central, 2 équipes au plus, grands d'au moins 2,02 m, 7 points chacune dans l'ordre ; un poste sans nom fait demander Prospect Search, case « next year only » décochée, Class Jr puis JC Fr.
- **Des bourses la saison prochaine** : 4 lignes `Priorité | Poste (qui part) | Cible | Remplaçant 1 | Remplaçant 2`, départs d'abord, au moins un grand d'au moins 2,02 m, jamais de niveau « High » (sauf le tableau « combien de High par saison », demandé le 30/12), hors région avec une équipe déjà à « High » : jamais proposée, une recrue sortie de la liste disparaît. Points à dépenser et offres de bourse nommés ; pages de recrues à ouvrir quand la note manque.
- **Points de recrutement** : redonnés seulement avec une capture Recruiting d'après la dernière mise à jour du jeu et d'après les points placés au registre.
- **Coachs** : un assistant nommé seulement avant la conférence ou après la saison ; l'entraîneur principal est gardé, à revoir après la saison (le renvoyer fait chuter l'intérêt des recrues suivies).
- **Calendrier des contrôles** (fin de la fiche) : quand chaque décision est prise, ce qui est regardé, l'export demandé.
- **Exports** (30/12) : après un match, Alerts et la page de chaque match, nommée (adversaire, date) ; Recruiting après la mise à jour du jour ; Player Development après jeudi et dimanche ; Schedule en début de saison seulement ; Roster une fois par semaine ou si Alerts ne suffit pas ; réglages quand ils sont vieux ; aucune page de walk-on.
- **Blessés** (`pipelines/alertes_hardwood.py`) : lus dans Alerts et la page du match, retirés du depth chart comme si Roster le disait ; page mal comprise = le plan le dit et redemande Roster.
- **Entraînement** (`pipelines/entrainement_hardwood.py`) : UN Additional Training pour toute l'équipe, celui qui travaille ce qui manque le plus à ceux qui jouent (points sous 13, pesés par les minutes) ; gardé tant qu'un autre ne rapporte pas une fois et demie plus. Réglage actuel : la page, sinon la dernière déclaration (`outputs/hardwood/entrainement.json` ou registre). La progression des joueurs est dans la fiche.
- **Étude du moteur** (`pipelines/etude_me_hardwood.py`) : sa partie « En clair » (deux phrases, sans consigne) est reprise par le que-faire.

## Choisi par Claude, à changer si l'utilisateur dit autre chose
Avec des bourses la saison prochaine, points répartis à parts égales sur les quatre cibles ; points placés dès 10 (urgent à 40) ; assistant remplacé à partir de +8 sur le total des six notes ; pages redemandées après 3 jours (Conference), 7 (Roster, Depth Chart, Statistics, Prospect Search, Coaches) ou 14 (Game Tactics, Game Management) ; un grand parmi les 4 lignes même sans départ.

## Pas encore fait
La vraie page Alerts n'a jamais été vue (30/12) : à la première capture, vérifier la ligne « Blessés » du plan. Le 30/12, sept boursiers sur treize n'étaient pas lus sur la vraie page Player Development : la lecture est plus souple, et le détail du plan (« boursiers pas lus ») nomme ceux qui manquent encore. Le menu Additional Training n'a jamais été vu dans une capture : vérifier « En ce moment : … » dans la fiche. L'effet des ajustements de mi-temps n'est pas comparé ; les joueurs adverses ne sont pas analysés (leur page Statistics n'est pas demandée).

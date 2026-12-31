---
name: derbymanager-aujourdhui
description: Derby Manager — que faire aujourd'hui pour Queen of the South : composition, coups de pied, entraînement, contrats, marché et exports depuis la base. Pour tout « que faire », « reprenons » ou plan du jour.
---

# Derby Manager — que faire aujourd'hui

## La commande (pas d'agent, pas de modèle)
1. **Première action, avant toute requête et tout autre outil** : `python -I pipelines/aujourdhui_derbymanager.py` (lancer avec un délai de 150 s). **Sa sortie est la réponse, telle quelle, affichée une seule fois et en dernier**, sans reformulation ni tableau de ton cru. Elle écrit `outputs/derbymanager/que-faire-AAAA-MM-JJ.md` et `fiche-AAAA-MM-JJ.md`.
2. **Page à cases rouges** : si la commande imprime « Page à publier avant de répondre », publie `outputs/derbymanager/pages/fiche.html` à l'adresse donnée ; la réponse cite déjà cette adresse, ne relance pas. Première publication (« nouvelle page ») : publie, note l'adresse, relance.
3. Une seule ligne ensuite (sans la première partie quand rien n'était à publier) : `python -I pipelines/fiche_html_derbymanager.py --publiee <adresse> && git add outputs/derbymanager && git commit -m "Derby Manager : que faire du jour" && python -I pipelines/fusion_main.py`.
- « exports » ou « quoi exporter » : même commande avec `--exports`.
- « fait » après des exports : relance la commande. Une action déclarée faite va d'abord au registre (skill `deja-fait`), ex. « Queen of the South : composition saisie ».
- Base injoignable ou lecture en échec : la sortie le dit et ne décide rien ; relance une fois.

## Ce que la commande applique (tests : `pipelines/test_aujourdhui_derbymanager.py`, `pipelines/test_derbymanager_sql.py`)
- **Un seul club** : Queen of the South (547). Marmandes (307) est hors de `silver.dm_clubs` depuis le 31/12 (données gardées).
- **Composition** : les 11 cases et rôles enregistrés (sinon 5-4-1) ; blessés dehors ; sous 80 % de condition au repos (seuil du statut CON) ; puis la meilleure note au poste, côté respecté. 5 remplaçants : gardien « EMR », 21 ans et moins « DEV », sinon « AUTO ».
- **Set pieces** : penalty = finition, coup franc = précision, corner = passe + précision, capitaine = expérience.
- **Réglages** : ligne Low, passes Direct, jeu Wide, tirs From box, têtes Prioritise, seule option Counters (conseils C-001 et C-010).
- **Entraînement** : par groupe la compétence clé la plus basse (égalité : on garde) ; intensité LOW / MED / HIGH (choisi, écrit dans la fiche).
- **Contrats** : noyau prolongé (2 gardiens, 7 défenseurs, 6 milieux, 2 attaquants) ; hors noyau, proposé de laisser finir tant que l'effectif reste à 19 ; prolongation = page contrat exportée pour donner le salaire.
- **Marché** : aucun achat proposé sans Finances lues ; aucun achat, vente ou enchère sans accord écrit.
- **Matchs** : calendrier de la page d'équipe (résultat = celui du jeu) ; analyse des tirs seulement avec le rapport des matchs.

## Pas encore fait
Classement, installations, rapports de match : jamais reçus au 31/12, donc ni lus dans le plan ni analysés.

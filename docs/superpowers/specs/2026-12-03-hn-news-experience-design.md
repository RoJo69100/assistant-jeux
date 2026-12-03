# Hockey Nation — News et expérience (conception courte, approuvée le 2026-12-03)

## Intention
L'utilisateur (02/12 au soir) : « tu m'as pas demandé l'export des news, ça te permet de voir ce qui sont scoutés, les évolutions des joueurs, l'évolution aussi de l'expérience ; l'expérience n'est pas prise en compte dans nos lineups ». 03/12 : « on ne peut pas choisir les capitaines, c'est automatique ».

## Buts
1. **News** : le plan du jour demande l'export News (périmé après 24 h) et s'en sert : joueurs scoutés depuis le dernier passage retirés des cibles des scouts, compétences passées au maximum signalées à l'entraînement, gains d'expérience listés.
2. **Expérience dans la fiche tactique** : XP affichée dans la raison de chaque case de ligne ; à note égale, le plus expérimenté prend la place. La ligne « capitaine et assistants » est retirée (choix automatique du jeu).
3. **Étude** : l'agent `data-scientist` mesure si l'expérience moyenne d'une équipe pèse sur ses résultats (n, intervalle, version du moteur).

## Hors champ
Choisir le capitaine ; donner un poids chiffré à l'XP dans la composition avant l'étude ; news du monde (`world_news`).

## Approches
- **Retenue** : vue `silver.hn_club_news` (une ligne par news, dédoublonnée par id, type déduit du gabarit `content`) + règle d'export dans `core.export_rule` ; le script du plan lit la vue (une requête de plus, reste sous 10 requêtes en l'ajoutant à `divers`). Calcul en SQL, conforme à la carte du dépôt.
- Écartée : parser les news en Python dans le script : contraire à « les calculs se font en SQL » et invisible des agents.
- Écartée : colonne XP dédiée dans la fiche : casse le format à 5 colonnes contrôlé par `fiche_html_hockeynation.py` et les tests ; l'XP va dans la raison.

## Choix de Claude (contestables)
- À note égale, le joueur déjà en place garde la case avant l'XP (évite des 🔁 pour un départage) ; l'XP départage ensuite.
- Fenêtre des news du plan : depuis la veille 00:00 heure de Paris.
- Type de news inconnu → « autre », compté mais pas lu.

## Gabarit (règle 13)
Gabarit BasketVibe : blocs 0 (exports) et 1 (à faire) couverts par le bloc 1 et le temps 2 du plan Hockey Nation ; blocs 2 à 4 (compositions, transferts) : la fiche tactique, seule l'XP change ; bloc 5 (les meilleurs) et 6 (Match Engine) : l'étude du data-scientist ; bloc 7 : reporté, hors champ.

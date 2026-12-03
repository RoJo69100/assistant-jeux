# Hockey Nation — News et expérience : plan d'exécution

> Exécution native (l'utilisateur : « vas-y lance-toi », 03/12). Cases `- [ ]` à cocher.

**But :** le plan du jour lit et demande les News du club ; la fiche tactique tient compte de l'expérience ; une étude mesure le poids de l'expérience.
**Architecture :** une vue silver découpe les news (SQL), l'état des exports gagne une ligne, le script du plan lit la vue via la requête `divers` (pas de requête en plus) ; la fiche lit `xp` du roster.
**Pile :** Postgres (Supabase, migrations par le connecteur), Python 3 sans dépendance, tests maison `pipelines/test_*.py`.
**Conception :** `docs/superpowers/specs/2026-12-03-hn-news-experience-design.md`

## Contraintes globales
- Calculs en SQL ; lecture seule depuis les scripts (`pipelines/sql.py`) ; 10 requêtes et 60 s au plus pour le plan.
- Un commit par tâche ; test de régression écrit et vu en échec avant le code.
- Rendu sans identifiant interne ; actions en tableau.

## Points d'attention (tests ajoutés aux tâches)
1. Même news présente dans plusieurs exports → une seule ligne (dédoublonnage par id).
2. News sans lien `player` (coach, scout seul) → pas de plantage, joueur vide.
3. Vue `news` absente de `divers` (base ancienne, jeu d'essai du 06/11) → plan identique à aujourd'hui.
4. Joueur scouté écrit avec accents/espaces différents dans la cible → retiré quand même (comparaison normalisée, minuscule).
5. Roster sans clé `xp` → XP « inconnue », aucun départage, pas de plantage.

---

### Tâche 1 : vue `silver.hn_club_news` et export News
**Fichiers :** créer `sql/silver/057_hn_club_news.sql`, `sql/gold/093_hn_exports_news.sql`.
**Produit :** `silver.hn_club_news(news_id text, quand timestamptz, categorie text, type text, joueur text, joueur_id uuid, competence text, niveau int, scout text, coach text, contenu text)` ; `type` ∈ `xp_joueur`, `competence_plus`, `competence_max`, `coach_plus`, `coach_xp`, `scoute`, `autre`. Ligne `(15, 'News du club', '/club/:id/news', 24, 'joueurs scoutés, progressions, expérience')` dans `gold.hn_exports_state`.
- [ ] Contrôle avant : `select count(*) from silver.hn_club_news` → erreur « n'existe pas ».
- [ ] Migration : source `silver.hn_api` route `/club/:id/news`, `jsonb_array_elements(body->'data')`, `distinct on (id)` du plus récent ; liens lus par `name`.
- [ ] Contrôle après : un `count(*)` par type ; `count(distinct news_id) = count(*)` ; `scoute` ≥ 100, `xp_joueur` ≥ 30.
- [ ] Commit.

### Tâche 2 : le plan du jour lit les News
**Fichiers :** `pipelines/aujourdhui_hockeynation.py`, `pipelines/test_aujourdhui_hockeynation.py`.
**Consomme :** vue de la tâche 1 (ligne `k = 'news'` de `divers`, news depuis la veille 00:00 Paris).
**Produit :** `bloc_news(donnees) -> list[tuple[str, str, str, str]]` (quand, type en mots, joueur, détail) ; `EXPORTS_UTILES` gagne `("News du club", "news")` ; `bloc_scouts` retire les joueurs `scoute`.
- [ ] Tests (en échec d'abord) : « news : section rendue dans le temps 1 » ; « news : joueur scouté retiré des cibles » ; « news : News du club à refaire → ligne Export » ; « news : sans vue news, temps 1 sans section » (point 3) ; « news : nom normalisé » (point 4).
- [ ] Code ; `python -I pipelines/test_aujourdhui_hockeynation.py` → tout OK.
- [ ] Commit.

### Tâche 3 : l'expérience dans la fiche tactique
**Fichiers :** `pipelines/fiche_tactique_hockeynation.py`, `pipelines/test_fiche_tactique_hockeynation.py`.
**Produit :** `joueurs_de` ajoute `xp: int | None` ; `raison_ligne` écrit `XP n` (ou `XP inconnue`) ; départage dans `composer` : `(ordre_ligne, déjà en place, xp)` ; ligne « capitaine et assistants » supprimée.
- [ ] Tests (en échec d'abord) : « xp : à note égale le plus expérimenté prend la case » ; « xp : le joueur en place garde la case avant l'XP » ; « xp : la raison cite l'XP » ; « xp : plus de ligne capitaine » ; « xp : roster sans xp, pas de plantage » (point 5).
- [ ] Code ; les deux suites de tests passent.
- [ ] Commit.

### Tâche 4 : étude et documentation
- [ ] Agent `data-scientist` : l'expérience moyenne d'une équipe (joueurs de la ligue, `silver.hn_league_players.xp`) pèse-t-elle sur ses résultats ? n, intervalle, version du moteur ; étude dans `docs/etudes/`.
- [ ] Skill `hockeynation-aujourdhui` et `docs/fiches/hockeynation/resume.md` : News dans le bloc 1 et 2, XP dans la fiche, capitaine automatique.
- [ ] Commit, push, `verification-before-completion`.

## Gabarit (règle 13)
Blocs 0 et 1 → tâche 2 ; blocs 2 à 4 → tâche 3 (XP seulement) ; blocs 5 et 6 → tâche 4 (étude) ; bloc 7 → reporté (hors champ).

# Routine quotidienne BasketVibe (P1, décision D2)

Le passage quotidien vit dans une **routine planifiée Claude** (tâche planifiée, une session neuve à chaque déclenchement), pas dans GitHub Actions. L'utilisateur crée la routine lui-même ; ce fichier en donne le réglage et le prompt.

## Réglage
- Dépôt : `rojo69100/assistant-jeux`, environnement avec accès Supabase (variables `SUPABASE_*` du `.env`).
- Fréquence : chaque jour. Heure proposée : 00:01 heure de Paris, cron `CRON_TZ=Europe/Paris 1 0 * * *` (28/12, consigne de l'utilisateur ; 10:40 avant). Le passage de 00:01 ne donne QUE la liste des exports (le Marché y est toujours) ; le plan sort quand l'utilisateur répond « fait », à n'importe quelle heure, dans la même session. Le seuil de 6 h du Marché se vérifie à ce « fait ». Une seule tâche active : l'ancienne tâche de 10:40 est désactivée. L'amical de 08:00 du lendemain est préparé par ce plan, avec son test (`amical_auto: true` depuis le 22/12, ci-dessous).
- `amical_auto` (docs/attentes/jeux/basketvibe.yaml) est à vrai depuis le 22/12 : le plan génère la fiche de l'amical, son test compris ; les tests d'amical ne se mettent jamais en pause sans l'accord de l'utilisateur (28/12). À faux (18/12 au 22/12), le passage ne génère aucune fiche d'amical, n'exige ni Roster ni page d'amical, et met en pause l'étiquetage des expériences et l'étude du Match Engine ; pour une fiche d'amical à la demande, lance la commande donnée sur la ligne de l'amical dans « Matchs des 24 h » (`python -I pipelines/fiche_amical_basketvibe.py <jour> <clé>`).
- Modèle : Sonnet, effort medium (sessions d'exécution, CLAUDE.md).
- Incertitude : `passage_quotidien.py` lance chaque agent par `claude -p --agent <nom>`. Si la CLI n'est pas authentifiée dans la session de la routine, le que-faire le dit (« agent X non lancé : … ») au lieu de se taire.

## Prompt de la routine (à coller tel quel)

```
Passage quotidien BasketVibe. Un seul jeu : basketvibe. Horizon d'action = aujourd'hui (heure de Paris : python -I pipelines/heure_paris.py).
Plafond : 15 appels d'outil. Aucun texte entre les appels d'outil.

0. python -I pipelines/rafraichir_avant_aujourdhui.py --passage --attendre   (délai d'outil : 600 s)
   (demande le rafraîchissement des vues si des pages sont en attente et l'attend, 540 s au plus ; si la dernière ligne n'est
   pas « à jour : … », relance la même commande une fois ; puis passe à l'étape 1 quoi qu'il arrive)
1. python -I pipelines/passage_quotidien.py
   Si la sortie contient « EXPORTS D'ABORD » : réponse finale = ce qui suit cette ligne (titre, tableau, « Écris fait »), tel quel, puis arrête-toi et
   attends l'utilisateur ; aucun plan, aucune action. Quand il répond « fait » (ou qu'il ne fera pas un export), passe à l'étape 1 bis.
   Sinon les exports sont à jour et le plan est écrit : passe à l'étape 2.
1 bis. python -I pipelines/rafraichir_avant_aujourdhui.py --passage --repli --attendre   (délai d'outil : 600 s ; si la dernière réponse n'est
   pas « à jour : … », relance la même commande une fois), puis python -I pipelines/passage_quotidien.py --apres-exports
   (rejoue le plan, lance les agents de la table `agents` de docs/attentes/jeux/basketvibe.yaml, écrit
   outputs/basketvibe/que-faire-AAAA-MM-JJ.md, commit et push)
2. Si le code retour vaut 2 (plan non fiable) ou si « git : » n'indique pas « poussé » ni « rien à commiter » : ne relance rien,
   rapporte la sortie telle quelle.
3. Interdits : aucun achat, aucune vente, aucune enchère (règle 2) ; aucune somme au-dessus de 250 000 sans `python pipelines/dossier.py
   basketvibe achat` puis l'agent police ; ne lance aucun agent hors du script ; ne modifie aucun fichier à la main.

Réponse finale : la sortie du script après la ligne « RÉPONSE FINALE », recopiée telle quelle (30/12 : la forme commune à
tous les jeux, les fiches en liens ; jamais les compositions ni les consignes ; un agent non lancé ou git en échec y est dit).
```

30/12 : présentation épurée (une partie vide n'est plus affichée ; la ligne des agents et celle de git ne sortent dans la réponse qu'en cas d'échec).
Le prompt déjà collé reste valable tel quel.

28/12 (soir) : la sortie peut porter, avant « RÉPONSE FINALE », un bloc « AVANT LA RÉPONSE FINALE » : publier chaque page à cases rouges, puis lancer la
commande `--publiee` donnée, qui rend la ligne de lien à ajouter à la fin de la réponse. Rien à changer dans le prompt collé.

23/12 (lot 5 du rafraîchissement) : `passage_quotidien.py --apres-exports` demande et attend lui-même le rafraîchissement quand des
pages BasketVibe sont en attente (180 s au plus), au lieu de sortir en code 2 ; l'étape 1 bis reste valable telle quelle.

22/12 (règle de l'utilisateur du 21/12, « exports d'abord ») : le passage s'arrête à la liste des exports quand un export dont le plan
dépend manque (`outputs/basketvibe/exports-AAAA-MM-JJ.md`) ; l'utilisateur les fait, répond « fait » dans la même session, et le plan
sort. Sans réponse, aucun que-faire ce jour-là. Les exports 🟩 n'arrêtent jamais le passage.

28/12 : passage de 00:01 (liste seule) ; la ligne « À exporter pour le plan de demain » ne donne plus de fenêtres horaires (le plan sort à « fait ») : voir `fraicheur.ligne_exports_prochain_passage`.

18/12 (fenêtres horaires du passage de 10:40, remplacées le 28/12) : le plan court porte, avant « Détail : » et dans les 40 lignes copiées, la ligne « À exporter pour le plan de demain (10:40) : … »
(4 exports au plus, le reste dans le plan détaillé) : les exports à refaire pour que la porte de fraîcheur soit ouverte au passage suivant.

09/12 : le que-faire porte le plan court (`plan_court.construire`, comme `python -I pipelines/aujourdhui.py basketvibe`) ; le plan
long reste dans l'instantané `aujourdhui-AAAA-MM-JJ.md`, lié en dernière ligne (« Détail : »). Si ta routine garde l'ancienne
« Réponse finale » (section « Aujourd'hui — état par événement »), remplace-la par celle ci-dessus.

15/12 (correctif du passage, sql/core/043) : étape 0 ajoutée. Pour le passage, une seule page BasketVibe en attente (16/12, sql/core/044 ; avant : des jeux des vues) suffit à
refuser le plan (« vues périmées », sans seuil d'âge) ; l'étape 0 demande le rafraîchissement (public.rafraichir_pour_passage, plage
de demande et validité dans docs/attentes/passages.yaml) et l'attend, en appel séparé : l'attente plus le passage dépasseraient le
délai d'outil de 600 s. Le passage ne rafraîchit pas lui-même. Mets à jour le prompt de ta routine avec l'étape 0 ci-dessus.

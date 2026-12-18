# Installer le userscript d'un jeu lite

Généré par `python -I pipelines/jeux_lite.py installer` depuis `docs/jeux-lite/registre.yaml` : ne pas modifier à la main.

1. Clique sur le lien du jeu : Tampermonkey ouvre la page d'installation.
2. Clique « Installer ».
3. Sur une page du jeu, menu Tampermonkey → « Configurer Supabase » : les mêmes 3 valeurs que pour BasketVibe.
4. Ouvre 3 pages du jeu : le bouton du script (en bas de page) doit montrer la file qui grossit puis se vide à l'envoi.

Puis, une fois, script actif : ouvre chaque page de règles listée (le HTML des pages manuel, FAQ, guide, aide, règles est gardé).
Vérifie avec `python -I pipelines/jeux_lite.py etat` (colonnes captures et pages de règles).

| jeu | script | pages de règles à ouvrir une fois |
|---|---|---|
| Hattrick | [hattrick.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/hattrick.user.js) | <https://www.hattrick.org/en-us/Help/Rules/> |
| Sokker | [sokker.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/sokker.user.js) | <https://sokker.org/pages/rules> |
| TrophyManager | [trophymanager.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/trophymanager.user.js) | non trouvées sur l'accueil : ouvre « Help », « Rules », « FAQ » ou « Manual » du menu du jeu |
| Dugout-Online | [dugout.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/dugout.user.js) | <https://dugout-online.com/rules/none/Free-online-football-manager-game-rules> · <https://dugout-online.com/helpmain/none/Free-online-football-manager-help-FAQ> · <https://dugout-online.com/guide/> |
| Final Whistle | [finalwhistle.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/finalwhistle.user.js) | <https://www.finalwhistle.org/en/rules> |
| Football Manager Project | [fmp.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/fmp.user.js) | <https://footballmanagerproject.com/Community/Rules/Main> · <https://footballmanagerproject.com/Community/Guide/Main> |
| Rocking Soccer | [rockingsoccer.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/rockingsoccer.user.js) | non trouvées sur l'accueil : ouvre « Help », « Rules », « FAQ » ou « Manual » du menu du jeu |
| It's a Goal | [itsagoal.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/itsagoal.user.js) | <https://www.itsagoal.org/site/rules.php> |
| Football Legacy | [footballlegacy.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/footballlegacy.user.js) | <https://www.football-legacy.app/de/faq> · <https://www.football-legacy.app/de/regelwerk> |
| TeamHB | [teamhb.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/teamhb.user.js) | <https://teamhb.org/index.php?page=home&subpage=rules> · <https://teamhb.org/index.php?page=home&subpage=help> |
| VM-Manager | [vmmanager.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/vmmanager.user.js) | non trouvées sur l'accueil : ouvre « Help », « Rules », « FAQ » ou « Manual » du menu du jeu |
| World Aces | [worldaces.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/worldaces.user.js) | non trouvées sur l'accueil : ouvre « Help », « Rules », « FAQ » ou « Manual » du menu du jeu |
| RedZone Action | [redzoneaction.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/redzoneaction.user.js) | <https://redzoneaction.org/football/index.php?page=help&subpage=manual> · <https://redzoneaction.org/football/index.php?page=help&subpage=faq> |
| From the Pavilion | [fromthepavilion.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/fromthepavilion.user.js) | <https://fromthepavilion.org/rules.htm?rulespage=introduction> |
| My Racing Career | [myracingcareer.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/myracingcareer.user.js) | non trouvées sur l'accueil : ouvre « Help », « Rules », « FAQ » ou « Manual » du menu du jeu |
| Cycling Simulator | [cyclingsimulator.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/cyclingsimulator.user.js) | non trouvées sur l'accueil : ouvre « Help », « Rules », « FAQ » ou « Manual » du menu du jeu |
| Tennis Web Manager | [tenniswebmanager.user.js](https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/tenniswebmanager.user.js) | <https://www.tenniswebmanager.com/regles.html> |

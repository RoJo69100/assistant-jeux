"""Génère les userscripts de collecte (un fichier par jeu, sans @require) depuis userscripts/core.js et userscripts/jeux/<jeu>.js.

Sans option : écrit userscripts/<jeu>.user.js pour chaque jeu.
Avec --check : code 1 si un fichier généré n'est pas à jour (ou si un jeu n'a pas son fichier), sans rien écrire.
Chaque jeux/<jeu>.js commence par le bloc « ==UserScript== » complet (nom, version, @match, @grant) puis définit la constante JEU
(voir core.js). La version du bloc devient le CLIENT de chaque capture (« <jeu>.user.js@<version> »).
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DOSSIER = RACINE / "userscripts"
# 11/12 : mise à jour automatique par Tampermonkey depuis le dépôt public (branche main) ; @name et @namespace inchangés
# (la configuration Supabase est stockée par script). Toute modification d'un script généré exige une @version plus haute :
# EMPREINTES garde, par jeu, la version et l'empreinte du fichier généré (version masquée).
RAW = "https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/{jeu}.user.js"
EMPREINTES = DOSSIER / "empreintes.json"
REGISTRE = RACINE / "docs" / "jeux-lite" / "registre.yaml"
GRANTS = {"unsafeWindow", "GM_xmlhttpRequest", "GM_getValue", "GM_setValue", "GM_deleteValue", "GM_listValues", "GM_registerMenuCommand"}
BANDEAU = "// GÉNÉRÉ par pipelines/build_userscripts.py depuis userscripts/core.js et userscripts/jeux/{jeu}.js : ne pas modifier ce fichier."
BLOC = re.compile(r"\A(// ==UserScript==\n.*?// ==/UserScript==\n)(.*)\Z", re.S)


def jeux_registre() -> list:
    """Jeux du registre (docs/jeux-lite/registre.yaml, 10/12) : niveaux complet et existant (les 6 scripts faits à la main)
    et jeux lite au domaine prouvé (domaine_preuve avec url et titre) ; jamais un domaine « a_confirmer »."""
    import yaml  # noqa: PLC0415
    jeux = yaml.safe_load(REGISTRE.read_text(encoding="utf-8"))["jeux"]
    prouve = lambda j: isinstance(j.get("domaine_preuve"), dict) and bool(j.get("domaines"))  # noqa: E731
    return [j["slug"] for j in jeux if j["niveau"] in ("complet", "existant") or (j["niveau"] == "lite" and prouve(j))]


def jeux_migres() -> list:
    """Les jeux du registre qui ont leur userscripts/jeux/<jeu>.js."""
    return [j for j in jeux_registre() if (DOSSIER / "jeux" / f"{j}.js").is_file()]


def construire(jeu: str) -> str:
    source = (DOSSIER / "jeux" / f"{jeu}.js").read_text(encoding="utf-8")
    m = BLOC.match(source)
    if not m:
        raise SystemExit(f"{jeu}.js : bloc ==UserScript== absent en tête de fichier")
    entete, corps = m.group(1), m.group(2)
    grants = set(re.findall(r"^// @grant\s+(\S+)", entete, re.M))
    if grants != GRANTS:
        raise SystemExit(f"{jeu}.js : @grant attendus {sorted(GRANTS)}, trouvés {sorted(grants)}")
    if re.search(r"^// @require", entete, re.M):
        raise SystemExit(f"{jeu}.js : @require interdit (un fichier par jeu, sans dépendance externe)")
    version = re.search(r"^// @version\s+(\S+)", entete, re.M)
    if not version:
        raise SystemExit(f"{jeu}.js : @version absente")
    if not re.search(rf"game: '{jeu}'", corps):
        raise SystemExit(f"{jeu}.js : JEU.game doit valoir '{jeu}'")
    if re.search(r"^// @(updateURL|downloadURL)", entete, re.M):
        raise SystemExit(f"{jeu}.js : @updateURL et @downloadURL sont ajoutées par build_userscripts.py, pas dans la source")
    maj = "".join(f"// @{k:<12} {RAW.format(jeu=jeu)}\n" for k in ("updateURL", "downloadURL"))
    entete = entete.replace("// ==/UserScript==\n", maj + "// ==/UserScript==\n")
    core = (DOSSIER / "core.js").read_text(encoding="utf-8").replace("__VERSION__", version.group(1))
    return (entete + BANDEAU.format(jeu=jeu) + "\n\n(function () {\n  'use strict';\n\n"
            + corps.strip("\n") + "\n\n" + core.strip("\n") + "\n})();\n")


def version_de(texte: str) -> str:
    return re.search(r"^// @version\s+(\S+)", texte, re.M).group(1)


def empreinte(texte: str) -> str:
    """Empreinte du fichier généré, version masquée (en-tête et CLIENT) : change si et seulement si le script change."""
    v = version_de(texte)
    return hashlib.sha256(texte.replace(v, "__V__").encode("utf-8")).hexdigest()


def cle_version(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v))


def versions_a_monter(connues: dict, actuels: dict) -> list:
    """Jeux dont le script généré a changé sans @version plus haute que la dernière enregistrée (connues : {jeu: {version,
    sha256}}, actuels : {jeu: (version, sha256)}). Un jeu absent de `connues` (nouveau script) passe."""
    fautes = []
    for jeu, (v, sha) in actuels.items():
        avant = connues.get(jeu)
        if avant and sha != avant["sha256"] and cle_version(v) <= cle_version(avant["version"]):
            fautes.append(f"{jeu} (@version {v}, déjà publiée avec un autre contenu : monter la version dans userscripts/jeux/{jeu}.js)")
    return fautes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="code 1 si un fichier généré n'est pas à jour")
    args = parser.parse_args()
    perimes = []
    textes = {jeu: construire(jeu) for jeu in jeux_migres()}
    actuels = {jeu: (version_de(t), empreinte(t)) for jeu, t in textes.items()}
    connues = json.loads(EMPREINTES.read_text(encoding="utf-8")) if EMPREINTES.is_file() else {}
    fautes = versions_a_monter(connues, actuels)
    if fautes:
        print("version à monter : " + " ; ".join(fautes))
        return 1
    nouvelles = {jeu: {"version": v, "sha256": sha} for jeu, (v, sha) in sorted(actuels.items())}
    for jeu, texte in textes.items():
        cible = DOSSIER / f"{jeu}.user.js"
        if args.check:
            if not cible.is_file() or cible.read_text(encoding="utf-8") != texte:
                perimes.append(cible.name)
        else:
            cible.write_text(texte, encoding="utf-8")
            print(f"écrit {cible.relative_to(RACINE)} ({len(texte)} caractères)")
    if args.check and connues != nouvelles:
        perimes.append(EMPREINTES.name)
    if not args.check:
        EMPREINTES.write_text(json.dumps(nouvelles, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if perimes:
        print("pas à jour : " + ", ".join(perimes) + " — lancer python -I pipelines/build_userscripts.py")
        return 1
    if args.check:
        print("userscripts à jour")
    return 0


if __name__ == "__main__":
    sys.exit(main())

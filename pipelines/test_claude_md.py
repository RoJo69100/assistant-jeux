"""Texte vers code (04/12/2026) : règles de CLAUDE.md remplacées par un test exécutable.
Règle 1 (collecte passive)   → test_collecte_passive ci-dessous (tous les userscripts générés du registre).
Règle 6 (gros transferts)    → pipelines/test_police.py (hooks H1/H2 limités aux gros transferts, SEUIL_GROS_MONTANT).
Règle 8 (pas de heredoc)     → pipelines/test_garde_heredoc.py (le hook refuse l'écriture de fichier par heredoc).
Règle 10 (secrets, Discord)  → test_secrets_et_exports_ignores ci-dessous.
Lancer : python -I pipelines/test_claude_md.py   (code 1 si un cas se trompe)
"""
import re
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def build_userscripts():
    import importlib.util  # noqa: PLC0415
    spec = importlib.util.spec_from_file_location("build_userscripts", RACINE / "pipelines" / "build_userscripts.py")
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    return b


def test_collecte_passive():
    """Inviolable 1 : seule requête sortante = GM_xmlhttpRequest vers supabase.co ; aucun clic, minuteur, fetch ni XHR créé par le script."""
    scripts = sorted((RACINE / "userscripts").glob("*.user.js"))
    # 10/12 : un script par jeu du registre (docs/jeux-lite/registre.yaml : 6 existants + jeux lite au domaine prouvé)
    attendus = sorted(RACINE / "userscripts" / f"{j}.user.js" for j in build_userscripts().jeux_migres())
    assert len(scripts) >= 6 and scripts == attendus, (scripts, attendus)
    for f in scripts:
        t = f.read_text(encoding="utf-8")
        connect = re.findall(r"@connect\s+(\S+)", t)
        assert connect == ["supabase.co"], (f.name, connect)
        for interdit in (r"\.click\(", r"setInterval\(", r"\bfetch\(", r"new\s+(?:\w+\.)?XMLHttpRequest", r"\.dispatchEvent\(", r"window\.open\("):
            assert not re.search(interdit, t), (f.name, interdit)
        assert t.count("GM_xmlhttpRequest({") == 1, f.name
        assert re.search(r"url:\s*[^,\n]*(?:SUPABASE|supabase)", t), f.name  # l'unique envoi part vers Supabase


def test_secrets_et_exports_ignores():
    """Inviolable 10 : .env, exports Discord et chat jamais commités (git check-ignore) ; .env.example reste versionnable."""
    def ignore(chemin):
        return subprocess.run(["git", "check-ignore", "-q", chemin], cwd=RACINE).returncode == 0
    for c in (".env", ".env.local", "data/discord/x.json", "data/chat/x.json"):
        assert ignore(c), c
    assert not ignore(".env.example")
    suivis = subprocess.run(["git", "ls-files", ".env", "data/discord", "data/chat"], cwd=RACINE, capture_output=True, text=True).stdout
    assert suivis.strip() == "", suivis


if __name__ == "__main__":
    echecs = 0
    for nom, f in sorted(globals().items()):
        if nom.startswith("test_"):
            try:
                f()
                print("OK ", nom)
            except AssertionError as e:
                echecs += 1
                print("ECHEC", nom, e)
    sys.exit(1 if echecs else 0)

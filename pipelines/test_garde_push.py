"""Tests de garde_push.py : python -m pytest pipelines/test_garde_push.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from garde_push import verdict  # noqa: E402


def test_hors_push_ignore():
    assert verdict("PreToolUse", "git status -sb") is None
    assert verdict("PostToolUse", "git commit -q -m x", "## main") is None


def test_push_muet_refuse():
    assert verdict("PreToolUse", "git push -q") is not None
    assert verdict("PreToolUse", "git add . ; git push --quiet origin main") is not None
    assert "retire -q/--quiet, la sortie doit être lue" in verdict("PreToolUse", "git push -q")


def test_push_lisible_accepte():
    assert verdict("PreToolUse", "git push", branche="main") is None
    assert verdict("PreToolUse", "git commit -q -m x; git push", branche="main") is None


def test_seul_main_se_pousse():
    v = lambda c, b="main": verdict("PreToolUse", c, branche=b)  # noqa: E731
    for c in ("git push -u origin main 2>&1 | tail -1", "git push origin HEAD:main", "git push origin HEAD:refs/heads/main"):
        assert v(c, "claude/x") is None, c
    assert v("git push", "claude/x") and v("git push -u origin HEAD", "claude/x")
    for c in ("git push -u origin claude/x", "git push origin HEAD:claude/x", "git -C /r push origin main claude/x", "git push --all origin"):
        assert "aucune branche" in v(c), c
    assert v("git push origin --delete claude/x") is None and v("git push origin :claude/x") is None


def test_sans_suivi_distant():
    assert "aucune branche distante" in verdict("PostToolUse", "git push", "## refonte-v2")


def test_en_avance():
    assert "non confirmé" in verdict("PostToolUse", "git push", "## main...origin/main [ahead 1]")


def test_synchro():
    assert verdict("PostToolUse", "git push", "## main...origin/main") is None


if __name__ == "__main__":
    tests = [f for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    echecs = 0
    for f in tests:
        try:
            f()
            print("OK ", f.__name__)
        except AssertionError:
            echecs += 1
            print("ECHEC ", f.__name__)
    print(f"{len(tests) - echecs}/{len(tests)}")
    sys.exit(1 if echecs else 0)

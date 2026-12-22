"""22/12 : seuils du ménage ; les fait-*.md ne sont jamais supprimés."""
import datetime as dt
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import menage  # noqa: E402


def cas():
    with tempfile.TemporaryDirectory() as t:
        d = Path(t) / "outputs" / "basketvibe"
        (d / "briefs").mkdir(parents=True)
        for n in ("briefs/2026-11-01-x.md", "briefs/2026-12-20-x.md", "fait-2026-10-01.md", "aujourdhui-2026-12-01.md",
                  "aujourdhui-2026-12-21.md", "que-faire-2026-12-01.md", "briefs/sans-date.md"):
            (d / n).write_text("x", encoding="utf-8")
        (d / "briefs/2026-11-02-cite.md").write_text("x", encoding="utf-8")
        (d / "fait-2026-12-20.md").write_text("voir briefs/2026-11-02-cite.md", encoding="utf-8")
        noms = [f.name for f in menage.perimes(dt.date(2026, 12, 22), Path(t))]
    yield "vieux brief et vieil instantané seulement, pas le brief cité", sorted(noms) == ["2026-11-01-x.md", "aujourdhui-2026-12-01.md"]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    jeux = list(cas())
    for nom, ok in jeux:
        print(("OK " if ok else "ECHEC "), nom)
    echecs = sum(not ok for _, ok in jeux)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)

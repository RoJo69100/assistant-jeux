"""Load the export, dropping other players' styles and energy bets at once (standing rule 23/12)."""
import csv, io, json, re

csv.field_size_limit(2**31 - 1)
OWN_PLAYERS = {64, 65}
BANNED = ("style_choisi", "energie_misee")


def _strip(x):
    if isinstance(x, dict):
        if x.get("player_id") not in OWN_PLAYERS:
            for key in BANNED:
                x.pop(key, None)
        for v in x.values():
            _strip(v)
    elif isinstance(x, list):
        for v in x:
            _strip(v)


def load(path):
    raw = open(path, encoding="utf-8", newline="").read()
    rows = list(csv.DictReader(io.StringIO(raw)))
    for r in rows:
        r["p"] = json.loads(r.pop("payload"))
        r["url"] = (r["source_url"] or "").replace("https://www.tenniswebmanager.com", "")
        # opponent pages and raw page text may hold others' styles and bets: not needed, never read
        if r["page_type"] == "adversaire" or r["source"] == "dom":
            r["p"] = None
        else:
            _strip(r["p"])
    return rows


def last(rows, pattern):
    """Latest API body whose url matches the pattern."""
    hit = [r for r in rows if r["p"] is not None and re.search(pattern, r["url"])]
    return (hit[-1]["captured_at"], hit[-1]["p"]["body"], hit[-1]["url"]) if hit else None

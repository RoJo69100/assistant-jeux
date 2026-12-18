"""userscripts/export_discord.py (18/12) : tous les jeux, jamais d'écrasement, dossiers = slugs du registre, reset à False.
Lancer : python -I pipelines/test_export_discord.py   (code 1 si un cas se trompe ; aucun réseau, aucun jeton réel)
Cas : GAMES_TO_RUN = tous sauf Perso et force_reset False partout ; --jeux ; slug de chaque jeu = celui du registre ;
ancien dossier (VM) renommé en vmmanager ; un 2e export ne touche pas au 1er (nom daté, mode "x") ; salon partagé entre deux
jeux = une clé de tracker par jeu ; salon listé deux fois lu une fois ; export incrémental qui s'arrête au dernier message vu."""
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

os.environ.setdefault("DISCORD_TOKEN", "jeton-de-test")  # lu à l'import du script ; jamais envoyé nulle part ici
RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "userscripts"))
import export_discord as exp  # noqa: E402


class Reponse:
    def __init__(self, messages):
        self.status_code, self._m = 200, messages

    def json(self):
        return self._m


def message(i, texte, minute):
    return {"id": str(i), "author": {"username": "a"}, "content": texte, "timestamp": f"2026-12-18T10:{minute:02d}:00Z"}


def exporter_avec_faux_discord(salons: dict, config: dict, tracker: dict, data_dir: str):
    """Lance export_game_data sur un faux Discord : salons = {id: [messages du plus récent au plus ancien]}. Retourne (bilan, appels)."""
    appels = []

    def faux_get(url, sleep=None):
        salon = url.split("/channels/")[1].split("/")[0]
        appels.append(salon)
        msgs = salons[salon]
        if "before=" in url:
            avant = int(url.split("before=")[1])
            msgs = [m for m in msgs if int(m["id"]) < avant]
        return Reponse(msgs[:100])

    anciens = (exp.get_with_retry, exp.get_channel_name, exp.GAMES_CONFIG, exp.DISCORD_DATA_DIR)
    exp.get_with_retry, exp.get_channel_name = faux_get, lambda c: f"salon-{c}"
    exp.GAMES_CONFIG, exp.DISCORD_DATA_DIR = {"VM": config}, data_dir
    try:
        return exp.export_game_data("VM", config, tracker), appels
    finally:
        exp.get_with_retry, exp.get_channel_name, exp.GAMES_CONFIG, exp.DISCORD_DATA_DIR = anciens


def cas():
    cfg = exp.GAMES_CONFIG
    yield "tous les jeux sauf Perso sont lancés", exp.GAMES_TO_RUN == [g for g in cfg if g != "Perso"] and "Perso" not in exp.GAMES_TO_RUN
    yield "force_reset est False pour tous (BasketVibe compris)", not any(c.get("force_reset") for c in cfg.values())
    yield "--jeux : noms sans tenir compte des majuscules, Perso possible", exp.choisir_jeux("perso, hockeynation") == ["Perso", "HockeyNation"]
    yield "--jeux : un nom inconnu arrête tout", _leve_systemexit(lambda: exp.choisir_jeux("BasketVibe,Nimporte"))
    yield "chaque jeu configuré a un slug", set(exp.SLUGS) == set(cfg)

    import yaml  # noqa: PLC0415
    reg = yaml.safe_load((RACINE / "docs" / "jeux-lite" / "registre.yaml").read_text(encoding="utf-8"))
    slugs_registre = {j["slug"] for j in (reg["jeux"] if isinstance(reg, dict) else reg)}
    yield "slug des jeux présents au registre = slug du registre", \
        all(s in slugs_registre for g, s in exp.SLUGS.items() if g not in ("KickOffBoss", "BuzzerBeater", "Perso"))

    with tempfile.TemporaryDirectory() as t:
        os.makedirs(os.path.join(t, "VM"))
        Path(t, "VM", "discord_VM_part1.txt").write_text("ancien", encoding="utf-8")
        d = exp.dossier_jeu("VM", t)
        yield "ancien dossier VM renommé vmmanager, fichiers gardés", \
            Path(d).name == "vmmanager" and not Path(t, "VM").exists() and Path(d, "discord_VM_part1.txt").read_text(encoding="utf-8") == "ancien"

    with tempfile.TemporaryDirectory() as t:
        premier = exp.save_chunks_to_files("VM", "discord_VM", ["m1"], datetime(2026, 12, 18, 10, 0), t)
        second = exp.save_chunks_to_files("VM", "discord_VM", ["m2"], datetime(2026, 12, 18, 11, 30), t)
        yield "2e export : 2 fichiers, le 1er intact", \
            Path(premier[0]).read_text(encoding="utf-8") == "m1" and Path(second[0]).read_text(encoding="utf-8") == "m2" and premier != second
        yield "nom = instant du lancement + base + partie", Path(premier[0]).name == "2026-12-18_1000_discord_VM_part01.txt"
        yield "même minute : refus plutôt qu'écrasement", \
            _leve(FileExistsError, lambda: exp.save_chunks_to_files("VM", "discord_VM", ["m3"], datetime(2026, 12, 18, 10, 0), t)) \
            and Path(premier[0]).read_text(encoding="utf-8") == "m1"
        exp.MAX_FILE_SIZE_BYTES, ancien_max = 10, exp.MAX_FILE_SIZE_BYTES
        try:
            parts = exp.save_chunks_to_files("VM", "discord_VM", ["aaaaaa", "bbbbbb", "cccccc"], datetime(2026, 12, 18, 12, 0), t)
        finally:
            exp.MAX_FILE_SIZE_BYTES = ancien_max
        yield "découpe : une partie par fichier, ordre alphabétique = ordre des parties", \
            [Path(p).name[-10:] for p in parts] == ["part01.txt", "part02.txt", "part03.txt"] and parts == sorted(parts)

    salon_commun = "1429524722877599855"
    yield "salon présent dans 2 jeux : une clé de tracker par jeu", \
        exp.cle_tracker(cfg, "FMP", salon_commun) != exp.cle_tracker(cfg, "HockeyNation", salon_commun) \
        and exp.cle_tracker(cfg, "FMP", salon_commun).endswith("@FMP")
    yield "salon d'un seul jeu : clé = identifiant", exp.cle_tracker(cfg, "BasketVibe", "1510571166857953352") == "1510571166857953352"
    yield "ancienne clé du tracker reprise tant que la nouvelle n'existe pas", \
        exp.dernier_vu({salon_commun: "55"}, f"{salon_commun}@FMP", salon_commun) == "55" \
        and exp.dernier_vu({salon_commun: "55", f"{salon_commun}@FMP": "70"}, f"{salon_commun}@FMP", salon_commun) == "70"

    config = {"base_filename": "discord_VM", "force_reset": False, "channels": ["10", "10", "20"]}
    salons = {"10": [message(5, "e", 5), message(4, "d", 4), message(3, "c", 3)], "20": [message(9, "z", 9)]}
    with tempfile.TemporaryDirectory() as t:
        tracker = {"10": "3"}
        bilan, appels = exporter_avec_faux_discord(salons, config, tracker, t)
        yield "incrémental : s'arrête au dernier message vu (d et e seulement)", bilan["messages"] == 2 + 1 and bilan["salons"] == 2
        yield "salon listé deux fois : lu une fois", appels.count("10") == 1
        yield "du -> au du bilan", (bilan["du"], bilan["au"]) == ("2026-12-18 10:04", "2026-12-18 10:09")
        yield "tracker avancé pour les deux salons", tracker == {"10": "5", "20": "9"}
        yield "fichier écrit dans data/discord/vmmanager", len(bilan["fichiers"]) == 1 and Path(bilan["fichiers"][0]).parent.name == "vmmanager"
        contenu = Path(bilan["fichiers"][0]).read_text(encoding="utf-8")
        yield "contenu : entêtes de salon puis messages dans l'ordre", \
            contenu.index("#salon-10") < contenu.index("] a : d") < contenu.index("] a : e") < contenu.index("#salon-20") < contenu.index("] a : z")
        bilan2, _ = exporter_avec_faux_discord(salons, config, tracker, t)
        yield "2e lancement sans nouveauté : rien écrit, bilan vide", bilan2["messages"] == 0 and bilan2["fichiers"] == [] and bilan2["du"] is None


def _leve_systemexit(f) -> bool:
    return _leve(SystemExit, f)


def _leve(exc, f) -> bool:
    try:
        f()
    except exc:
        return True
    return False


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    echecs = 0
    for nom, ok in cas():
        print(("OK  " if ok else "ÉCHEC ") + nom)
        echecs += not ok
    sys.exit(1 if echecs else 0)

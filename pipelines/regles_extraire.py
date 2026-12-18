"""Règles BasketVibe appliquées par le CODE aujourd'hui (socle de règles, étape 1, 16/12/2026) — lecture seule.

  python -I pipelines/regles_extraire.py           tableau : id | valeur | lu par (fichier:ligne)
  python -I pipelines/regles_extraire.py --json    même chose en JSON

Pour chaque règle, la valeur vient du fichier que le code lit (constante Python ou clé YAML), et chaque « lu par » est la ligne
qui la lit, retrouvée par motif (jamais un numéro de ligne écrit en dur). Un motif introuvable ou deux lectures qui ne donnent
pas la même valeur lèvent RegleIntrouvable : le code a bougé, docs/regles.yaml est à revoir.
Aucune écriture, aucune base, aucun import des modules du plan (lecture du texte des fichiers seulement).
Copie de référence : docs/regles.yaml ; contrôle : pipelines/test_regles_copies.py.
"""
import ast
import json
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
BV = "docs/attentes/jeux/basketvibe.yaml"
EXP = "docs/attentes/experiences-amicales-basketvibe.yaml"
PASSAGES = "docs/attentes/passages.yaml"


class RegleIntrouvable(Exception):
    pass


def _texte(fichier: str, racine=RACINE) -> list:
    return (Path(racine) / fichier).read_text(encoding="utf-8").splitlines()


def ligne(fichier: str, motif: str, racine=RACINE) -> str:
    """« fichier:ligne » de la première ligne qui contient le motif (regex)."""
    for i, l in enumerate(_texte(fichier, racine), 1):
        if re.search(motif, l):
            return f"{fichier}:{i}"
    raise RegleIntrouvable(f"{fichier} : motif introuvable {motif!r}")


def constante(fichier: str, nom: str, racine=RACINE):
    """(valeur, « fichier:ligne ») d'une constante de module `NOM = littéral` ou `NOM: type = littéral`."""
    for i, l in enumerate(_texte(fichier, racine), 1):
        m = re.match(rf"{nom}\s*(?::[^=]+)?=\s*(.+?)\s*(?:#.*)?$", l)
        if m:
            return ast.literal_eval(m.group(1)), f"{fichier}:{i}"
    raise RegleIntrouvable(f"{fichier} : constante {nom} introuvable")


_YAML = {}


def cle(fichier: str, *chemin, racine=RACINE):
    """Valeur de la clé YAML `chemin` (liste : élément dont ecran / nom vaut la clé)."""
    import yaml
    if (racine, fichier) not in _YAML:
        _YAML[(racine, fichier)] = yaml.safe_load((Path(racine) / fichier).read_text(encoding="utf-8"))
    v = _YAML[(racine, fichier)]
    for k in chemin:
        if isinstance(v, list):
            v = next((x for x in v if k in (x.get("ecran"), x.get("nom"))), None)
        else:
            v = v.get(k) if isinstance(v, dict) else None
        if v is None:
            raise RegleIntrouvable(f"{fichier} : clé {'.'.join(map(str, chemin))} introuvable")
    return v


def _meme(regle: str, valeurs: dict):
    """Une seule valeur pour toutes les lectures, sinon RegleIntrouvable (copies du code divergentes)."""
    if len({json.dumps(v, sort_keys=True) for v in valeurs.values()}) != 1:
        raise RegleIntrouvable(f"{regle} : lectures du code divergentes {valeurs}")
    return next(iter(valeurs.values()))


def _pct(x) -> str:
    return f"{float(x) * 100:g} %".replace(".", ",")


def _virg(x) -> str:
    return f"{float(x):g}".replace(".", ",")


# ---- Règles -----------------------------------------------------------------------------------------------------------------

def r_marche(r=RACINE):
    v_porte = cle(BV, "fraicheur", "portes", "transferts", "marche", "max_h", racine=r)
    v_auj, l_auj = constante("pipelines/aujourdhui.py", "MARCHE_FRAIS_H", r)
    v_exp = cle(BV, "etat_jour", "exports_periodiques", "Marché (enchères)", "perime_h", racine=r)
    v = _meme("marche_fraicheur_h", {"porte": v_porte, "aujourdhui": v_auj, "exports_periodiques": v_exp})
    return v, [ligne("pipelines/fraicheur.py", r'MARCHE_MAX_H = _TRANSFERTS\["marche"\]\["max_h"\]', r),
               ligne(BV, r"marche: \{ max_h:", r), l_auj,
               ligne("pipelines/etat_jour.py", r'age <= p\["perime_h"\]', r), ligne(BV, r'ecran: "Marché \(enchères\)".*perime_h', r)]


def r_fatigue_ligue(r=RACINE):
    v = _meme("fatigue_seuil_ligue", {"etat_jour": cle(BV, "etat_jour", "fatigue_signal", racine=r),
                                      "fiche_ligue": cle(BV, "tactique", "fatigue", "seuil_remplacer", racine=r)})
    return v, [ligne("pipelines/etat_jour.py", r'cfg\.get\("fatigue_signal", FATIGUE_SIGNAL\)\)', r), ligne(BV, r"^  fatigue_signal:", r),
               ligne("pipelines/fiche_ligue_basketvibe.py", r'> R\["fatigue"\]\["seuil_remplacer"\]', r),
               ligne("pipelines/valider_fiche_basketvibe.py", r'> F\["seuil_remplacer"\]', r), ligne(BV, r"^    seuil_remplacer:", r)]


def r_fatigue_amical(r=RACINE):
    amical = cle(BV, "etat_jour", "matchs", "amical", racine=r)
    genres = cle(BV, "tactique", "fatigue", "genres", racine=r)
    fa = cle(BV, "fiche_amical", "fatigue", racine=r)
    if amical.get("controle_fatigue") or "amical" in genres or fa != "aucun_controle":
        raise RegleIntrouvable(f"fatigue_controle_amical : contrôle actif en amical ({amical}, {genres}, {fa})")
    return "aucun contrôle", [ligne("pipelines/etat_jour.py", r'if regle\.get\("controle_fatigue"\) and reel\.get\("seuil_fatigue"\) is not None$', r),
                              ligne(BV, r"^    amical: \{ etats:", r),
                              ligne("pipelines/valider_fiche_basketvibe.py", r'if donnees\.get\("genre"\) in F\["genres"\]', r),
                              ligne(BV, r"^    genres: \[ligue, coupe\]", r), ligne(BV, r"^  fatigue: aucun_controle", r)]


def r_plafond_jeune(r=RACINE):
    pc, rep, part = (cle(BV, "offres", "jeune", k, racine=r) for k in ("percentile", "repli", "part_capacite"))
    if rep != "mediane_de_reference":
        raise RegleIntrouvable(f"plafond_enchere_jeune : repli {rep}")
    v = f"p{float(pc) * 100:g} des ventes comparables (repli : médiane de référence), au plus {_pct(part)} de la capacité"
    return v, [ligne("pipelines/etat_jour.py", r'percentile\(\[v\[1\] for v in ventes\], float\(o\["jeune"\]\["percentile"\]\)\)', r),
               ligne("pipelines/etat_jour.py", r'return min\(float\(case\["median"\]\), cap\), SOURCE_MEDIANE', r),
               ligne(BV, r"^    percentile:", r)]


def r_plafond_revente(r=RACINE):
    tx, sem, marge = (cle(BV, "offres", "taxe_vente", racine=r), cle(BV, "offres", "revente", "semaines_salaire", racine=r),
                      cle(BV, "offres", "revente", "marge_enchere", racine=r))
    v = f"(p25 × (1 − {_virg(tx)}) − {sem:g} semaines de salaire) / {_virg(marge)}"
    return v, [ligne("pipelines/etat_jour.py", r'net = p25 \* \(1 - float\(o\.get\("taxe_vente", 0\.05\)\)\) - float\(salaire\) \* float\(rv\["semaines_salaire"\]\)', r),
               ligne("pipelines/etat_jour.py", r'x = net / float\(rv\["marge_enchere"\]\)', r), ligne(BV, r"^    marge_enchere:", r)]


def r_plafond_amelioration(r=RACINE):
    return "médiane de la case (poste, tranche d'âge, palier de note)", [
        ligne("pipelines/etat_jour.py", r'return float\(case\["median"\]\) if revente_marge is None', r),
        ligne("pipelines/etat_jour.py", r"x = enchere_max\(case, capacite, sal\)$", r)]


def r_police_seuil(r=RACINE):
    v, l = constante("pipelines/police.py", "SEUIL_GROS_MONTANT", r)
    return v["basketvibe"], [l, ligne("pipelines/etat_jour.py", r'> SEUIL_GROS_MONTANT\["basketvibe"\]', r),
                             ligne("pipelines/plan_court.py", r'seuil = SEUIL_GROS_MONTANT\["basketvibe"\]', r)]


def r_police_max(r=RACINE):
    v, l = constante("pipelines/passage_quotidien.py", "POLICES_MAX", r)
    return v, [l]


def _passages_actifs(r):
    return [p for p in cle(PASSAGES, "passages", racine=r) if p.get("actif")]


def r_passage_heure(r=RACINE):
    return [str(p["heure"]) for p in _passages_actifs(r)], [ligne("pipelines/passage_quotidien.py", r'if p\.get\("actif"\):', r),
                                                             ligne(PASSAGES, r"^    actif: true", r)]


def r_creneau(r=RACINE):
    import datetime as dt
    av, ap = cle(PASSAGES, "avant_min", racine=r), cle(PASSAGES, "apres_min", racine=r)
    res = []
    for p in _passages_actifs(r):
        h = dt.datetime.combine(dt.date(2026, 1, 1), dt.time.fromisoformat(str(p["heure"])))
        res.append(f"{h - dt.timedelta(minutes=av):%H:%M}-{h + dt.timedelta(minutes=ap):%H:%M}")
    return res, [ligne("pipelines/passage_quotidien.py", r'conf\["avant_min"\]\)\)\.time\(\), \(h \+ dt\.timedelta\(minutes=conf\["apres_min"\]\)', r),
                 ligne(PASSAGES, r"^avant_min:", r), ligne(PASSAGES, r"^apres_min:", r)]


def r_passage_critere(r=RACINE):
    """16/12 (sql/core/044) : jeu dont une page en attente fait demander et attendre le rafraîchissement du passage."""
    jeu = cle(PASSAGES, "jeu_du_passage", racine=r)
    m = re.escape(f"lower(p.game) = '{jeu}'")
    return jeu, [ligne(PASSAGES, r"^jeu_du_passage:", r),
                 ligne("sql/core/044_rafraichir_passage_basketvibe.sql", r"^   where p\.id > coalesce\(e\.last_page_id, 0\) and " + m, r),
                 ligne("sql/core/044_rafraichir_passage_basketvibe.sql", r"^                  where p\.id > coalesce\(e\.last_page_id, 0\) and " + m, r),
                 ligne("pipelines/passage_quotidien.py", r"^_EN_ATTENTE = .*" + m, r),
                 ligne("pipelines/passage_quotidien.py", r"^SQL_FRAICHEUR = .*" + m, r)]


PQ, SQL_PY = "pipelines/passage_quotidien.py", "pipelines/sql.py"


def r_coupure(r=RACINE):
    """03/12 (sql/core/041) : les deux jobs pg_cron coupent le rafraîchissement à statement_timeout = COUPURE_MIN."""
    v, l = constante(PQ, "COUPURE_MIN", r)
    f = "sql/core/041_rafraichir_par_jeu.sql"
    jobs = [int(m) for m in re.findall(r"statement_timeout = '(\d+)min'; select (?:\* from core\.rafraichir_vues\(false\)|core\.rafraichir_si_demande\(\))",
                                        "\n".join(_texte(f, r)))]
    if len(jobs) != 2:
        raise RegleIntrouvable(f"{f} : commandes des deux jobs introuvables")
    return _meme("rafraichissement_coupure_min", {"py": v, "job_vues": jobs[0], "job_demande": jobs[1]}), [
        l, ligne(f, r"set statement_timeout = '\d+min'; select \* from core\.rafraichir_vues\(false\)", r),
        ligne(f, r"set statement_timeout = '\d+min'; select core\.rafraichir_si_demande\(\)", r)]


def r_intervalle_auto(r=RACINE):
    """11/12 (041), décision pure du 15/12 (042) : sans demande explicite, au plus un rafraîchissement par INTERVALLE_AUTO_MIN."""
    v, l = constante(PQ, "INTERVALLE_AUTO_MIN", r)
    f = "sql/core/042_rafraichir_passages.sql"
    l2 = ligne(f, r"when p_debut_a > p_maintenant - interval '\d+ minutes'", r)
    s = int(re.search(r"interval '(\d+) minutes'", _texte(f, r)[int(l2.split(":")[1]) - 1]).group(1))
    return _meme("rafraichissement_auto_intervalle_min", {"py": v, "sql": s}), [l, l2]


def r_relances_requete(r=RACINE):
    """16/12 : relances HTTPS de sql.py par requête = nombre d'attentes de ATTENTES_RELANCE."""
    v, l = constante(SQL_PY, "ATTENTES_RELANCE", r)
    return len(v), [l, ligne(SQL_PY, r"essai >= len\(ATTENTES_RELANCE\)", r)]


def r_relances_processus(r=RACINE):
    v, l = constante(SQL_PY, "BUDGET_RELANCES", r)
    return v, [l, ligne(SQL_PY, r"^RELANCES_RESTANTES = \[BUDGET_RELANCES\]", r)]


def r_delai_essai(r=RACINE):
    v, l = constante(SQL_PY, "DELAI_ESSAI_S", r)
    return v, [l, ligne(SQL_PY, r"timeout=DELAI_ESSAI_S", r)]


def r_verrou_amical(r=RACINE):
    l = ligne("pipelines/fiche_amical_basketvibe.py", r'verrou = _dt\(m\.get\("verrou"\)\) or ce - dt\.timedelta\(minutes=\d+\)', r)
    n = int(re.search(r"minutes=(\d+)", _texte(l.split(":")[0], r)[int(l.split(":")[1]) - 1]).group(1))
    return n, [l, ligne("sql/adapters/basketvibe.sql", r"'verrou_at', c\.coup_envoi_utc - make_interval\(mins => c\.verrou_minutes\)", r)]


PERIMEE = {"avant le verrou seulement": r"if verrou is None or maintenant >= verrou:",
           "(a) effectif de la fiche plus ancien que la dernière capture en base": r'e\["effectif"\] < cap:',
           "(b) un match joué après la génération de la fiche": r"ce > g and \(m\.get\(\"joue\"\) or ce \+ duree <= maintenant\)",
           "(c) ligue et coupe : aperçu adverse en base plus récent que celui de la fiche": r'genre in \("ligue", "coupe"\) and ap is not None',
           "(d) amical : test écrit différent du test à jouer aujourd'hui": r'genre == "amical" and test_attendu is not INCONNU'}


def r_fiche_perimee(r=RACINE):
    return list(PERIMEE), [ligne("pipelines/fiche_perimee.py", m, r) for m in PERIMEE.values()]


def r_n_max(r=RACINE):
    return int(cle(EXP, "N_MAX_A_JOUER", "valeur", racine=r)), [
        ligne("pipelines/experiences_deduites.py", r'return int\(v\["valeur"\] if isinstance\(v, dict\) else v\)', r), ligne(EXP, r"^N_MAX_A_JOUER:", r)]


def _e3(r):
    return next(e for e in cle(EXP, "experiences", racine=r) if e.get("id") == "E3")


def r_e3_quarts(r=RACINE):
    return int(_e3(r)["joue"]["A"]["primary_quarts_min"]), [
        ligne("pipelines/experiences_deduites.py", r'int\(j\["primary_quarts_min"\]\)', r),
        ligne("pipelines/fiche_amical_basketvibe.py", r'r\["primary"\] = int\(joue\["primary_quarts_min"\]\)', r),
        ligne(EXP, r"A: \{primary_quarts_min:", r)]


def r_e3_max(r=RACINE):
    l = ligne("pipelines/fiche_amical_basketvibe.py", r"\(jamais trois Primary\)", r)
    return 2, [ligne("pipelines/fiche_amical_basketvibe.py", r"p = \[rang\[0\]\]", r), l]


def r_e3_ecran(r=RACINE):
    return int(cle(BV, "fiche_ligue", "reglages", "off_focus", "primary", racine=r)), [
        ligne("pipelines/fiche_amical_basketvibe.py", r'"off_focus_ligue": y\["fiche_ligue"\]\["reglages"\]\["off_focus"\]', r),
        ligne(BV, r"^      primary: \d", r)]


def r_e3_minutes(r=RACINE):
    return int(cle(BV, "fiche_ligue", "reglages", "off_focus", "min_minutes", racine=r)), [
        ligne("pipelines/fiche_amical_basketvibe.py", r'mini = float\(cfg\["off_focus_ligue"\]\["min_minutes"\]\)', r),
        ligne(BV, r"^      min_minutes:", r)]


def r_taxe(r=RACINE):
    return float(cle(BV, "offres", "taxe_vente", racine=r)), [
        ligne("pipelines/etat_jour.py", r'net = p25 \* \(1 - float\(o\.get\("taxe_vente"', r), ligne(BV, r"^  taxe_vente:", r)]


def r_cout_test(r=RACINE):
    return int(cle(BV, "etat_jour", "evenements", "academie", "cout_test", racine=r)), [
        ligne("pipelines/etat_jour.py", r'cout_test=y\["etat_jour"\]\["evenements"\]\["academie"\]\["cout_test"\]', r),
        ligne(BV, r"^    academie: .*cout_test:", r)]


def r_multiple(r=RACINE):
    return int(cle(BV, "offres", "jeunes", "test_gain_multiple", racine=r)), [
        ligne("pipelines/etat_jour.py", r'k = float\(o\["jeunes"\]\["test_gain_multiple"\]\)', r), ligne(BV, r"^    test_gain_multiple:", r)]


def r_exports_prochain_passage_max(r=RACINE):
    """18/12 : exports listés dans la ligne « À exporter pour le plan de demain » du plan court (fraicheur.EXPORTS_PROCHAIN_PASSAGE_MAX)."""
    v, l = constante("pipelines/fraicheur.py", "EXPORTS_PROCHAIN_PASSAGE_MAX", r)
    return v, [l]


REGLES = {
    "marche_fraicheur_h": r_marche,
    "fatigue_seuil_ligue": r_fatigue_ligue,
    "fatigue_controle_amical": r_fatigue_amical,
    "plafond_enchere_jeune": r_plafond_jeune,
    "plafond_enchere_revente": r_plafond_revente,
    "plafond_enchere_amelioration": r_plafond_amelioration,
    "police_seuil_gros_montant": r_police_seuil,
    "police_max_par_passage": r_police_max,
    "passage_heures": r_passage_heure,
    "passage_creneau_bloque": r_creneau,
    "passage_critere_rafraichissement": r_passage_critere,
    "rafraichissement_coupure_min": r_coupure,
    "rafraichissement_auto_intervalle_min": r_intervalle_auto,
    "sql_relances_par_requete": r_relances_requete,
    "sql_relances_par_processus": r_relances_processus,
    "sql_delai_essai_s": r_delai_essai,
    "amical_verrou_min": r_verrou_amical,
    "fiche_perimee_conditions": r_fiche_perimee,
    "e3_n_max_a_jouer": r_n_max,
    "e3a_primary_quarts_min": r_e3_quarts,
    "e3a_primary_max": r_e3_max,
    "e3a_primary_ecran": r_e3_ecran,
    "e3a_primary_min_minutes": r_e3_minutes,
    "taxe_vente": r_taxe,
    "test_jeune_cout": r_cout_test,
    "test_gain_multiple": r_multiple,
    "exports_prochain_passage_max": r_exports_prochain_passage_max,
}


def extraire(racine=RACINE) -> dict:
    """{id: {"valeur": …, "lu_par": ["fichier:ligne", …]}} ; RegleIntrouvable si le code a bougé."""
    _YAML.clear()
    return {k: dict(zip(("valeur", "lu_par"), f(racine))) for k, f in REGLES.items()}


def main(argv) -> int:
    try:
        res = extraire()
    except RegleIntrouvable as e:
        print(f"règle introuvable : {e}")
        return 1
    if "--json" in argv:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0
    for k, v in res.items():
        print(f"{k} | {v['valeur']} | {', '.join(v['lu_par'])}")
    print(f"{len(res)}/{len(res)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

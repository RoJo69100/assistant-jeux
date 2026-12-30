"""Fiche de match périmée — règle unique (16/12/2026, point 1), fonction pure, lue par :
- etat_jour.construire : une fiche périmée repasse « à lancer » (prochain = fiche), régénérée à la même place
  (etat_jour.agents_a_lancer, passage_quotidien.generer_amical --sortie) ;
- passage_quotidien.a_saisir : une fiche périmée n'est jamais recopiée dans « À saisir aujourd'hui ».
Cas réel : au passage du 16/12 10:40, la fiche de ligue Águias (faite le 15/12 13:52, effectif du 15/12 13:39) a été recopiée
alors qu'un amical avait été joué le matin et qu'un effectif du 16/12 09:52 était en base ; même chose pour l'amical du 17/12
(test E1 A écrit, E3 A à jouer).

Périmée, avant le verrou seulement, si :
 (a) l'effectif capturé X du commentaire « généré le … ; effectif capturé X ; aperçu adverse Y » est plus ancien (à la minute)
     que la dernière capture d'effectif en base ;
 (b) un match (ligue, coupe ou amical) a été joué après « généré le » (marqué joué, ou coup d'envoi + durée passé) ;
 (c) ligue et coupe : l'aperçu adverse en base est plus récent (à la minute) que Y ;
 (d) amical : le test écrit dans la fiche n'est pas celui que aujourdhui.test_en_cours donne aujourd'hui.
Après le verrou, verrou inconnu ou fiche sans commentaire : jamais périmée (ancien comportement). Une donnée inconnue (None,
INCONNU) ne conclut rien. Tests : test_fiche_perimee.py.
"""
import datetime as dt
import re

ENTETE = re.compile(r"<!-- généré le (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) Paris ; effectif capturé (.+?) ; aperçu adverse (.+?) -->")
JM_HM = re.compile(r"(\d{2})/(\d{2}) (\d{2}):(\d{2})")
TEST = re.compile(r"\btest (E\d+) niveau (\S+?) :|aucun test en cours")
INCONNU = object()  # test attendu non calculable (fichier d'expériences illisible) : (d) ne conclut rien
DUREE_MATCH = dt.timedelta(hours=2)  # docs/attentes/jeux/basketvibe.yaml duree_match_h


def _jm(txt, genere):
    """« 16/12 09:52 » → datetime, année de « généré le » (l'année d'avant si la date tomberait après la génération)."""
    m = JM_HM.search(str(txt or ""))
    if not m:
        return None
    j, mo, h, mi = (int(x) for x in m.groups())
    d = dt.datetime(genere.year, mo, j, h, mi)
    return d.replace(year=genere.year - 1) if d > genere + dt.timedelta(days=1) else d


def entete(texte):
    """{genere, effectif, effectif_txt, apercu, apercu_txt} lus dans le commentaire « généré le » ; None s'il manque."""
    m = ENTETE.search(texte or "")
    if not m:
        return None
    g = dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M")
    eff, ap = m.group(2).strip(), m.group(3).strip()
    ejm, ajm = JM_HM.search(eff), JM_HM.search(ap)
    return {"genere": g, "effectif": _jm(eff, g), "effectif_txt": ejm.group(0) if ejm else eff,
            "apercu": _jm(ap, g), "apercu_txt": ajm.group(0) if ajm else ap}


def test_ecrit(texte):
    """(expérience, niveau) du test écrit à la ligne « Adversaire : … » (ligne 3) de la fiche d'amical ; None = « aucun test en
    cours » ; INCONNU si la ligne n'en dit rien."""
    lignes = (texte or "").splitlines()
    m = TEST.search(lignes[2] if len(lignes) > 2 else "")
    if not m:
        return INCONNU
    return (m.group(1), m.group(2)) if m.group(1) else None


def _minute(x):
    return x.replace(second=0, microsecond=0) if x is not None else None


def _texte_test(t):
    return "aucun test" if t is None else f"test {t[0]} niveau {t[1]}"


def perimee(texte, genre, maintenant, verrou, roster_capture=None, matchs=(), apercu_base=None, test_attendu=INCONNU,
            duree=DUREE_MATCH, adversaires=False):
    """Raison en clair si la fiche est périmée (raisons jointes par « ; »), None sinon.
    `matchs` : [{genre, adversaire, coup_envoi, joue}] du calendrier (gold.bv_etat_match) ; `test_attendu` : (id, niveau),
    None (aucun test en cours) ou INCONNU."""
    if verrou is None or maintenant >= verrou:
        return None
    e = entete(texte)
    if e is None:
        return None
    g, raisons = e["genere"], []
    cap = _minute(roster_capture)
    if cap is not None and e["effectif"] is not None and e["effectif"] < cap:
        raisons.append(f"effectif du {e['effectif_txt']} dans la fiche, capture du {cap:%d/%m %H:%M} en base")
    for m in sorted(matchs or (), key=lambda m: m.get("coup_envoi") or dt.datetime.min):
        ce = m.get("coup_envoi")
        if ce is not None and ce > g and (m.get("joue") or ce + duree <= maintenant):
            raisons.append(f"{m.get('genre') or 'match'} contre {m.get('adversaire')} joué le {ce:%d/%m %H:%M}, après la fiche "
                           f"du {g:%d/%m %H:%M}")
    ap = _minute(apercu_base)
    if genre in ("ligue", "coupe") and ap is not None and (e["apercu"] is None or e["apercu"] < ap):
        raisons.append(f"aperçu adverse du {e['apercu_txt']} dans la fiche, du {ap:%d/%m %H:%M} en base")
    if genre == "amical" and adversaires and e["apercu"] is None and "| 1er PG |" not in texte:  # 30/12 : le test par place suffit
        raisons.append("liste des adversaires en base, la fiche n'en a aucun : test de défense absent")
    if genre == "amical" and test_attendu is not INCONNU:
        ecrit = test_ecrit(texte)
        if ecrit is not INCONNU and ecrit != (tuple(test_attendu) if test_attendu else None):
            raisons.append(f"{_texte_test(ecrit)} dans la fiche, {_texte_test(test_attendu)} à jouer aujourd'hui")
    return " ; ".join(raisons) or None

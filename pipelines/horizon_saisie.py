"""Règle d'horizon de la saisie d'un match BasketVibe — copie unique (règle N51), lue par :
- passage_quotidien.a_saisir (section « À saisir aujourd'hui » du que-faire) ;
- fiche_ligue_basketvibe et fiche_amical_basketvibe (mention de la ligne « Verrou : … » de la fiche).
Règle (CLAUDE.md règle 3, « un match de demain se prépare aujourd'hui ») : une fiche est à saisir aujourd'hui si son échéance
(verrou) n'est pas passée et tombe aujourd'hui ou demain. 15/12/2026 : le plan prenait 24 h glissantes (ligue du 16/12 19:45 absente
à 15:42) et les fiches écrivaient « à saisir aujourd'hui » sans condition (amical du 17/12 07:45 compris).
Tests : test_horizon_saisie.py.
"""
import datetime as dt


def a_saisir_aujourdhui(echeance, maintenant) -> bool:
    return echeance is not None and maintenant <= echeance and echeance.date() <= maintenant.date() + dt.timedelta(days=1)


def mention(echeance, maintenant) -> str:
    """Fin de la ligne « Verrou : … » d'une fiche ; un autre jour : aucune action reportée, seulement le verrou (règle 3)."""
    if a_saisir_aujourdhui(echeance, maintenant):
        return f"à saisir aujourd'hui {maintenant:%d/%m}"
    return f"hors de la saisie du jour (verrou {echeance:%d/%m %H:%M})" if echeance else "verrou inconnu"

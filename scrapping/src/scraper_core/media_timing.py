"""Fréquence de publication et activité d'une webcam, déduites des dates de ses médias.

Ce module ne connaît aucun site : chaque adaptateur fournit la date du dernier
média et une fonction `exists(date)` qui dit si un média a été publié à cette
minute-là (en pratique une requête HEAD sur l'URL de l'image correspondante).
"""

import logging
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class MediaType(StrEnum):
    """Ce que publie la webcam (valeurs de l'enum `MediaType` du backend)."""

    IMAGE = "IMAGE"  # photos prises à intervalle régulier
    VIDEO = "VIDEO"  # courtes vidéos enregistrées à intervalle régulier
    LIVE = "LIVE"  # direct continu : pas de fréquence


class ActivityStatus(StrEnum):
    """Activité de la webcam selon l'âge de son dernier média (enum `ActivityStatus` du backend)."""

    ACTIVE = "ACTIVE"  # dernier média de moins d'1 jour
    SUSPECTED_INACTIVE = "SUSPECTED_INACTIVE"  # dernier média de 1 à 10 jours
    INACTIVE = "INACTIVE"  # dernier média de plus de 10 jours


SUSPECTED_INACTIVE_AFTER = timedelta(days=1)
INACTIVE_AFTER = timedelta(days=10)

# Écart maximal cherché entre deux médias consécutifs. Au-delà, on considère que la
# webcam s'est arrêtée (nuit, panne) plutôt qu'elle publie à cette fréquence.
MAX_GAP_MINUTES = 120
# Deux écarts « concordent » s'ils diffèrent d'au plus 2 minutes : certaines webcams
# publient à 12:01 ou 11:51 au lieu de 12:00 et 11:50.
TOLERANCE_MINUTES = 2
# Nombre maximal d'écarts mesurés : 2 suffisent s'ils concordent, sinon un 3e départage.
MAX_INTERVALS = 3


def activity_status(last_media_at: datetime, now: datetime) -> ActivityStatus:
    """Classe une webcam selon l'âge de son dernier média."""
    age = now - last_media_at
    if age < SUSPECTED_INACTIVE_AFTER:
        return ActivityStatus.ACTIVE
    if age <= INACTIVE_AFTER:
        return ActivityStatus.SUSPECTED_INACTIVE
    return ActivityStatus.INACTIVE


def _minutes_between(later: datetime, earlier: datetime) -> int:
    return round((later - earlier).total_seconds() / 60)


def find_previous_media(
    exists: Callable[[datetime], bool],
    current: datetime,
    hint_minutes: Optional[int] = None,
    max_gap_minutes: int = MAX_GAP_MINUTES,
) -> Optional[datetime]:
    """Date du média publié avant `current`, ou None si aucun dans `max_gap_minutes`.

    Sans indice, on remonte minute par minute : on trouve ainsi le média précédent
    le plus proche. Avec un indice (l'écart déjà mesuré), on teste d'abord autour de
    `current - indice`, ce qui évite la plupart des requêtes quand la fréquence est
    constante ; si rien n'y est, on revient à la recherche minute par minute.
    """
    if hint_minutes:
        window = range(
            max(1, hint_minutes - TOLERANCE_MINUTES),
            min(max_gap_minutes, hint_minutes + TOLERANCE_MINUTES) + 1,
        )
        for offset in window:
            if exists(current - timedelta(minutes=offset)):
                return current - timedelta(minutes=offset)
    for offset in range(1, max_gap_minutes + 1):
        if hint_minutes and abs(offset - hint_minutes) <= TOLERANCE_MINUTES:
            continue  # déjà testé ci-dessus
        if exists(current - timedelta(minutes=offset)):
            return current - timedelta(minutes=offset)
    return None


def measure_intervals(
    exists: Callable[[datetime], bool],
    last_media_at: datetime,
    max_intervals: int = MAX_INTERVALS,
) -> list[int]:
    """Écarts en minutes entre les derniers médias, du plus récent au plus ancien.

    S'arrête dès que les deux derniers écarts concordent, ou quand aucun média
    précédent n'est trouvé.
    """
    intervals: list[int] = []
    current = last_media_at
    while len(intervals) < max_intervals:
        hint = intervals[-1] if intervals else None
        previous = find_previous_media(exists, current, hint_minutes=hint)
        if previous is None:
            break
        intervals.append(_minutes_between(current, previous))
        current = previous
        if len(intervals) >= 2 and _agree(intervals[-2], intervals[-1]):
            break
    return intervals


def _agree(a: int, b: int) -> bool:
    return abs(a - b) <= TOLERANCE_MINUTES


def refresh_minutes_from(intervals: list[int]) -> Optional[int]:
    """Fréquence retenue : moyenne de deux écarts qui concordent, sinon None.

    Un seul écart ne suffit pas à affirmer que la fréquence est constante.
    """
    for i, a in enumerate(intervals):
        for b in intervals[i + 1 :]:
            if _agree(a, b):
                return round((a + b) / 2)
    return None

from datetime import datetime, timedelta

from scraper_core.media_timing import (
    ActivityStatus,
    activity_status,
    measure_intervals,
    refresh_minutes_from,
)

NOON = datetime(2026, 12, 16, 12, 0)


def published(*times: str):
    """`exists` d'une webcam qui a publié aux heures données (HH:MM, le 16/12/2026)."""
    dates = {datetime.strptime(f"2026-12-16 {t}", "%Y-%m-%d %H:%M") for t in times}
    checked: list[datetime] = []

    def exists(taken_at: datetime) -> bool:
        checked.append(taken_at)
        return taken_at in dates

    exists.checked = checked
    return exists


def test_activity_status_thresholds():
    assert activity_status(NOON, NOON + timedelta(hours=23)) == ActivityStatus.ACTIVE
    assert activity_status(NOON, NOON + timedelta(days=1)) == ActivityStatus.SUSPECTED_INACTIVE
    assert activity_status(NOON, NOON + timedelta(days=10)) == ActivityStatus.SUSPECTED_INACTIVE
    assert activity_status(NOON, NOON + timedelta(days=10, minutes=1)) == ActivityStatus.INACTIVE


def test_constant_interval_is_confirmed_by_a_second_image():
    exists = published("11:30", "11:40", "11:50", "12:00")

    intervals = measure_intervals(exists, NOON)

    assert intervals == [10, 10]
    assert refresh_minutes_from(intervals) == 10
    # 1re mesure : minute par minute (10 requêtes). 2e : autour de l'écart connu,
    # de 8 à 12 min, en commençant par le plus proche (3 requêtes).
    assert len(exists.checked) == 10 + 3


def test_images_a_minute_late_still_agree():
    exists = published("11:41", "11:50", "12:01")

    intervals = measure_intervals(exists, datetime(2026, 12, 16, 12, 1))

    assert intervals == [11, 9]
    assert refresh_minutes_from(intervals) == 10


def test_a_missing_image_is_outvoted_by_a_third_interval():
    exists = published("11:10", "11:20", "11:50", "12:00")  # 11:30 et 11:40 manquent

    intervals = measure_intervals(exists, NOON)

    assert intervals == [10, 30, 10]
    assert refresh_minutes_from(intervals) == 10


def test_a_single_interval_is_not_enough():
    exists = published("08:00", "12:00")  # écart de 4 h : la webcam était arrêtée

    assert measure_intervals(exists, NOON) == []
    assert refresh_minutes_from([30]) is None
    assert refresh_minutes_from([10, 30, 60]) is None

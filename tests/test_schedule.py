from datetime import datetime, timedelta, timezone

from src.schedule import due_checkins

OFFSET = 330
SINCE = "2026-12-01"


def at(date_str, hhmm):
    tz = timezone(timedelta(minutes=OFFSET))
    dt = datetime.strptime(f"{date_str} {hhmm}", "%Y-%m-%d %H:%M").replace(tzinfo=tz)
    return dt.timestamp()


def test_before_five_only_late_evening_of_previous_day():
    got = due_checkins(at("2026-12-10", "04:59"), OFFSET, set(), SINCE)
    assert got == [("evening", "2026-12-09", 1)]


def test_five_oclock_asks_catchup_and_morning():
    got = due_checkins(at("2026-12-10", "05:00"), OFFSET, set(), SINCE)
    assert got == [("evening", "2026-12-09", 1), ("morning", "2026-12-10", 0)]


def test_daytime_nothing_due_when_all_answered():
    done = {("evening", "2026-12-09"), ("morning", "2026-12-10")}
    assert due_checkins(at("2026-12-10", "19:59"), OFFSET, done, SINCE) == []


def test_evening_due_at_twenty():
    done = {("evening", "2026-12-09"), ("morning", "2026-12-10")}
    got = due_checkins(at("2026-12-10", "20:00"), OFFSET, done, SINCE)
    assert got == [("evening", "2026-12-10", 0)]


def test_never_asks_before_install_date():
    got = due_checkins(at("2026-12-10", "05:00"), OFFSET, set(), "2026-12-10")
    assert got == [("morning", "2026-12-10", 0)]
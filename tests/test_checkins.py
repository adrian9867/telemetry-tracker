from datetime import datetime, timedelta, timezone

import sqlite3

import pytest

from src import db
from src.checkins import answered_pairs, get_meta, pending, save_checkin

@pytest.fixture
def con(tmp_path):
    c = db.connect(tmp_path / "test.db")
    db.init(c)
    yield c
    c.close()


def test_saves_a_morning_row(con):
    save_checkin(con, "morning", "2026-12-18", 0,
                 {"sleep_hours": 6.5, "awakenings": 1, "sleepiness": 4}, now=1000.0)
    row = con.execute("SELECT * FROM checkins").fetchone()
    assert row["kind"] == "morning"
    assert row["sleep_hours"] == 6.5
    assert row["fatigue"] is None


def test_same_kind_and_date_twice_is_rejected(con):
    save_checkin(con, "evening", "2026-12-18", 0, {"fatigue": 3}, now=1000.0)
    with pytest.raises(sqlite3.IntegrityError):
        save_checkin(con, "evening", "2026-12-18", 0, {"fatigue": 4}, now=1001.0)


def test_wrong_field_for_kind_is_rejected(con):
    with pytest.raises(ValueError):
        save_checkin(con, "morning", "2026-12-18", 0, {"fatigue": 3})


def test_out_of_range_value_is_rejected(con):
    with pytest.raises(sqlite3.IntegrityError):
        save_checkin(con, "evening", "2026-12-18", 0, {"fatigue": 8}, now=1000.0)


def test_answered_pairs(con):
    save_checkin(con, "morning", "2026-12-18", 0, {"sleepiness": 3}, now=1000.0)
    assert answered_pairs(con) == {("morning", "2026-12-18")}

def test_pending_stores_install_date_and_asks_morning(con):
    tz = timezone(timedelta(minutes=330))
    now = datetime(2026, 12, 18, 9, 0, tzinfo=tz).timestamp()
    assert pending(con, now) == [("morning", "2026-12-18", 0)]
    assert get_meta(con, "install_date", None) == "2026-12-18"
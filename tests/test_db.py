import sqlite3

import pytest

from src import db


def old_database():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE switches (ts REAL NOT NULL, app TEXT NOT NULL)")
    con.execute("CREATE TABLE heartbeat (ts REAL NOT NULL)")
    con.execute("INSERT INTO switches VALUES (1.0, 'chrome.exe')")
    con.commit()
    return con


def columns(con, table):
    return [r[1] for r in con.execute(f"PRAGMA table_info({table})")]

def fresh_database():
    con = sqlite3.connect(":memory:")
    db.init(con)
    return con


def tables(con):
    rows = con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    return {r[0] for r in rows}

def test_migration_adds_column_and_tags_old_rows():
    con = old_database()
    db.migrate(con)
    assert "tracker_version" in columns(con, "switches")
    assert con.execute("SELECT tracker_version FROM switches").fetchone()[0] == "v0.1"
    assert con.execute("PRAGMA user_version").fetchone()[0] == len(db.MIGRATIONS)


def test_migration_is_idempotent():
    con = old_database()
    db.migrate(con)
    db.migrate(con)
    assert con.execute("PRAGMA user_version").fetchone()[0] == len(db.MIGRATIONS)


def test_failed_migration_rolls_back_everything(monkeypatch):
    con = old_database()
    monkeypatch.setattr(
        db,
        "MIGRATIONS",
        [
            [
                "ALTER TABLE heartbeat ADD COLUMN x TEXT",
                "ALTER TABLE no_such_table ADD COLUMN z TEXT",
            ]
        ],
    )
    with pytest.raises(sqlite3.OperationalError):
        db.migrate(con)
    assert "x" not in columns(con, "heartbeat")
    assert con.execute("PRAGMA user_version").fetchone()[0] == 0

def test_fresh_database_reaches_latest_version():
    con = fresh_database()
    assert con.execute("PRAGMA user_version").fetchone()[0] == len(db.MIGRATIONS)
    assert {"meta", "checkins"} <= tables(con)


def test_old_database_upgrades_and_keeps_rows():
    con = old_database()
    db.migrate(con)
    assert {"meta", "checkins"} <= tables(con)
    assert con.execute("SELECT count(*) FROM switches").fetchone()[0] == 1


def test_init_twice_is_safe():
    con = fresh_database()
    db.init(con)
    assert con.execute("PRAGMA user_version").fetchone()[0] == len(db.MIGRATIONS)


VALID = dict(kind="morning", for_date="2026-12-17", answered_at=1.0)


def insert_checkin(con, **changes):
    row = {**VALID, **changes}
    columns_sql = ", ".join(row)
    marks = ", ".join("?" for _ in row)
    con.execute(
        f"INSERT INTO checkins ({columns_sql}) VALUES ({marks})", list(row.values())
    )


@pytest.mark.parametrize(
    "change",
    [
        {"kind": "noon"},
        {"answered_at": 0},
        {"sleepiness": 0},
        {"sleepiness": 10},
        {"fatigue": 0},
        {"fatigue": 8},
        {"workload": 0},
        {"workload": 6},
        {"meeting_hours": -1},
        {"meeting_hours": 13},
        {"sleep_hours": 25},
        {"awakenings": -1},
        {"late": 2},
    ],
)
def test_checkins_rejects_bad_values(change):
    con = fresh_database()
    with pytest.raises(sqlite3.IntegrityError):
        insert_checkin(con, **change)

@pytest.mark.parametrize(
    "change",
    [
        {"sleepiness": 1},
        {"sleepiness": 9},
        {"fatigue": 1},
        {"fatigue": 7},
        {"workload": 1},
        {"workload": 5},
        {"meeting_hours": 0},
        {"meeting_hours": 12},
    ],
)
def test_checkins_accepts_scale_limits(change):
    con = fresh_database()
    insert_checkin(con, **change)

def test_checkins_rejects_duplicate_kind_and_date():
    con = fresh_database()
    insert_checkin(con)
    with pytest.raises(sqlite3.IntegrityError):
        insert_checkin(con)


def test_checkins_allows_empty_answers():
    con = fresh_database()
    insert_checkin(con)
    row = con.execute("SELECT sleepiness, fatigue, late FROM checkins").fetchone()
    assert row == (None, None, 0)


def test_failed_migration_rolls_back_created_table(monkeypatch):
    con = old_database()
    monkeypatch.setattr(
        db,
        "MIGRATIONS",
        [
            [
                "CREATE TABLE meta (key TEXT PRIMARY KEY) STRICT",
                "ALTER TABLE no_such_table ADD COLUMN z TEXT",
            ]
        ],
    )
    with pytest.raises(sqlite3.OperationalError):
        db.migrate(con)
    assert "meta" not in tables(con)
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


def test_migration_adds_column_and_tags_old_rows():
    con = old_database()
    db.migrate(con)
    assert "tracker_version" in columns(con, "switches")
    assert con.execute("SELECT tracker_version FROM switches").fetchone()[0] == "v0.1"
    assert con.execute("PRAGMA user_version").fetchone()[0] == 1


def test_migration_is_idempotent():
    con = old_database()
    db.migrate(con)
    db.migrate(con)
    assert con.execute("PRAGMA user_version").fetchone()[0] == 1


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
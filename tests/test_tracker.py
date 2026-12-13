import sqlite3

import pytest

from src.tracker import StateMachine, VERSION, classify, flush


@pytest.mark.parametrize(
    "app, idle, locked, expected",
    [
        ("chrome.exe", 10, False, "chrome.exe"),
        ("chrome.exe", 400, False, "__IDLE__"),
        (None, 400, False, "__IDLE__"),
        (None, 5, False, "__UNKNOWN__"),
        ("chrome.exe", 0, True, "__LOCKED__"),
        ("LockApp.exe", 999, False, "__LOCKED__"),
        ("chrome.exe", 299, False, "chrome.exe"),
        ("chrome.exe", 300, False, "__IDLE__"),
    ],
)
def test_classify(app, idle, locked, expected):
    assert classify(app, idle, locked) == expected


def test_first_reading_writes_a_row():
    sm = StateMachine(1000)
    assert sm.step(1001, "chrome.exe", 0, False) == [(1001, "chrome.exe", VERSION)]


def test_same_app_writes_nothing():
    sm = StateMachine(1000)
    sm.step(1001, "chrome.exe", 0, False)
    assert sm.step(1002, "chrome.exe", 0, False) == []


def test_app_change_writes_a_row():
    sm = StateMachine(1000)
    sm.step(1001, "chrome.exe", 0, False)
    assert sm.step(1002, "firefox.exe", 0, False) == [(1002, "firefox.exe", VERSION)]


def test_locked_beats_app():
    sm = StateMachine(1000)
    assert sm.step(1001, "chrome.exe", 0, True) == [(1001, "__LOCKED__", VERSION)]


def test_lockapp_counts_as_locked():
    sm = StateMachine(1000)
    assert sm.step(1001, "LockApp.exe", 0, False) == [(1001, "__LOCKED__", VERSION)]


def test_idle_row_is_back_dated_to_last_input():
    sm = StateMachine(1000)
    sm.step(1001, "chrome.exe", 0, False)
    written = []
    # last input at t=1010, so idle grows by 1 s per second after that
    for t in range(1002, 1311):
        written += sm.step(t, "chrome.exe", max(0, t - 1010), False)
    assert written == [(1010, "__IDLE__", VERSION)]


def test_idle_timestamp_never_goes_before_previous_row():
    sm = StateMachine(1000)
    sm.step(1001, "chrome.exe", 0, False)
    assert sm.step(1002, "chrome.exe", 500, False) == [(1001, "__IDLE__", VERSION)]


def test_gap_is_written_at_last_sign_of_life():
    sm = StateMachine(1000)
    sm.step(1001, "chrome.exe", 0, False)
    rows = sm.step(1101, "chrome.exe", 0, False)
    assert rows == [(1001, "__GAP__", VERSION), (1101, "chrome.exe", VERSION)]


def test_short_pause_is_not_a_gap():
    sm = StateMachine(1000)
    sm.step(1001, "chrome.exe", 0, False)
    assert sm.step(1030, "chrome.exe", 0, False) == []


def make_db():
    con = sqlite3.connect(":memory:")
    con.execute(
        "CREATE TABLE switches (ts REAL NOT NULL, app TEXT NOT NULL, "
        "tracker_version TEXT NOT NULL)"
    )
    return con


def test_flush_writes_and_empties_pending():
    con = make_db()
    pending = [(1.0, "a", VERSION), (2.0, "b", VERSION)]
    flush(con, pending)
    assert pending == []
    assert con.execute("SELECT COUNT(*) FROM switches").fetchone()[0] == 2


def test_flush_keeps_rows_when_write_fails():
    con = sqlite3.connect(":memory:")  # no table, so the INSERT must fail
    pending = [(1.0, "a", VERSION)]
    flush(con, pending)
    assert pending == [(1.0, "a", VERSION)]
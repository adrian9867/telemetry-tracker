import csv
import sqlite3

from src import db, export


def fresh_database():
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    db.init(con)
    return con


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


def test_export_table_writes_header_and_rows(tmp_path):
    con = fresh_database()
    con.execute(
        "INSERT INTO switches (ts, app, tracker_version) VALUES (1.0, 'chrome.exe', 'v0.2')"
    )
    count = export.export_table(con, "switches", export.TABLES["switches"], "P01", tmp_path)
    rows = read_csv(tmp_path / "switches.csv")
    assert count == 1
    assert rows[0] == ["participant", "ts", "app", "tracker_version"]
    assert rows[1] == ["P01", "1.0", "chrome.exe", "v0.2"]


def test_export_leaves_out_the_id_column(tmp_path):
    con = fresh_database()
    con.execute(
        "INSERT INTO checkins (kind, for_date, answered_at) VALUES ('morning', '2026-12-17', 1.0)"
    )
    export.export_table(con, "checkins", export.TABLES["checkins"], "P01", tmp_path)
    assert "id" not in read_csv(tmp_path / "checkins.csv")[0]


def test_app_name_with_comma_stays_one_field(tmp_path):
    con = fresh_database()
    con.execute(
        "INSERT INTO switches (ts, app, tracker_version) VALUES (1.0, 'a,b.exe', 'v0.2')"
    )
    export.export_table(con, "switches", export.TABLES["switches"], "P01", tmp_path)
    assert read_csv(tmp_path / "switches.csv")[1][2] == "a,b.exe"


def test_participant_code_unset_then_set():
    con = fresh_database()
    assert export.participant_code(con) == "unset"
    con.execute("INSERT INTO meta VALUES ('participant_code', 'P07')")
    assert export.participant_code(con) == "P07"
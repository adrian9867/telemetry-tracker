import csv
from pathlib import Path

from src import db

EXPORT_DIR = Path("data/export")

TABLES = {
    "switches": ["ts", "app", "tracker_version"],
    "heartbeat": ["ts"],
    "checkins": [
        "kind", "for_date", "answered_at", "late",
        "sleep_hours", "awakenings", "sleepiness", "fatigue",
        "meeting_hours", "workload",
    ],
}


def participant_code(con):
    row = con.execute(
        "SELECT value FROM meta WHERE key = 'participant_code'"
    ).fetchone()
    return row["value"] if row else "unset"


def export_table(con, table, columns, code, out_dir):
    path = out_dir / f"{table}.csv"
    rows = con.execute(f"SELECT {', '.join(columns)} FROM {table} ORDER BY rowid")
    count = 0
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["participant"] + columns)
        for row in rows:
            writer.writerow([code] + list(row))
            count += 1
    return count


def main():
    con = db.connect()
    db.init(con)
    code = participant_code(con)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    for table, columns in TABLES.items():
        count = export_table(con, table, columns, code, EXPORT_DIR)
        print(f"{table}: {count} rows -> {EXPORT_DIR / (table + '.csv')}")
    con.close()


if __name__ == "__main__":
    main()
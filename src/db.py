import sqlite3
from pathlib import Path

DB_PATH = Path("data/telemetry.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS switches (
    ts  REAL NOT NULL CHECK (ts > 0),
    app TEXT NOT NULL CHECK (length(app) > 0)
) STRICT;
CREATE TABLE IF NOT EXISTS heartbeat (
    ts REAL NOT NULL CHECK (ts > 0)
) STRICT;
CREATE INDEX IF NOT EXISTS idx_switches_ts  ON switches(ts);
CREATE INDEX IF NOT EXISTS idx_heartbeat_ts ON heartbeat(ts);
"""

MIGRATIONS = [
    [
        "ALTER TABLE switches ADD COLUMN tracker_version TEXT NOT NULL DEFAULT 'v0.1'",
    ],
    [   # migration 2: participant info + daily check-ins
        """CREATE TABLE meta (
            key   TEXT PRIMARY KEY,
            value TEXT NOT NULL
        ) STRICT""",
        """CREATE TABLE checkins (
            id          INTEGER PRIMARY KEY,
            kind        TEXT NOT NULL CHECK (kind IN ('morning', 'evening')),
            for_date    TEXT NOT NULL,
            answered_at REAL NOT NULL CHECK (answered_at > 0),
            late        INTEGER NOT NULL DEFAULT 0 CHECK (late IN (0, 1)),
            sleepiness  INTEGER CHECK (sleepiness BETWEEN 0 AND 10),
            sleep_hours REAL    CHECK (sleep_hours BETWEEN 0 AND 24),
            awakenings  INTEGER CHECK (awakenings >= 0),
            fatigue     INTEGER CHECK (fatigue BETWEEN 0 AND 10),
            UNIQUE (kind, for_date)
        ) STRICT""",
    ],
    [   # migration 3: KSS 1-9, Samn-Perelli 1-7, meetings, workload
        "DROP TABLE checkins",
        """CREATE TABLE checkins (
            id          INTEGER PRIMARY KEY,
            kind        TEXT NOT NULL CHECK (kind IN ('morning', 'evening')),
            for_date    TEXT NOT NULL,
            answered_at REAL NOT NULL CHECK (answered_at > 0),
            late        INTEGER NOT NULL DEFAULT 0 CHECK (late IN (0, 1)),
            sleep_hours REAL    CHECK (sleep_hours BETWEEN 0 AND 24),
            awakenings  INTEGER CHECK (awakenings >= 0),
            sleepiness  INTEGER CHECK (sleepiness BETWEEN 1 AND 9),
            fatigue     INTEGER CHECK (fatigue BETWEEN 1 AND 7),
            meetings    INTEGER CHECK (meetings >= 0),
            workload    INTEGER CHECK (workload BETWEEN 1 AND 5),
            UNIQUE (kind, for_date)
        ) STRICT""",
    ],
    [   # migration 4: meeting hours replace the meeting count
        "ALTER TABLE checkins ADD COLUMN meeting_hours REAL "
        "CHECK (meeting_hours BETWEEN 0 AND 12)",
        "ALTER TABLE checkins DROP COLUMN meetings",
    ],
]


def migrate(con):
    current = con.execute("PRAGMA user_version").fetchone()[0]
    for number, statements in enumerate(MIGRATIONS, start=1):
        if number <= current:
            continue
        try:
            con.execute("BEGIN")
            for sql in statements:
                con.execute(sql)
            con.execute(f"PRAGMA user_version = {number}")
            con.commit()
        except Exception:
            con.rollback()
            raise
        
def connect(path: Path = DB_PATH) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=15)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    return con

def init(con: sqlite3.Connection) -> None:
    con.executescript(SCHEMA)
    migrate(con)
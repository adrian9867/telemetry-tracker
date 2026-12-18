import time
from datetime import datetime, timedelta, timezone

from src.schedule import WORK_DAY_START_HOUR, due_checkins

FIELDS = {
    "morning": ("sleep_hours", "awakenings", "sleepiness"),
    "evening": ("fatigue", "meeting_hours", "workload"),
}


def save_checkin(con, kind, for_date, late, answers, now=None):
    if kind not in FIELDS:
        raise ValueError(f"unknown kind: {kind}")
    unknown = set(answers) - set(FIELDS[kind])
    if unknown:
        raise ValueError(f"unexpected answers: {sorted(unknown)}")
    columns = ["kind", "for_date", "answered_at", "late"] + list(answers)
    stamp = now if now is not None else time.time()
    values = [kind, for_date, stamp, late] + list(answers.values())
    marks = ", ".join("?" * len(columns))
    con.execute(
        f"INSERT INTO checkins ({', '.join(columns)}) VALUES ({marks})", values
    )
    con.commit()


def answered_pairs(con):
    rows = con.execute("SELECT kind, for_date FROM checkins")
    return {(row["kind"], row["for_date"]) for row in rows}


def get_meta(con, key, default):
    row = con.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_meta(con, key, value):
    con.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (key, value))
    con.commit()


def pending(con, now):
    offset = int(get_meta(con, "tz_offset_min", "330"))
    if get_meta(con, "install_date", None) is None:
        local = datetime.fromtimestamp(now, timezone(timedelta(minutes=offset)))
        first_day = (local - timedelta(hours=WORK_DAY_START_HOUR)).date()
        set_meta(con, "install_date", first_day.isoformat())
    since = get_meta(con, "install_date", "")
    return due_checkins(now, offset, answered_pairs(con), since)
import time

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
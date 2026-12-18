from datetime import datetime, timedelta, timezone

WORK_DAY_START_HOUR = 5
EVENING_HOUR = 20


def due_checkins(now_utc, offset_min, answered, since):
    local = datetime.fromtimestamp(now_utc, timezone(timedelta(minutes=offset_min)))
    work_day = (local - timedelta(hours=WORK_DAY_START_HOUR)).date()
    yesterday = work_day - timedelta(days=1)
    due = []

    def wanted(kind, day):
        key = day.isoformat()
        return key >= since and (kind, key) not in answered

    if local.hour >= WORK_DAY_START_HOUR:
        if wanted("evening", yesterday):
            due.append(("evening", yesterday.isoformat(), 1))
        if wanted("morning", work_day):
            due.append(("morning", work_day.isoformat(), 0))
        if local.hour >= EVENING_HOUR and wanted("evening", work_day):
            due.append(("evening", work_day.isoformat(), 0))
    else:
        if wanted("evening", work_day):
            due.append(("evening", work_day.isoformat(), 1))
    return due
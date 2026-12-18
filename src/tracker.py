import logging
import sqlite3
import time
from datetime import datetime, timedelta, timezone

from src.schedule import WORK_DAY_START_HOUR, due_checkins
from logging.handlers import RotatingFileHandler
from pathlib import Path

from src import db
from src.checkins import pending
from src.launcher import launch_popup, should_check
from src.providers import (
    acquire_single_instance,
    foreground_process,
    idle_seconds,
    is_locked,
)

VERSION = "v0.2"
POLL_SECONDS = 1
HEARTBEAT_SECONDS = 60
IDLE_THRESHOLD = 300
GAP_THRESHOLD = 30

LOG_DIR = Path(__file__).resolve().parent.parent / "data" / "logs"
log = logging.getLogger("tracker")


def setup_logging():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        LOG_DIR / "tracker.log",
        maxBytes=1_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    )
    log.addHandler(handler)
    log.setLevel(logging.INFO)


def classify(app, idle_s, locked):
    if locked or app == "LockApp.exe":
        return "__LOCKED__"
    if idle_s >= IDLE_THRESHOLD:
        return "__IDLE__"
    if app is None:
        return "__UNKNOWN__"
    return app


class StateMachine:
    def __init__(self, now):
        self.last_state = None
        self.last_ts = 0.0
        self.last_loop = now

    def step(self, now, app, idle, locked):
        rows = []

        if now - self.last_loop > GAP_THRESHOLD:
            rows.append((self.last_loop, "__GAP__", VERSION))
            self.last_state = "__GAP__"
            self.last_ts = self.last_loop
            log.info("gap of %.0f s detected", now - self.last_loop)
        self.last_loop = now

        state = classify(app, idle, locked)

        ts = now
        if state == "__IDLE__":
            ts = max(now - idle, self.last_ts)

        if state != self.last_state:
            rows.append((ts, state, VERSION))
            self.last_state = state
            self.last_ts = ts

        return rows


def flush(con, pending):
    if not pending:
        return
    try:
        with con:
            con.executemany(
                "INSERT INTO switches(ts, app, tracker_version) VALUES (?, ?, ?)",
                pending,
            )
        pending.clear()
    except sqlite3.Error:
        log.exception("write failed, %d rows waiting", len(pending))


def main():
    setup_logging()
    log.info("tracker starting")

    handle, already_running = acquire_single_instance()
    if already_running:
        log.warning("another tracker is already running, exiting")
        return

    con = db.connect()
    db.init(con)

    pending_rows = []
    machine = StateMachine(time.time())
    last_heartbeat = 0.0
    popup = None
    last_closed = None
    last_check = time.time()

    try:
        while True:
            now = time.time()

            rows = machine.step(
                now, foreground_process(), idle_seconds(), is_locked()
            )
            pending_rows.extend(rows)
            flush(con, pending_rows)

            if now - last_heartbeat >= HEARTBEAT_SECONDS:
                try:
                    with con:
                        con.execute(
                            "INSERT INTO heartbeat(ts) VALUES (?)", (now,)
                        )
                    last_heartbeat = now
                except sqlite3.Error:
                    log.exception("heartbeat write failed")

            if popup is not None and popup.poll() is not None:
                popup = None
                last_closed = now

            state = machine.last_state
            active = state is not None and not state.startswith("__")
            if should_check(now, last_check, popup is not None, last_closed, active):
                last_check = now
                try:
                    if pending(con, now):
                        popup = launch_popup()
                        if popup is None:
                            last_closed = now
                except Exception:
                    log.exception("check-in check failed")

            time.sleep(POLL_SECONDS)
    except KeyboardInterrupt:
        log.info("stopped by Ctrl+C")
    except Exception:
        log.exception("tracker crashed")
        raise
    finally:
        flush(con, pending_rows)
        con.close()
        log.info("tracker stopped")

if __name__ == "__main__":
    main()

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
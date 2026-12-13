import logging
import sqlite3
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

from src import db
from src.providers import acquire_single_instance, foreground_process, idle_seconds, is_locked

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


def flush(con, pending):
    if not pending:
        return
    try:
        with con:
            con.executemany(
                "INSERT INTO switches(ts, app) VALUES (?, ?)", pending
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

    pending = []
    last_state = None
    last_ts = 0.0
    last_heartbeat = 0.0
    last_loop = time.time()

    try:
        while True:
            now = time.time()

            if now - last_loop > GAP_THRESHOLD:
                pending.append((last_loop, "__GAP__"))
                last_state = "__GAP__"
                last_ts = last_loop
                log.info("gap of %.0f s detected", now - last_loop)
            last_loop = now

            idle = idle_seconds()
            state = classify(foreground_process(), idle, is_locked())

            ts = now
            if state == "__IDLE__":
                ts = max(now - idle, last_ts)

            if state != last_state:
                pending.append((ts, state))
                last_state = state
                last_ts = ts

            flush(con, pending)

            if now - last_heartbeat >= HEARTBEAT_SECONDS:
                try:
                    with con:
                        con.execute(
                            "INSERT INTO heartbeat(ts) VALUES (?)", (now,)
                        )
                    last_heartbeat = now
                except sqlite3.Error:
                    log.exception("heartbeat write failed")

            time.sleep(POLL_SECONDS)
    except KeyboardInterrupt:
        log.info("stopped by Ctrl+C")
    except Exception:
        log.exception("tracker crashed")
        raise
    finally:
        flush(con, pending)
        con.close()
        log.info("tracker stopped")


if __name__ == "__main__":
    main()
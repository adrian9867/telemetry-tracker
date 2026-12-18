import logging
import subprocess
import sys
from pathlib import Path

CHECK_EVERY = 60
RETRY_AFTER = 1800

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LOG_DIR = PROJECT_ROOT / "data" / "logs"
log = logging.getLogger("tracker")


def should_check(now, last_check, popup_running, last_closed, active):
    if popup_running or not active:
        return False
    if now - last_check < CHECK_EVERY:
        return False
    if last_closed is not None and now - last_closed < RETRY_AFTER:
        return False
    return True


def launch_popup():
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        with open(LOG_DIR / "popup.log", "a", encoding="utf-8") as err:
            return subprocess.Popen(
                [sys.executable, "-m", "src.popup"],
                cwd=PROJECT_ROOT,
                stdout=subprocess.DEVNULL,
                stderr=err,
                creationflags=flags,
            )
    except OSError:
        log.exception("could not start the check-in popup")
        return None
import os
import re
import subprocess
import sys
import venv
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / "venv"
PYTHON = VENV / "Scripts" / "python.exe"
PYTHONW = VENV / "Scripts" / "pythonw.exe"
REQUIRED_PYTHON = (3, 14)

def step(text):
    print(f"\n== {text}")


def make_venv():
    if PYTHON.exists():
        print("venv already exists, keeping it")
        return
    venv.create(VENV, with_pip=True)


def install_requirements():
    subprocess.run(
        [str(PYTHON), "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")],
        check=True,
    )


def ask_participant_code(con, get_meta, set_meta):
    existing = get_meta(con, "participant_code", None)
    if existing:
        print(f"participant code already set: {existing}")
        return
    while True:
        code = input("Participant code (given to you by Anoj): ").strip()
        if re.fullmatch(r"[A-Za-z0-9-]{2,20}", code):
            break
        print("Use 2 to 20 letters, digits or dashes.")
    set_meta(con, "participant_code", code)


def save_timezone(con, set_meta):
    offset = int(datetime.now().astimezone().utcoffset().total_seconds() // 60)
    set_meta(con, "tz_offset_min", str(offset))
    print(f"timezone offset saved: {offset} minutes from UTC")


def register_autostart():
    startup = (Path(os.environ["APPDATA"]) / "Microsoft" / "Windows"
               / "Start Menu" / "Programs" / "Startup")
    script = startup / "telemetry-tracker.cmd"
    script.write_text(
        "@echo off\n"
        f'cd /d "{ROOT}"\n'
        f'start "" "{PYTHONW}" -m src.tracker\n',
        encoding="utf-8",
    )
    print(f"autostart added: {script}")


def start_tracker():
    flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NO_WINDOW
    subprocess.Popen([str(PYTHONW), "-m", "src.tracker"], cwd=ROOT,
                     creationflags=flags, close_fds=True)


def main():
    if sys.version_info[:2] != REQUIRED_PYTHON:
        found = ".".join(map(str, sys.version_info[:2]))
        print(f"This installer needs Python 3.14, but this is Python {found}.")
        sys.exit(1)
    if sys.platform != "win32":
        print("This installer supports Windows only for now.")
        sys.exit(1)
    os.chdir(ROOT)

    step("1/5 Creating the virtual environment")
    make_venv()

    step("2/5 Installing the required packages")
    install_requirements()

    step("3/5 Setting up your participant details")
    from src import db
    from src.checkins import get_meta, set_meta
    con = db.connect()
    db.init(con)
    ask_participant_code(con, get_meta, set_meta)
    save_timezone(con, set_meta)
    con.close()

    step("4/5 Starting automatically when you log in")
    register_autostart()

    step("5/5 Starting the tracker now")
    start_tracker()
    print("\nDone. The tracker runs quietly in the background.")


if __name__ == "__main__":
    main()
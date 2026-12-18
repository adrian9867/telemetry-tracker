import os
import shutil
import sys
import time
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def stop_tracker():
    found = []
    for proc in psutil.process_iter(["cmdline"]):
        try:
            cmd = " ".join(proc.info["cmdline"] or [])
            if "src.tracker" in cmd or "src.popup" in cmd:
                if Path(proc.cwd()) == ROOT:
                    found.append(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    for proc in found:
        try:
            proc.terminate()
        except psutil.NoSuchProcess:
            pass
    psutil.wait_procs(found, timeout=5)
    return len(found)


def remove_autostart():
    startup = (Path(os.environ["APPDATA"]) / "Microsoft" / "Windows"
               / "Start Menu" / "Programs" / "Startup")
    script = startup / "telemetry-tracker.cmd"
    if script.exists():
        script.unlink()
        print("auto-start removed")
    else:
        print("no auto-start file found")


def main():
    if sys.platform != "win32":
        print("This uninstaller supports Windows only.")
        sys.exit(1)

    print("Stopping the tracker...")
    count = stop_tracker()
    print(f"stopped {count} process(es)")
    time.sleep(1)

    remove_autostart()

    answer = input("Also delete your recorded data on this computer? "
                   "Type yes to delete, anything else keeps it: ").strip().lower()
    if answer == "yes":
        shutil.rmtree(DATA, ignore_errors=True)
        print("data deleted")
    else:
        print("data kept in the data folder")

    print("\nDone. You can now delete this folder if you like.")


if __name__ == "__main__":
    main()
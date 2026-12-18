import sys
import time
import tkinter as tk
from datetime import datetime, timedelta, timezone

from src import db
from src.checkins import answered_pairs, save_checkin
from src.schedule import WORK_DAY_START_HOUR, due_checkins

KSS = {
    1: "Extremely alert", 2: "Very alert", 3: "Alert", 4: "Rather alert",
    5: "Neither alert nor sleepy", 6: "Some signs of sleepiness",
    7: "Sleepy, but no effort to keep awake",
    8: "Sleepy, some effort to keep awake",
    9: "Very sleepy, great effort to keep awake, fighting sleep",
}
SAMN_PERELLI = {
    1: "Fully alert, wide awake", 2: "Very lively, responsive, but not at peak",
    3: "Okay, somewhat fresh", 4: "A little tired, less than fresh",
    5: "Moderately tired, let down",
    6: "Extremely tired, very difficult to concentrate",
    7: "Completely exhausted, unable to function",
}
WORKLOAD = {
    1: "Very light day", 2: "Light day", 3: "Normal day",
    4: "Demanding day", 5: "Extremely demanding day",
}
def hours_text(v):
    if v >= 4:
        return "4 hours or more"
    return f"{v:g} hour" if v == 1 else f"{v:g} hours"

QUESTIONS = {
    "morning": [
        ("sleep_hours", "How many hours did you sleep last night?",
         ("slider", 0, 12, 0.5, lambda v: f"{v:g} hours")),
        ("awakenings", "How many times did you wake up during the night?",
         ("buttons", [("0", 0), ("1", 1), ("2", 2), ("3+", 3)])),
        ("sleepiness", "How sleepy are you right now?",
         ("slider", 1, 9, 1, lambda v: f"{int(v)} - {KSS[int(v)]}")),
    ],
    "evening": [
        ("fatigue", "How tired are you right now?",
         ("slider", 1, 7, 1, lambda v: f"{int(v)} - {SAMN_PERELLI[int(v)]}")),
                ("meeting_hours", "Did you have meetings or calls today?",
         ("yesno_hours", 0.5, 4, 0.5, hours_text)),
        ("workload", "How demanding was today's work?",
         ("slider", 1, 5, 1, lambda v: f"{int(v)} - {WORKLOAD[int(v)]}")),
    ],
}


def add_slider(parent, low, high, step, describe):
    scale = tk.Scale(parent, from_=low, to=high, resolution=step,
                     orient="horizontal", length=440, showvalue=False)
    scale.pack(anchor="w")
    caption = tk.Label(parent, text="Move the slider to answer", fg="gray")
    caption.pack(anchor="w")
    state = {"value": None}

    def touched(event=None):
        state["value"] = scale.get()
        caption.config(text=describe(state["value"]), fg="black")

    scale.bind("<B1-Motion>", touched)
    scale.bind("<ButtonRelease-1>", touched)
    scale.bind("<KeyRelease>", touched)
    return lambda: state["value"]


def add_buttons(parent, options):
    var = tk.IntVar(value=-1)
    row = tk.Frame(parent)
    row.pack(anchor="w")
    for text, value in options:
        tk.Radiobutton(row, text=text, value=value, variable=var,
                       indicatoron=False, width=6, pady=8).pack(side="left", padx=3)
    return lambda: var.get() if var.get() >= 0 else None

def add_yes_then_hours(parent, low, high, step, describe):
    box = tk.Frame(parent)
    box.pack(anchor="w")
    choice = tk.IntVar(value=-1)
    row = tk.Frame(box)
    row.pack(anchor="w")

    hours_frame = tk.Frame(box)
    tk.Label(hours_frame, text="About how many hours in total?").pack(
        anchor="w", pady=(10, 2))
    get_hours = add_slider(hours_frame, low, high, step, describe)

    def on_choice():
        if choice.get() == 1:
            hours_frame.pack(anchor="w")
        else:
            hours_frame.pack_forget()

    for text, value in (("No", 0), ("Yes", 1)):
        tk.Radiobutton(row, text=text, value=value, variable=choice,
                       indicatoron=False, width=6, pady=8,
                       command=on_choice).pack(side="left", padx=3)

    def answer():
        if choice.get() == -1:
            return None
        if choice.get() == 0:
            return 0
        return get_hours()

    return answer

def ask(kind, for_date, late):
    root = tk.Tk()
    root.title("Daily check-in")
    root.attributes("-topmost", True)
    frame = tk.Frame(root, padx=24, pady=16)
    frame.pack()

    if kind == "morning":
        title = "Good morning"
    elif late:
        title = f"Evening check-in for {for_date} (missed)"
    else:
        title = "End-of-day check-in"
    tk.Label(frame, text=title, font=("Segoe UI", 14, "bold")).pack(anchor="w")
    if late:
        tk.Label(frame, text="Think back to that evening.", fg="gray").pack(anchor="w")

    getters = {}
    for name, text, spec in QUESTIONS[kind]:
        tk.Label(frame, text=text, font=("Segoe UI", 11, "bold")).pack(
            anchor="w", pady=(14, 4))
        if spec[0] == "slider":
            getters[name] = add_slider(frame, *spec[1:])
        elif spec[0] == "yesno_hours":
            getters[name] = add_yes_then_hours(frame, *spec[1:])
        else:
            getters[name] = add_buttons(frame, spec[1])

    result = {"answers": None}
    buttons = tk.Frame(frame)
    buttons.pack(anchor="e", pady=(18, 0))
    tk.Button(buttons, text="Not now", width=10, command=root.destroy).pack(
        side="left", padx=6)

    def save():
        result["answers"] = {name: get() for name, get in getters.items()}
        root.destroy()

    save_button = tk.Button(buttons, text="Save", width=10, state="disabled",
                            command=save)
    save_button.pack(side="left")

    def refresh():
        done = all(get() is not None for get in getters.values())
        save_button.config(state="normal" if done else "disabled")
        root.after(200, refresh)

    refresh()
    root.mainloop()
    return result["answers"]


def get_meta(con, key, default):
    row = con.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_meta(con, key, value):
    con.execute("INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", (key, value))
    con.commit()


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--demo":
        print(ask(sys.argv[2], "demo", 0))
        return

    con = db.connect()
    db.init(con)
    offset = int(get_meta(con, "tz_offset_min", "330"))
    now = time.time()
    if get_meta(con, "install_date", None) is None:
        local = datetime.fromtimestamp(now, timezone(timedelta(minutes=offset)))
        first_day = (local - timedelta(hours=WORK_DAY_START_HOUR)).date()
        set_meta(con, "install_date", first_day.isoformat())
    since = get_meta(con, "install_date", "")

    for kind, for_date, late in due_checkins(now, offset, answered_pairs(con), since):
        answers = ask(kind, for_date, late)
        if answers is None:
            break
        save_checkin(con, kind, for_date, late, answers)
    con.close()


if __name__ == "__main__":
    main()
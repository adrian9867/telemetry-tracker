# Telemetry Tracker

A small tool I'm building for my Level 3 project at the University of Moratuwa (BSc IT & Management). It quietly notes which program you're using, and twice a day it asks a few quick questions about how sleepy or tired you feel. The question I want to explore is whether the first can tell us anything about the second.

To be upfront: this is a **feasibility study**, not a fatigue detector. With one person (me) and maybe a couple of friends, the honest best result is "here is whether the signal looks worth studying further". "I found no link, and here is why" would also be a fine result.

## What it records

- The name of the program in front of you (for example `firefox.exe`), and when it changes
- Whether you were idle (no keyboard or mouse for 5 minutes), locked, or the computer was asleep
- A tiny "I'm still running" mark once a minute, so gaps are visible
- Your answers to the daily questions

## What it does NOT record

Window titles, web addresses, file names, anything you type, screenshots. Only the program name. Even so, a program name can say something about you (a game, a torrent client, an installer), which is why you get to read the export before you send anything (see below).

## The daily questions

You tick or slide, you never type.

- **Morning:** hours slept, how many times you woke up, and how sleepy you feel right now (1 to 9)
- **Evening (from 8 pm):** how tired you feel right now (1 to 7), whether you had meetings or calls and roughly how many hours, and how demanding the day was (1 to 5)

If you close the window with "Not now", it asks again about 30 minutes later. If your computer was off at 8 pm, the evening question is asked the next morning and marked as late.

## Install (Windows only for now)

1. Install **Python 3.14** from python.org (keep the "py launcher" option ticked). Other versions may not work, because the packages I pinned were tested on 3.14.
2. Unzip the project into a folder you will keep, like Documents. Don't use Downloads, and don't move it afterwards: the auto-start remembers the folder.
3. Double-click `install.bat`. It sets everything up, asks for a participant code, and starts the tracker. You need internet for this step.

After that it starts by itself every time you log in and runs quietly in the background.

## Where your data lives

Everything is stored in one file on your own computer (`data/telemetry.db`). There is no server, and nothing is sent anywhere.

## Exporting your data

Double-click `export.bat`. It creates three CSV files in `data/export/`. Open them in Notepad or Excel and look through them. If there is a program you don't want me to see, replace its name with `private` (don't delete rows, because the timing still matters).

## Uninstalling

Double-click `uninstall.bat`. It stops the tracker, removes the auto-start, and asks whether you also want your recorded data deleted. After that you can delete the project folder.

## For friends who are trying it: please read

- It's completely voluntary, and you can stop any time.
- The data stays on your computer. You decide later whether to share it, and what to hide first.
- I'm still checking with my university whether I need formal approval before using anyone else's data. Until that is clear, **nothing gets sent to me**, and you are only testing the software.
- You're identified by a participant code, never by name.

## How it's built

- A tracker loop reads the foreground program once a second and writes a row only when something changes. It has a small state machine (active, idle, locked, unknown, gap).
- SQLite database with numbered migrations, so the schema can change without losing data.
- A buffered writer that retries if a write fails, and a lock so only one copy runs.
- The check-in window is a tkinter popup started as a **separate process**, so if it ever crashes the tracker keeps recording.
- 69 automated tests (`pytest`).

## Known limitations

- Windows only. Linux support is something I might add later.
- Very small sample, so anything I find is an association, not proof of cause. A slow day can simply be an easy day, a holiday, or bad internet.
- "Browser" is one big category: I can't tell work from YouTube, because I don't read window titles.
- Tiredness ratings are self-reported and noisy.
- The timezone is saved once at install.

## Project layout

- `src/tracker.py`: the main loop
- `src/providers.py`: reads the foreground program, idle time and lock state from Windows
- `src/db.py`: database and migrations
- `src/schedule.py`: decides which questions are due
- `src/checkins.py`: saves answers
- `src/popup.py`, `src/launcher.py`: the question window and how it's started
- `src/export.py`: CSV export

## Running the tests (for developers)

    pip install -r requirements-dev.txt
    python -m pytest

## Not done yet

A data pipeline, a dashboard, GitHub commit times and calendar integration are planned, but none of them exist yet.

## Sources for the scales

- Åkerstedt & Gillberg (1990), Karolinska Sleepiness Scale
- Samn & Perelli (1982), the 7-point fatigue scale

The wording of the "how demanding was today" question is my own and isn't from a published scale.
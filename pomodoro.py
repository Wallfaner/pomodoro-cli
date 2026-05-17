#!/usr/bin/env python3
import curses
import time
import subprocess
import json
import os
import sys
import signal

WORK_MINUTES = 25
SHORT_BREAK = 5
LONG_BREAK = 15
SESSIONS_BEFORE_LONG = 4

STATS_FILE = os.path.join(os.path.dirname(__file__), ".pomodoro_stats.json")

TOMATO = r"""
    )  (
   (   ) )
    ) ( (
  _______)_
 .-'---------|
/ '.       .' \
|   '.   .'   |
|     '.'     |
|      .      |
|             |
 '.         .'
   '-.....-'
"""

COFFEE = r"""
    ( (
     ) )
  ._______.
  |       |]
  \       /
   '-----'
"""

def load_stats():
    if os.path.exists(STATS_FILE):
        with open(STATS_FILE) as f:
            return json.load(f)
    return {"total_sessions": 0, "total_minutes": 0}

def save_stats(stats):
    with open(STATS_FILE, "w") as f:
        json.dump(stats, f)

def play_sound(kind):
    sounds = {
        "work":  "/System/Library/Sounds/Glass.aiff",
        "break": "/System/Library/Sounds/Purr.aiff",
        "tick":  "/System/Library/Sounds/Tink.aiff",
    }
    path = sounds.get(kind)
    if path and os.path.exists(path):
        subprocess.Popen(
            ["afplay", path],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

def progress_bar(current, total, width=40):
    filled = int(width * current / total)
    bar = "█" * filled + "░" * (width - filled)
    pct = int(100 * current / total)
    return f"[{bar}] {pct:3d}%"

def format_time(seconds):
    m, s = divmod(seconds, 60)
    return f"{m:02d}:{s:02d}"

def run_phase(stdscr, label, duration_sec, art, color_pair, session_num, total_sessions):
    curses.curs_set(0)
    stdscr.nodelay(True)
    start = time.time()
    elapsed = 0

    while elapsed < duration_sec:
        elapsed = int(time.time() - start)
        remaining = max(0, duration_sec - elapsed)
        h, w = stdscr.getmaxyx()
        stdscr.erase()

        art_lines = art.strip("\n").splitlines()
        art_start_col = max(0, (w - max(len(l) for l in art_lines)) // 2)
        art_start_row = 1
        for i, line in enumerate(art_lines):
            if art_start_row + i < h:
                stdscr.addstr(art_start_row + i, art_start_col, line, curses.color_pair(color_pair))

        row = art_start_row + len(art_lines) + 1

        title = f"  {label}  "
        if row < h:
            stdscr.addstr(row, max(0, (w - len(title)) // 2), title,
                          curses.color_pair(color_pair) | curses.A_BOLD)
        row += 2

        timer_str = format_time(remaining)
        if row < h:
            stdscr.addstr(row, max(0, (w - len(timer_str)) // 2), timer_str,
                          curses.A_BOLD)
        row += 2

        bar = progress_bar(elapsed, duration_sec, width=min(40, w - 10))
        if row < h:
            stdscr.addstr(row, max(0, (w - len(bar)) // 2), bar)
        row += 2

        info = f"Sessão {session_num}  •  {total_sessions} concluídas no histórico"
        if row < h:
            stdscr.addstr(row, max(0, (w - len(info)) // 2), info,
                          curses.color_pair(3))
        row += 1

        hint = "  [q] sair   [s] pular  "
        if row + 1 < h:
            stdscr.addstr(h - 1, max(0, (w - len(hint)) // 2), hint, curses.color_pair(3))

        stdscr.refresh()

        key = stdscr.getch()
        if key == ord('q'):
            return "quit"
        if key == ord('s'):
            return "skip"

        time.sleep(0.25)

    return "done"

def show_message(stdscr, lines, color_pair, duration=2.0):
    stdscr.erase()
    h, w = stdscr.getmaxyx()
    start_row = max(0, h // 2 - len(lines) // 2)
    for i, line in enumerate(lines):
        if start_row + i < h:
            stdscr.addstr(start_row + i, max(0, (w - len(line)) // 2), line,
                          curses.color_pair(color_pair) | curses.A_BOLD)
    stdscr.refresh()
    time.sleep(duration)

def main(stdscr):
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_RED,    -1)  # work / tomato
    curses.init_pair(2, curses.COLOR_CYAN,   -1)  # break / coffee
    curses.init_pair(3, curses.COLOR_WHITE,  -1)  # dim info
    curses.init_pair(4, curses.COLOR_GREEN,  -1)  # success

    stats = load_stats()
    session_num = 0

    while True:
        session_num += 1
        is_long = (session_num % SESSIONS_BEFORE_LONG == 0)

        play_sound("work")
        show_message(stdscr,
                     [" 🍅  Hora de focar! ", f" Sessão #{session_num} — {WORK_MINUTES} minutos "],
                     1, duration=2)

        result = run_phase(
            stdscr,
            f"🍅  FOCO — {WORK_MINUTES} min",
            WORK_MINUTES * 60,
            TOMATO,
            1,
            session_num,
            stats["total_sessions"],
        )

        if result == "quit":
            break

        stats["total_sessions"] += 1
        stats["total_minutes"] += WORK_MINUTES
        save_stats(stats)

        break_len = LONG_BREAK if is_long else SHORT_BREAK
        break_label = "PAUSA LONGA" if is_long else "pausa curta"

        play_sound("break")
        show_message(stdscr,
                     [f" ☕  {break_label.upper()}! ", f" {break_len} minutos — descanse os olhos "],
                     2, duration=2)

        result = run_phase(
            stdscr,
            f"☕  {break_label.upper()} — {break_len} min",
            break_len * 60,
            COFFEE,
            2,
            session_num,
            stats["total_sessions"],
        )

        if result == "quit":
            break

        play_sound("work")

    h, w = stdscr.getmaxyx()
    stdscr.erase()
    lines = [
        "  Até logo!  ",
        f"  Sessões hoje: {session_num - 1}  ",
        f"  Total histórico: {stats['total_sessions']}  ",
        f"  Minutos focados: {stats['total_minutes']}  ",
    ]
    start_row = max(0, h // 2 - len(lines) // 2)
    for i, line in enumerate(lines):
        stdscr.addstr(start_row + i, max(0, (w - len(line)) // 2), line,
                      curses.color_pair(4) | curses.A_BOLD)
    stdscr.refresh()
    time.sleep(3)

def cli_main():
    args = sys.argv[1:]
    if "--help" in args or "-h" in args:
        print("uso: python pomodoro.py [--work N] [--break N] [--long N]")
        print("  --work N    minutos de foco (padrão: 25)")
        print("  --break N   pausa curta em minutos (padrão: 5)")
        print("  --long N    pausa longa em minutos (padrão: 15)")
        sys.exit(0)

    global WORK_MINUTES, SHORT_BREAK, LONG_BREAK
    for i, arg in enumerate(args):
        if arg == "--work"  and i + 1 < len(args): WORK_MINUTES = int(args[i+1])
        if arg == "--break" and i + 1 < len(args): SHORT_BREAK  = int(args[i+1])
        if arg == "--long"  and i + 1 < len(args): LONG_BREAK   = int(args[i+1])

    signal.signal(signal.SIGINT, lambda *_: sys.exit(0))
    curses.wrapper(main)

if __name__ == "__main__":
    cli_main()

#!/usr/bin/env python3
"""Builds darts-wm-2027.ics (all matches) and darts-wm-2027-de-at.ics (matches where a German or Austrian
player is, or could be, playing) from schedule.json (written by update_from_darts1.py).
Times are CET; start times are the ones listed by darts1.de (played matches without a listed time use the
same hourly pattern). Events never run past midnight.
"""
import json, sys, datetime as dt
from zoneinfo import ZoneInfo

BERLIN, UTC = ZoneInfo("Europe/Berlin"), ZoneInfo("UTC")

GERMAN = {"Max Hopp", "Gabriel Clemens", "Lukas Wenig", "Niko Springer", "Paul Krohne",
          "Leon Weber", "Martin Schindler", "Ricardo Pietreczko", "Daniel Klose"}
AUSTRIAN = {"Mensur Suljovic", "Rusty-Jake Rodriguez"}
SMITH = {"Ross Smith": "Ro.Smith", "Raymond Smith": "Ra.Smith", "Michael Smith": "M.Smith"}

ROUND_NAME = {"R1": "Round 1", "R2": "Round 2", "R3": "Round 3", "R4": "Round 4 (last 16)",
              "QF": "Quarter-final", "SF": "Semi-final", "F": "Final"}
ROUND_FORMAT = {"R1": "best of 5 sets", "R2": "best of 5 sets", "R3": "best of 7 sets",
                "R4": "best of 7 sets", "QF": "best of 9 sets", "SF": "best of 11 sets", "F": "best of 13 sets"}
SPACING = {"R1": 60, "R2": 60, "R3": 90, "R4": 90, "QF": 120, "SF": 120, "F": 150}   # minutes per match slot
FIRST = {"A": (13, 45), "E": (20, 15)}
FIRST_SPECIAL = {"SF": (20, 45), "F": (21, 15)}
SESSION_NAME = {"A": "afternoon", "E": "evening"}
FLAG_DE, FLAG_AT = "\U0001F1E9\U0001F1EA", "\U0001F1E6\U0001F1F9"


def is_hi(n): return n in GERMAN or n in AUSTRIAN


def short(n):
    return SMITH.get(n) or " ".join(n.split()[1:]) or n


def disp(n, multi):
    t = short(n) if multi else n
    return t.upper() if is_hi(n) else t


def side_text(names):
    return " / ".join(disp(n, len(names) > 1) for n in names) if names else "TBC"


def flags(left, right):
    """Flag emoji for the title; '?' when a German/Austrian is only a possible participant."""
    names = left + right
    if not names or len(names) > 8:
        return ""
    out = ""
    for fl, grp in ((FLAG_DE, GERMAN), (FLAG_AT, AUSTRIAN)):
        sides = [s for s in (left, right) if s]
        sure = any(all(n in grp for n in s) for s in sides)
        maybe = any(n in grp for n in names)
        if sure:
            both = fl == FLAG_DE and all(all(n in GERMAN for n in s) for s in sides) and len(sides) == 2
            out += fl * (2 if both else 1)
        elif maybe:
            out += fl + "?"
    return out


def title(e):
    L, R, rnd = e["left"], e["right"], e["round"]
    fl = flags(L, R)
    pre = fl + " " if fl else ""
    if e.get("score"):
        return f"{pre}{side_text(L)} {e['score']} {side_text(R)}"
    if len(L) + len(R) > 4 or not L or not R:
        return f"{pre}{ROUND_NAME[rnd]} \u2013 pairing TBC"
    return f"{pre}{side_text(L)} vs {side_text(R)}"


def local(date, hm):
    y, mo, d = map(int, date.split("-"))
    return dt.datetime(y, mo, d, hm[0], hm[1], tzinfo=BERLIN).astimezone(UTC)


def times(e):
    if e.get("time"):
        h, m = map(int, e["time"].split(":"))
    else:
        h, m = FIRST_SPECIAL.get(e["round"], FIRST[e["sess"]])
        h, m = divmod(h * 60 + m + SPACING[e["round"]] * e["order"], 60)
    start = local(e["date"], (h, m))
    end = min(start + dt.timedelta(minutes=SPACING[e["round"]]), local(e["date"], (23, 59)))
    return start, end


def esc(s): return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold(line):
    out, cur = [], b""
    for ch in line:
        b = ch.encode("utf-8")
        if len(cur) + len(b) > (74 if out else 75):
            out.append(cur.decode("utf-8")); cur = b
        else:
            cur += b
    out.append(cur.decode("utf-8"))
    return "\r\n ".join(out)


def fmt(t): return t.strftime("%Y%m%dT%H%M%SZ")


def vevent(uid, start, end, summary, desc, stamp, cats):
    lines = ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{stamp}", f"DTSTART:{fmt(start)}", f"DTEND:{fmt(end)}",
             f"SUMMARY:{esc(summary)}", f"DESCRIPTION:{esc(desc)}", "LOCATION:Alexandra Palace\\, London",
             "STATUS:CONFIRMED", "TRANSP:TRANSPARENT", "CATEGORIES:" + ",".join(esc(c) for c in cats), "END:VEVENT"]
    return "\r\n".join(fold(l) for l in lines)


def describe(e, seeds, stand):
    L, R, rnd = e["left"], e["right"], e["round"]
    dtobj = dt.date.fromisoformat(e["date"])
    sess = f"{dtobj.strftime('%a %d %b')} {SESSION_NAME[e['sess']]} session"

    def full(names):
        return " / ".join(f"{n} ({seeds[n]})" if n in seeds and len(names) == 1 else n for n in names)

    lines = [f"{ROUND_NAME[rnd]} \u2013 {ROUND_FORMAT[rnd]}"]
    if L and R and len(L) + len(R) <= 8:
        lines.append(f"{full(L)}  vs  {full(R)}")
    if e.get("score"):
        lines.append(f"RESULT: {e['score']} (sets) \u2013 {L[0]} advances")
    elif len(L) > 1 or len(R) > 1:
        lines.append("Slash = the winner of that earlier match is not decided yet; the title updates automatically.")
    else:
        lines.append("Result: not played yet")
    lines += ["", f"Session: {sess}.",
              "Start time as listed by darts1.de - an estimate, it moves with the length of earlier matches. "
              "From round 2 on the order of play can still change.",
              "TV: Sport1 (free TV, Joyn), DAZN / Pluto TV. UK: Sky Sports.",
              f"Calendar refreshed: {stand} CET"]
    return "\n".join(lines)


def build(sched, seeds, de_at_only=False):
    now = dt.datetime.now(UTC); stamp = fmt(now)
    stand = now.astimezone(BERLIN).strftime("%d.%m.%Y %H:%M")
    events = []
    for e in sched["entries"]:
        fl = flags(e["left"], e["right"])
        if de_at_only and not fl:
            continue
        start, end = times(e)
        cats = [ROUND_NAME[e["round"]]]
        if FLAG_DE in fl: cats.append("Germany")
        if FLAG_AT in fl: cats.append("Austria")
        uid = f"wdc27-{e['date']}-{e['sess']}-{e['order']}@darts-wm-calendar"
        events.append(vevent(uid, start, end, title(e), describe(e, seeds, stand), stamp, cats))
    name = ("Darts WM 2027 \u2013 \U0001F1E9\U0001F1EA\U0001F1E6\U0001F1F9 Germans & Austrians" if de_at_only
            else "Darts WM 2027 (PDC World Championship)")
    head = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//darts-wm-calendar//PDC World Darts 2026-27//EN",
            "CALSCALE:GREGORIAN", "METHOD:PUBLISH", f"X-WR-CALNAME:{esc(name)}", "X-WR-TIMEZONE:Europe/Berlin",
            "X-WR-CALDESC:" + esc("PDC World Darts Championship 2026/27 at Alexandra Palace. Source: darts1.de. "
                                  "Start times are estimates. Updated twice a day."),
            "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H"]
    return "\r\n".join(fold(h) for h in head) + "\r\n" + "\r\n".join(events) + "\r\nEND:VCALENDAR\r\n", len(events)


def main(sched_path="schedule.json", roster_path="matches.json", outdir="."):
    sched = json.load(open(sched_path, encoding="utf-8"))
    seeds = {}
    for m in json.load(open(roster_path, encoding="utf-8"))["matches"]:
        if m.get("seed1"): seeds[m["p1"]] = m["seed1"]
        if m.get("seed2"): seeds[m["p2"]] = m["seed2"]
    for fn, only in (("darts-wm-2027.ics", False), ("darts-wm-2027-de-at.ics", True)):
        text, n = build(sched, seeds, only)
        with open(f"{outdir}/{fn}", "w", encoding="utf-8", newline="") as f:
            f.write(text)
        print(f"{fn}: {n} events")


if __name__ == "__main__":
    main(*sys.argv[1:4])

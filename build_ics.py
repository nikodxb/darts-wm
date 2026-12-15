#!/usr/bin/env python3
"""Builds darts-wm-2027.ics (all matches) and darts-wm-2027-de-at.ics (matches where a German or Austrian
player is, or could be, playing) from schedule.json (written by update_from_darts1.py).
Times are CET; start times are the ones listed by darts1.de (played matches without a listed time use the
same hourly pattern). Events never run past midnight.
"""
import json, re, sys, datetime as dt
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
    """Two lines: round on top, matchup (with score) below."""
    L, R, rnd = e["left"], e["right"], e["round"]
    fl = flags(L, R)
    pre = fl + " " if fl else ""
    rname = ROUND_NAME[rnd]
    if e.get("score"):
        line2 = f"{pre}{side_text(L)} {e['score']} {side_text(R)}"
    elif len(L) + len(R) > 4 or not L or not R:
        line2 = f"{pre}Pairing TBC"
    else:
        line2 = f"{pre}{side_text(L)} vs {side_text(R)}"
    return f"{rname}\n{line2}"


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


def vevent(uid, start, end, summary, desc, stamp, cats, seq=0):
    lines = ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{stamp}", f"LAST-MODIFIED:{stamp}", f"SEQUENCE:{seq}",
             f"DTSTART:{fmt(start)}", f"DTEND:{fmt(end)}",
             f"SUMMARY:{esc(summary)}", f"DESCRIPTION:{esc(desc)}",
             "STATUS:CONFIRMED", "TRANSP:TRANSPARENT", "CATEGORIES:" + ",".join(esc(c) for c in cats), "END:VEVENT"]
    return "\r\n".join(fold(l) for l in lines)


META = ("DTSTAMP:", "LAST-MODIFIED:", "SEQUENCE:")


def parse_prev(text):
    """uid -> (sequence, stamp, content) of the events in the previously published file."""
    prev = {}
    for blk in re.findall(r"BEGIN:VEVENT\r?\n(.*?)END:VEVENT", text.replace("\r\n ", "").replace("\n ", ""), re.S):
        lines = [l for l in blk.replace("\r", "").split("\n") if l]
        d = {l.split(":", 1)[0]: l.split(":", 1)[1] for l in lines if ":" in l}
        content = "\n".join(l for l in lines if not l.startswith(META))
        prev[d.get("UID")] = (int(d.get("SEQUENCE", 0)), d.get("DTSTAMP", ""), content)
    return prev


def content_of(uid, start, end, summary, desc, cats):
    """Same text parse_prev() extracts from a written event (minus the meta lines)."""
    ev = vevent(uid, start, end, summary, desc, "X", cats).replace("\r\n ", "")
    return "\n".join(l for l in ev.split("\r\n") if l and l not in ("BEGIN:VEVENT", "END:VEVENT")
                     and not l.startswith(META))


def describe(e):
    """Line 1: round. Line 2: matchup with the score so far. Then one short note."""
    L, R, rnd = e["left"], e["right"], e["round"]
    lines = [f"{ROUND_NAME[rnd]} ({ROUND_FORMAT[rnd]})"]
    if L and R and len(L) + len(R) <= 8:
        mid = e["score"] if e.get("score") else "vs"
        lines.append(f"{' / '.join(L)} {mid} {' / '.join(R)}")
    else:
        lines.append("Pairing not decided yet")
    if not e.get("score"):
        lines.append("")
        lines.append("Start time is an estimate.")
    return "\n".join(lines)


def build(sched, seeds, prev, de_at_only=False):
    now = fmt(dt.datetime.now(UTC))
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
        summ, desc = title(e), describe(e)
        old = prev.get(uid)
        if old and old[2] == content_of(uid, start, end, summ, desc, cats):
            seq, stamp = old[0], old[1]            # unchanged -> keep the old stamp (no noise)
        else:
            seq, stamp = (old[0] + 1 if old else 0), now   # changed/new -> newer stamp + higher sequence
        events.append(vevent(uid, start, end, summ, desc, stamp, cats, seq))
    name = ("Darts WM 2027 \u2013 \U0001F1E9\U0001F1EA\U0001F1E6\U0001F1F9 Germans & Austrians" if de_at_only
            else "Darts WM 2027 (PDC World Championship)")
    head = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//darts-wm-calendar//PDC World Darts 2026-27//EN",
            "CALSCALE:GREGORIAN", "METHOD:PUBLISH", f"X-WR-CALNAME:{esc(name)}", "X-WR-TIMEZONE:Europe/Berlin",
            "X-WR-CALDESC:" + esc("PDC World Darts Championship 2026/27 at Alexandra Palace. Source: darts1.de. "
                                  "Start times are estimates. Updated twice a day."),
            "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H"]
    return "\r\n".join(fold(h) for h in head) + "\r\n" + "\r\n".join(events) + "\r\nEND:VCALENDAR\r\n", len(events)


def main(sched_path="schedule.json", roster_path="matches.json", outdir="."):
    import os
    sched = json.load(open(sched_path, encoding="utf-8"))
    seeds = {}
    for m in json.load(open(roster_path, encoding="utf-8"))["matches"]:
        if m.get("seed1"): seeds[m["p1"]] = m["seed1"]
        if m.get("seed2"): seeds[m["p2"]] = m["seed2"]
    for fn, only in (("darts-wm-2027.ics", False), ("darts-wm-2027-de-at.ics", True)):
        path = f"{outdir}/{fn}"
        prev = parse_prev(open(path, encoding="utf-8").read()) if os.path.exists(path) else {}
        text, n = build(sched, seeds, prev, only)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        print(f"{fn}: {n} events")


if __name__ == "__main__":
    main(*sys.argv[1:4])

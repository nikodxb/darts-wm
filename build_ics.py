#!/usr/bin/env python3
"""Builds darts-wm-2027.ics (all matches) and darts-wm-2027-de-at.ics (German/Austrian players only)
from matches.json. Times are CET (Europe/Berlin) and are ESTIMATES: the PDC publishes the order of
play per session, not a start time per match; each match is slotted hourly after the session start.
"""
import json, re, sys, datetime as dt
from zoneinfo import ZoneInfo

BERLIN = ZoneInfo("Europe/Berlin")
UTC = ZoneInfo("UTC")

GERMAN = {"Max Hopp", "Gabriel Clemens", "Lukas Wenig", "Niko Springer", "Paul Krohne",
          "Leon Weber", "Martin Schindler", "Ricardo Pietreczko", "Daniel Klose"}
AUSTRIAN = {"Mensur Suljovic", "Rusty-Jake Rodriguez"}

ROUND_NAME = {"R1": "Round 1", "R2": "Round 2", "R3": "Round 3", "R4": "Round 4 (last 16)",
              "QF": "Quarter-final", "SF": "Semi-final", "F": "Final"}
ROUND_FORMAT = {"R1": "best of 5 sets", "R2": "best of 5 sets", "R3": "best of 7 sets",
                "R4": "best of 7 sets", "QF": "best of 9 sets", "SF": "best of 11 sets",
                "F": "best of 13 sets"}
DURATION = {"R1": 60, "R2": 60, "R3": 75, "R4": 75, "QF": 100, "SF": 130, "F": 160}  # minutes (slot length)

# first-match start and nominal session start, CET, by session type
FIRST_MATCH = {"A": (13, 45), "E": (20, 15)}
SESSION_START = {"A": (13, 30), "E": (20, 0)}

# Official session plan (alexandrapalace.com, 11 Dec 2026): date, session, rounds per match slot
def _s(date, sess, rounds): return {"date": date, "sess": sess, "slots": rounds}
SESSIONS = []
for d, s in [("2026-12-11","E"),("2026-12-12","A"),("2026-12-12","E"),("2026-12-13","A"),("2026-12-13","E"),
             ("2026-12-14","E"),("2026-12-15","A"),("2026-12-15","E"),("2026-12-16","A"),("2026-12-16","E"),
             ("2026-12-17","A"),("2026-12-17","E"),("2026-12-18","A"),("2026-12-18","E"),("2026-12-19","A"),
             ("2026-12-19","E")]:
    SESSIONS.append(_s(d, s, ["R1"] * 4))
for d in ("2026-12-20", "2026-12-21", "2026-12-22", "2026-12-23"):
    for s in "AE":
        SESSIONS.append(_s(d, s, ["R2"] * 4))
for d in ("2026-12-27", "2026-12-28"):
    for s in "AE":
        SESSIONS.append(_s(d, s, ["R3"] * 3))
SESSIONS.append(_s("2026-12-29", "A", ["R3"] * 3))
SESSIONS.append(_s("2026-12-29", "E", ["R3", "R4", "R4"]))
for s in "AE":
    SESSIONS.append(_s("2026-12-30", s, ["R4"] * 3))
for s in "AE":
    SESSIONS.append(_s("2027-01-01", s, ["QF"] * 2))
SESSIONS.append(_s("2027-01-02", "E", ["SF"] * 2))
SESSIONS.append(_s("2027-01-03", "E", ["F"]))

# special first-match/session times (CET) for the closing rounds
SPECIAL = {("2027-01-02", "E"): ((20, 30), (20, 30)), ("2027-01-03", "E"): ((21, 0), (21, 0))}

SESSION_NAME = {"A": "afternoon", "E": "evening"}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def flags(m):
    f = ""
    for p in (m["p1"], m["p2"]):
        if p in GERMAN: f += "\U0001F1E9\U0001F1EA"
        elif p in AUSTRIAN: f += "\U0001F1E6\U0001F1F9"
    return f


def hl(p):  # highlighted name
    return p.upper() if (p in GERMAN or p in AUSTRIAN) else p


def title(m):
    f = flags(m) or "\U0001F3AF"
    a, b = hl(m["p1"]), hl(m["p2"])
    mid = m["score"] if m.get("score") else "vs"
    return f"{f} {a} {mid} {b}"


def local(date, hm, add_min=0):
    y, mo, d = map(int, date.split("-"))
    t = dt.datetime(y, mo, d, hm[0], hm[1], tzinfo=BERLIN) + dt.timedelta(minutes=add_min)
    return t.astimezone(UTC)


def slot_times(date, sess, rounds, order):
    """start/end (UTC) of the match in position `order` of a session."""
    first, _ = SPECIAL.get((date, sess), (FIRST_MATCH[sess], SESSION_START[sess]))
    off = sum(DURATION[r] for r in rounds[:order])
    end = local(date, first, off + DURATION[rounds[order]])
    end = min(end, local(date, (23, 59)))   # never run past midnight in the calendar view
    return local(date, first, off), end


def esc(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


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


def event(uid, start, end, summary, desc, stamp, cats=None, location="Alexandra Palace, London"):
    lines = ["BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{stamp}", f"DTSTART:{fmt(start)}", f"DTEND:{fmt(end)}",
             f"SUMMARY:{esc(summary)}", f"DESCRIPTION:{esc(desc)}", f"LOCATION:{esc(location)}",
             "STATUS:CONFIRMED", "TRANSP:TRANSPARENT"]
    if cats: lines.append("CATEGORIES:" + ",".join(esc(c) for c in cats))
    lines.append("END:VEVENT")
    return "\r\n".join(fold(l) for l in lines)


def seedtxt(name, seed): return f"{name} ({seed})" if seed else name


def build(data, de_at_only=False):
    now = dt.datetime.now(UTC)
    stamp = fmt(now)
    stand = now.astimezone(BERLIN).strftime("%d.%m.%Y %H:%M")
    by_slot = {}
    for m in data["matches"]:
        by_slot[(m["date"], m["sess"], m["order"])] = m
    events = []
    for s in SESSIONS:
        date, sess, rounds = s["date"], s["sess"], s["slots"]
        dtobj = dt.date.fromisoformat(date)
        sess_label = f"{dtobj.strftime('%a %d %b')} {SESSION_NAME[sess]} session"
        known = [i for i in range(len(rounds)) if (date, sess, i) in by_slot]
        # real matches
        for i in known:
            m = by_slot[(date, sess, i)]
            is_de_at = bool(flags(m))
            if de_at_only and not is_de_at:
                continue
            start, end = slot_times(date, sess, rounds, i)
            rnd = m["round"]
            lines = [f"{ROUND_NAME[rnd]} \u2013 {ROUND_FORMAT[rnd]}",
                     f"{seedtxt(m['p1'], m.get('seed1'))} vs {seedtxt(m['p2'], m.get('seed2'))}"]
            if m.get("score"):
                a, b = m["score"].split(":")
                w = m["p1"] if int(a) > int(b) else m["p2"]
                lines.append(f"RESULT: {m['score']} (sets) \u2013 {w} advances")
            else:
                lines.append("Result: not played yet")
            lines += ["",
                      f"Session: {sess_label}. Start time is an ESTIMATE (order of play slotted hourly after the "
                      f"session start; real start depends on how long earlier matches take).",
                      "TV: Sport1 (free TV, Joyn stream), DAZN / Pluto TV (DAZN Darts Channel). UK: Sky Sports.",
                      f"Calendar last refreshed: {stand} CET"]
            cats = [ROUND_NAME[rnd]]
            if any(p in GERMAN for p in (m["p1"], m["p2"])): cats.append("Germany")
            if any(p in AUSTRIAN for p in (m["p1"], m["p2"])): cats.append("Austria")
            uid = f"wdc27-{rnd}-{'-'.join(sorted([slug(m['p1']), slug(m['p2'])]))}@darts-wm-calendar"
            events.append(event(uid, start, end, title(m), "\n".join(lines), stamp, cats))
        if de_at_only:
            continue
        # placeholders for unknown slots
        unknown = [i for i in range(len(rounds)) if i not in known]
        if not unknown:
            continue
        rc = {}
        for i in unknown: rc[rounds[i]] = rc.get(rounds[i], 0) + 1
        what = " + ".join(f"{ROUND_NAME[r]} \u00d7{n}" for r, n in rc.items())
        if len(unknown) == len(rounds):
            start, _ = slot_times(date, sess, rounds, 0)
            _, end = slot_times(date, sess, rounds, len(rounds) - 1)
            uid = f"wdc27-session-{date}-{sess}@darts-wm-calendar"
            summ = f"\U0001F3AF {what} \u2013 pairings TBC"
        else:
            first = unknown[0]
            start, _ = slot_times(date, sess, rounds, first)
            _, end = slot_times(date, sess, rounds, unknown[-1])
            uid = f"wdc27-session-{date}-{sess}-rest@darts-wm-calendar"
            summ = f"\U0001F3AF {len(unknown)} more match(es) TBC"
        desc = (f"{what} in the {sess_label}. Pairings / order of play are added automatically "
                f"once they are published (daily update).\nCalendar last refreshed: {stand} CET")
        events.append(event(uid, start, end, summ, desc, stamp, [ROUND_NAME[rounds[unknown[0]]]]))
    name = "Darts WM 2027 \u2013 \U0001F1E9\U0001F1EA\U0001F1E6\U0001F1F9 Germans & Austrians" if de_at_only \
        else "Darts WM 2027 (PDC World Championship)"
    head = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//darts-wm-calendar//PDC World Darts 2026-27//EN",
            "CALSCALE:GREGORIAN", "METHOD:PUBLISH", f"X-WR-CALNAME:{esc(name)}",
            "X-WR-TIMEZONE:Europe/Berlin", "X-WR-CALDESC:" + esc(
                "PDC World Darts Championship 2026/27, Alexandra Palace London. Times in your local zone; "
                "match start times are estimates. Updated daily."),
            "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H"]
    return "\r\n".join(fold(h) for h in head) + "\r\n" + "\r\n".join(events) + "\r\nEND:VCALENDAR\r\n", len(events)


def main(path="matches.json", outdir="."):
    data = json.load(open(path, encoding="utf-8"))
    for fn, only in (("darts-wm-2027.ics", False), ("darts-wm-2027-de-at.ics", True)):
        text, n = build(data, only)
        with open(f"{outdir}/{fn}", "w", encoding="utf-8", newline="") as f:
            f.write(text)
        print(f"{fn}: {n} events")


if __name__ == "__main__":
    main(*(sys.argv[1:3]))
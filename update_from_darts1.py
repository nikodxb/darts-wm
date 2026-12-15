#!/usr/bin/env python3
"""Reads https://www.darts1.de/dart-wm/dart-wm-startzeiten.php (German, CET) and writes schedule.json.

    python update_from_darts1.py                 # fetch the live page
    python update_from_darts1.py --file page.html  # parse a saved page

Page layout it relies on (one block per session):
    **Samstag, 12. Dezember 2026, 13:30 Uhr**
    [4 x 1.Runde (Best of 5 sets)]
    | left | 3:2 or 21:15 Uhr | right |      (played: winner on the left + score; upcoming: start time)
Left/right can be "A / B" = the winner of the match A v B is still to be decided.
The script aborts (exit 1, nothing written) if the page does not parse into the expected 127 matches.
"""
import argparse, datetime as dt, json, re, sys, unicodedata

import requests
from bs4 import BeautifulSoup

URL = "https://www.darts1.de/dart-wm/dart-wm-startzeiten.php"
MONTHS = {"Januar": 1, "Februar": 2, "März": 3, "April": 4, "Mai": 5, "Juni": 6, "Juli": 7, "August": 8,
          "September": 9, "Oktober": 10, "November": 11, "Dezember": 12}
HEADER_RE = re.compile(r"(\d{1,2})\.\s*(" + "|".join(MONTHS) + r")\s+(\d{4}),\s*(\d{1,2})(?::(\d{2}))?\s*Uhr")
ROUND_RE = re.compile(r"\d+\s*x\s*(?:\d\.\s*Runde|Viertelfinal|Halbfinal)|\bFinale\s*\(")
SLOT_RE = re.compile(r"(\d+)\s*x\s*(?:(\d)\.\s*Runde|(Viertelfinal)|(Halbfinal))")
EXPECTED_MATCHES = 127


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]+", " ", s).strip()


def clean(s):
    return re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip()


class Resolver:
    """Maps the page's names/abbreviations ('Gerwen', 'Ro.Smith', 'M.Vandenbogaerde') to full roster names."""

    def __init__(self, roster):
        self.roster = roster
        self.full = {norm(n): n for n in roster}
        self.by_last = {}
        for n in roster:
            self.by_last.setdefault(norm(n).split()[-1], []).append(n)
        self.unresolved = set()

    def __call__(self, raw):
        raw = clean(raw)
        n = norm(raw)
        if n in self.full:
            return self.full[n]
        toks = n.split()
        if not toks:
            return raw
        last = toks[-1]
        cands = self.by_last.get(last, [])
        if len(toks) >= 2:                       # "Ro.Smith", "R. van Barneveld", "Rusty Rodriguez"
            first = toks[0]
            cands = [c for c in cands if norm(c).split()[0].startswith(first)]
        if len(cands) == 1:
            return cands[0]
        self.unresolved.add(raw)
        return raw


def parse_round_cell(text):
    """-> list of round codes, one per match slot, in order."""
    slots = []
    for n, rnum, qf, sf in SLOT_RE.findall(text):
        code = f"R{rnum}" if rnum else ("QF" if qf else "SF")
        slots += [code] * int(n)
    if not slots and re.search(r"\bFinale\b", text):
        slots = ["F"]
    return slots


def parse(html, resolve):
    soup = BeautifulSoup(html, "html.parser")
    entries, problems = [], []
    for hnode in soup.find_all(string=HEADER_RE):
        m = HEADER_RE.search(hnode)
        d, mon, y, hh = int(m.group(1)), MONTHS[m.group(2)], int(m.group(3)), int(m.group(4))
        date = dt.date(y, mon, d).isoformat()
        sess = "A" if hh < 17 else "E"
        rnode = hnode.find_next(string=ROUND_RE)
        tbl = rnode.find_next("table") if rnode else None
        if tbl is None:
            problems.append(f"{date} {sess}: no round line / table found"); continue
        slots = parse_round_cell(clean(rnode))
        rows = []
        for tr in tbl.find_all("tr"):
            cells = [clean(c.get_text(" ", strip=True)) for c in tr.find_all(["td", "th"])]
            if len(cells) == 3 and cells[0] and cells[1] and cells[2]:
                rows.append(cells)
        if len(rows) != len(slots):
            problems.append(f"{date} {sess}: header says {len(slots)} matches, table has {len(rows)}"); continue
        for i, (left, mid, right) in enumerate(rows):
            score = time = None
            if "Uhr" in mid:
                t = re.search(r"(\d{1,2}):(\d{2})", mid); time = f"{int(t.group(1)):02d}:{t.group(2)}"
            elif re.fullmatch(r"\d{1,2}:\d{1,2}", mid) and max(map(int, mid.split(":"))) <= 7:
                score = mid
            elif re.fullmatch(r"\d{1,2}:\d{2}", mid):
                time = f"{int(mid.split(':')[0]):02d}:{mid.split(':')[1]}"
            else:
                problems.append(f"{date} {sess} #{i}: cannot read middle cell {mid!r}"); continue
            entries.append({"date": date, "sess": sess, "order": i, "round": slots[i],
                            "left": [resolve(x) for x in left.split(" / ")],
                            "right": [resolve(x) for x in right.split(" / ")],
                            "score": score, "time": time})
    return entries, problems


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--file"); ap.add_argument("--out", default="schedule.json")
    ap.add_argument("--roster", default="matches.json"); a = ap.parse_args()
    if a.file:
        html = open(a.file, encoding="utf-8").read()
    else:
        r = requests.get(URL, timeout=30, headers={"User-Agent": "Mozilla/5.0 (darts-wm-calendar)"})
        r.raise_for_status(); html = r.content.decode("utf-8", "replace")
    roster = sorted({n for m in json.load(open(a.roster, encoding="utf-8"))["matches"] for n in (m["p1"], m["p2"])})
    resolve = Resolver(roster)
    entries, problems = parse(html, resolve)
    print(f"parsed {len(entries)} matches, {len(problems)} problem(s)")
    for p in problems: print("PROBLEM:", p)
    if resolve.unresolved:
        print("unresolved names (kept as written):", sorted(resolve.unresolved))
    if problems or len(entries) != EXPECTED_MATCHES:
        sys.exit(f"ERROR: expected {EXPECTED_MATCHES} matches without problems - page changed? calendar NOT updated")
    updated = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")
    try:                                   # unchanged data -> unchanged file -> no commit, no noise
        old = json.load(open(a.out, encoding="utf-8"))
        if old.get("entries") == entries:
            updated = old.get("updated", updated)
    except (OSError, ValueError):
        pass
    json.dump({"updated": updated, "source": URL, "entries": entries},
              open(a.out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("wrote", a.out)


if __name__ == "__main__":
    main()

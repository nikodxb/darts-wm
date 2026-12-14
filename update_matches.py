#!/usr/bin/env python3
"""Daily updater: reads the DartsKing Live tournament page (German, CET times), merges dates / order of play /
results into matches.json and refuses to write anything if the page looks broken.

    python update_matches.py              # fetch live page
    python update_matches.py --file p.html  # parse a saved page (debugging)

NOTE: written against the page text as of 13 Dec 2026. If the site changes its markup the sanity checks below
make the script fail loudly (non-zero exit) instead of publishing a broken calendar.
"""
import json, re, sys, unicodedata, argparse, datetime as dt
from collections import defaultdict

import requests
from bs4 import BeautifulSoup

import build_ics as B

URL = "https://dartskinglive.app/de/turniere/darts-wm/"
LINK = re.compile(r"/spiele/(\d{8})-WDC-[^/]*?-vs-|/spiele/(\d{8})-WDC-")
HREF = re.compile(r"/spiele/(\d{4})(\d{2})(\d{2})-WDC-")
TIME = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)\b")
SETS = re.compile(r"S[\u00c4A]TZE\s*(\d{1,2})\s+(\d{1,2})|S[\u00c4A]TZE\s*(\d)(\d)")


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]+", " ", s).strip()


def pkey(name):
    t = norm(name).split()
    return (t[-1], t[0][:3]) if t else ("", "")


def round_of(text):
    t = text.lower()
    if "halbfinale" in t and "viertel" not in t: return "SF"
    if "viertelfinale" in t: return "QF"
    if "achtelfinale" in t: return "R4"
    m = re.search(r"(\d)\.\s*runde", t)
    if m and m.group(1) in "123": return "R" + m.group(1)
    if re.search(r"\bfinale\b", t): return "F"
    return None


def parse(html):
    soup = BeautifulSoup(html, "html.parser")
    found, seen = [], set()
    for a in soup.find_all("a", href=HREF):
        href = a["href"]
        if href in seen: continue
        txt = a.get_text(" ", strip=True)
        if " gegen " not in txt: continue
        seen.add(href)
        y, mo, d = HREF.search(href).groups()
        p1, p2 = [x.strip() for x in txt.split(" gegen ", 1)]
        # container = smallest ancestor holding only this match link
        node = a
        while node.parent is not None and len(node.parent.find_all("a", href=HREF)) == 1:
            node = node.parent
        ctext = node.get_text(" ", strip=True)
        head = a.find_previous(["h2", "h3", "h4"])
        rnd = None
        h = a
        for _ in range(6):  # walk back through headings until a round name is found
            h = h.find_previous(["h2", "h3", "h4"]) if h is not None else None
            if h is None: break
            rnd = round_of(h.get_text(" ", strip=True))
            if rnd: break
        tm = TIME.search(ctext.replace(p1, "").replace(p2, ""))
        score = None
        if re.search(r"\bEnde\b", ctext):
            sm = SETS.search(ctext)
            if sm:
                g = [x for x in sm.groups() if x is not None]
                score = f"{int(g[0])}:{int(g[1])}"
        found.append({"date": f"{y}-{mo}-{d}", "round": rnd, "p1": p1, "p2": p2, "score": score,
                      "hour": int(tm.group(1)) if tm else None})
    return found


def assign_sessions(found):
    by_date = defaultdict(list)
    for f in found: by_date[f["date"]].append(f)
    out = []
    for date, ms in by_date.items():
        sess = [s for s in B.SESSIONS if s["date"] == date]
        if not sess:
            print(f"WARN: no official session on {date}, skipping {len(ms)} match(es)"); continue
        cap = {s["sess"]: len(s["slots"]) for s in sess}
        cnt = {k: 0 for k in cap}
        placed, over = [], set()
        for f in ms:
            if f["hour"] is not None and len(sess) > 1:
                key = "A" if f["hour"] < 17 else "E"
            elif f["hour"] is not None:
                key = sess[0]["sess"]
            else:  # finished match without a time: next session with free capacity, in order
                key = next((k for k in cap if cnt[k] < cap[k]), None)
            if key not in cap:
                continue
            if cnt[key] >= cap[key]:
                over.add(key)
            f["sess"], f["order"] = key, cnt[key]; cnt[key] += 1
            placed.append(f)
        for f in placed:
            if f["sess"] in over:
                print(f"WARN: {date} {f['sess']} lists more matches than the official session size -> treated as TBC")
            else:
                out.append(f)
    return out


def merge(data, found):
    ms = data["matches"]
    canon = {pkey(n): n for m in ms for n in (m["p1"], m["p2"])}
    def cn(n): return canon.get(pkey(n), n)
    index = {}
    for m in ms: index[(m["round"], frozenset((pkey(m["p1"]), pkey(m["p2"]))))] = m
    changed = 0
    for f in found:
        p1, p2 = cn(f["p1"]), cn(f["p2"])
        key = (f["round"], frozenset((pkey(p1), pkey(p2))))
        m = index.get(key)
        score = f["score"]
        if m is None:
            if f["round"] in (None, "R1"):
                print(f"WARN: unmatched {f['round']} {f['p1']} v {f['p2']} - ignored"); continue
            m = {"round": f["round"], "p1": p1, "p2": p2, "seed1": None, "seed2": None}
            ms.append(m); index[key] = m; changed += 1
        if pkey(m["p1"]) != pkey(p1) and score:   # scraped in the other order -> flip score
            a, b = score.split(":"); score = f"{b}:{a}"
        if m.get("date") == f["date"] and m["round"] == "R1":
            f["sess"], f["order"] = m["sess"], m["order"]   # keep the official R1 slot, only refresh the result
        new = {"date": f["date"], "sess": f["sess"], "order": f["order"], "score": score}
        if any(m.get(k) != v for k, v in new.items()): changed += 1
        m.update(new)
    return changed


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--file"); a = ap.parse_args()
    html = open(a.file, encoding="utf-8").read() if a.file else requests.get(
        URL, timeout=30, headers={"User-Agent": "Mozilla/5.0 (darts-wm-calendar)"}).text
    found = parse(html)
    print(f"parsed {len(found)} match links")
    if len(found) < 20:
        sys.exit("ERROR: page parsed to <20 matches - markup probably changed; calendar NOT updated")
    data = json.load(open("matches.json", encoding="utf-8"))
    before = len(data["matches"])
    found = assign_sessions(found)
    changed = merge(data, found)
    if len(data["matches"]) < before:
        sys.exit("ERROR: would lose matches; aborting")
    data["updated"] = dt.date.today().isoformat()
    json.dump(data, open("matches.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"{changed} change(s); {len(data['matches'])} matches total")


if __name__ == "__main__":
    main()

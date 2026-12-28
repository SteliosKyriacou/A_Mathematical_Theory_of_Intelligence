"""Record HTTP headers (Last-Modified, x-goog-generation, ETag) of cached WordleBot summary files.

Tells us when NYT (re)generated each file. Usage: python head_wordlebot.py START END [delay]
Appends to data/raw_wordlebot/headers.jsonl (one record per date; skips dates already recorded).
"""
import datetime as dt
import json
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "data" / "raw_wordlebot"
SUM = "https://static01.nyt.com/newsgraphics/2022/wordlebot/{solution}-{date}/summary.json"
UA = "Mozilla/5.0 (research; mti wordle study)"


def main():
    start, end = dt.date.fromisoformat(sys.argv[1]), dt.date.fromisoformat(sys.argv[2])
    delay = float(sys.argv[3]) if len(sys.argv) > 3 else 0.3
    hf = RAW / "headers.jsonl"
    done = set()
    if hf.exists():
        done = {json.loads(l)["date"] for l in open(hf)}
    d = start
    while d <= end:
        ds = d.isoformat()
        pf = RAW / "puzzle" / f"{ds}.json"
        if ds not in done and pf.exists():
            sol = json.loads(pf.read_text())["solution"]
            url = SUM.format(solution=sol, date=ds)
            try:
                req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=30) as r:
                    h = {k.lower(): v for k, v in r.headers.items()}
                rec = {"date": ds, "url": url, "status": 200, "last_modified": h.get("last-modified"),
                       "x_goog_generation": h.get("x-goog-generation"), "etag": h.get("etag"),
                       "fetched": dt.datetime.utcnow().isoformat() + "Z"}
            except Exception as e:
                rec = {"date": ds, "url": url, "status": str(e)}
            with open(hf, "a") as f:
                f.write(json.dumps(rec) + "\n")
            time.sleep(delay)
        d += dt.timedelta(days=1)


if __name__ == "__main__":
    main()

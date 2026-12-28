"""Fetch NYT Wordle puzzles + WordleBot daily summaries (public, no cookies), caching raw JSON.

Endpoints (discovered from the PyPI package `nytimes-games` 0.11.6, nytgames/client.py & api.py):
  puzzle : https://www.nytimes.com/svc/wordle/v2/{date}.json            -> solution, id, days_since_launch
  summary: https://static01.nyt.com/newsgraphics/2022/wordlebot/{solution}-{date}/summary.json
Raw responses are stored verbatim under data/raw_wordlebot/{puzzle,summary}/{date}.json; a fetch log with
timestamps and HTTP status is appended to data/raw_wordlebot/fetch_log.jsonl. Rate limit: --delay seconds
between requests (default 0.6 s). Already-cached dates are skipped.
Usage: python fetch_wordlebot.py START END   (ISO dates, inclusive)
"""
import datetime as dt
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "data" / "raw_wordlebot"
UA = "Mozilla/5.0 (research; mti wordle study; contact via github)"
PUZ = "https://www.nytimes.com/svc/wordle/v2/{date}.json"
SUM = "https://static01.nyt.com/newsgraphics/2022/wordlebot/{solution}-{date}/summary.json"


def get(url, tries=4, delay=0.6):
    err = ""
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                body = r.read()
            time.sleep(delay)
            return 200, body
        except urllib.error.HTTPError as e:
            time.sleep(delay)
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(2 ** (k + 1))
                continue
            return e.code, e.read() if hasattr(e, "read") else b""
        except Exception as e:  # network
            time.sleep(2 ** (k + 1))
            err = str(e)
    return -1, err.encode()


def _atomic(path, body):
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(body)
    tmp.replace(path)  # atomic rename: concurrent fetchers never read partial files


def log(rec):
    with open(RAW / "fetch_log.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")


def main():
    start, end = dt.date.fromisoformat(sys.argv[1]), dt.date.fromisoformat(sys.argv[2])
    delay = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6
    (RAW / "puzzle").mkdir(parents=True, exist_ok=True)
    (RAW / "summary").mkdir(parents=True, exist_ok=True)
    d = start
    while d <= end:
        ds = d.isoformat()
        pf, sf = RAW / "puzzle" / f"{ds}.json", RAW / "summary" / f"{ds}.json"
        if not pf.exists():
            code, body = get(PUZ.format(date=ds), delay=delay)
            log({"t": dt.datetime.utcnow().isoformat() + "Z", "url": PUZ.format(date=ds), "status": code})
            if code == 200:
                _atomic(pf, body)
        if pf.exists() and not sf.exists():
            sol = json.loads(pf.read_text())["solution"]
            url = SUM.format(solution=sol, date=ds)
            code, body = get(url, delay=delay)
            log({"t": dt.datetime.utcnow().isoformat() + "Z", "url": url, "status": code})
            if code == 200:
                _atomic(sf, body)
            else:
                print(ds, sol, "summary status", code, flush=True)
        d += dt.timedelta(days=1)
    print("done", start, end, flush=True)


if __name__ == "__main__":
    main()

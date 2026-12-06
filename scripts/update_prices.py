"""Fetch last-year daily closes for the three tracks and write prices.json.
Runs in GitHub Actions. Keeps the previous file untouched for any symbol that fails."""
import json, urllib.request, datetime, sys, pathlib

TRACKS = {"calm": "AGG", "mid": "^GSPC", "adv": "^NDX"}
OUT = pathlib.Path(__file__).resolve().parent.parent / "prices.json"

def fetch(sym):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           + urllib.parse.quote(sym) + "?range=1y&interval=1d")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)["chart"]["result"][0]
    ts = data["timestamp"]
    closes = data["indicators"]["quote"][0]["close"]
    rows = [(datetime.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d"), round(c, 2))
            for t, c in zip(ts, closes) if c is not None]
    if len(rows) < 2:
        raise ValueError("not enough data")
    # keep about one point a week for the chart, plus the last 10 days
    hist = [r for i, r in enumerate(rows) if i % 5 == 0 or i >= len(rows) - 10]
    return {"sym": sym, "p": rows[-1][1], "prev": rows[-2][1], "d": rows[-1][0],
            "hist": [[d, c] for d, c in hist]}

import urllib.parse
old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"tracks": {}}
out = {"tracks": dict(old.get("tracks", {}))}
ok = 0
for key, sym in TRACKS.items():
    try:
        out["tracks"][key] = fetch(sym); ok += 1
    except Exception as e:
        print(f"{sym}: {e}", file=sys.stderr)
dates = [t.get("d", "") for t in out["tracks"].values()]
out["updated"] = max(dates) if dates else ""
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"updated {ok}/3, as of {out['updated']}")
if ok == 0:
    sys.exit(1)

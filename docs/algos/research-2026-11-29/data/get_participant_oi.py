"""Download NSE participant-wise open interest and volume (FII, DII, Pro, Client), one CSV per trading day.
Public NSE archive files; no login, no API keys. Safe to re-run: files already saved are skipped.
Usage:  python get_participant_oi.py D:\\Github\\openalgo-data\\participant 2015-01-01
"""
import sys, os, time, datetime as dt, urllib.request, urllib.error

out = sys.argv[1] if len(sys.argv) > 1 else "participant"
start = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else dt.date(2015, 1, 1)
end = dt.date.today()
os.makedirs(out, exist_ok=True)
HDR = {"User-Agent": "Mozilla/5.0", "Accept": "text/csv,*/*", "Referer": "https://www.nseindia.com/"}
got = miss = 0
d = start
while d <= end:
    if d.weekday() < 5:
        for kind in ("oi", "vol"):
            name = f"fao_participant_{kind}_{d:%d%m%Y}.csv"
            path = os.path.join(out, name)
            if os.path.exists(path):
                continue
            url = "https://archives.nseindia.com/content/nsccl/" + name
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=HDR), timeout=20) as r:
                    data = r.read()
                with open(path, "wb") as f:
                    f.write(data)
                got += 1
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    print(d, kind, "HTTP", e.code)
                miss += 1
            except Exception as e:
                print(d, kind, "error", e)
                time.sleep(5)
            time.sleep(0.4)
    d += dt.timedelta(days=1)
print(f"saved {got} files, {miss} not found (holidays or not published)")

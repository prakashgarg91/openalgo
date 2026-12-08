"""Independent rebuild of the ATM 200-wide call credit spread replay. Read only."""
import sys, io, csv, tarfile, math
from pathlib import Path
import pandas as pd, numpy as np

REPO = Path(sys.argv[1]); OUT = Path(sys.argv[2])
WIDTH, TGT, STP = 200, 0.31, 2.5
# costs (same official schedule as the repo): per leg round trip
BROK, STT_B, STT_A, STT_CHG, EXCH, SEBI, GST, STAMP, SLIP = 20.0, 0.001, 0.0015, pd.Timestamp('2024-10-01'), 0.000345, 0.000001, 0.18, 0.00003, 0.15

def leg_cost(side, en, ex, d0, d1, lot, slip=SLIP):
    stt = lambda d: STT_A if d >= STT_CHG else STT_B
    to = (en + ex) * lot
    sale = en*lot*stt(d0) if side < 0 else ex*lot*stt(d1)
    b = 2*BROK; e = to*EXCH; s = to*SEBI; g = GST*(b+e+s)
    st = (en if side > 0 else ex)*lot*STAMP
    return sale+b+e+s+g+st + 2*slip*lot

def load(exp):
    out = {}
    with tarfile.open(REPO/'bars5m'/f'{exp}.tar.gz') as t:
        for m in t.getmembers():
            if not m.isfile(): continue
            _, k, s = Path(m.name).stem.split('_')
            if k != 'CE': continue
            df = pd.read_csv(io.BytesIO(t.extractfile(m).read()), parse_dates=['timestamp']).set_index('timestamp').sort_index()
            out[int(float(s))] = df[['open','high','low','close']]
    return out

exps = sorted(pd.Timestamp(r['expiry']) for r in csv.DictReader(open(REPO/'MANIFEST.csv')))
idx = pd.read_csv(REPO/'index'/'nifty_1m.csv', parse_dates=['timestamp']).set_index('timestamp').sort_index()['close']
v = pd.read_csv(REPO/'context'/'daily'/'_INDIAVIX.csv', index_col=0)
v.index = pd.to_datetime(v.index, utc=True).tz_convert('Asia/Kolkata').tz_localize(None).normalize()
vix = v['close'][~v.index.duplicated(keep='last')]
sessions = sorted(set(idx.index.normalize()))
sset = sessions

def lot_for(e):
    if e.strftime('%Y-%m-%d') == '2025-01-30': return 25
    if e < pd.Timestamp('2024-11-20'): return 25
    if e < pd.Timestamp('2025-12-30'): return 75   # placeholder, overridden below by fixed 65 view
    return 65

rows = []
for e in exps:
    data = load(e.strftime('%Y-%m-%d'))
    for i, d in enumerate(sessions):
        if not (0 < (e-d).days <= 6): continue
        if i+1 >= len(sessions): continue
        d1 = sessions[i+1]
        if d1 > e: continue
        t0 = d + pd.Timedelta(hours=10, minutes=15)
        if t0 not in idx.index: continue
        spot = float(idx.loc[t0])
        k = int(round(spot/50)*50); kb = k + WIDTH
        if k not in data or kb not in data: continue
        S, L = data[k], data[kb]
        if t0 not in S.index or t0 not in L.index: continue
        prev = [s for s in sessions if s < d]
        vp = vix.get(prev[-1]) if prev else None
        so, lo = float(S.loc[t0,'close']), float(L.loc[t0,'close'])
        credit = so - lo
        if vp is not None and not math.isnan(vp) and vp >= 20: continue
        if credit <= 5: continue
        J = S.join(L, lsuffix='_s', rsuffix='_l', how='inner')
        path = J.loc[t0 : d1 + pd.Timedelta(hours=15)].iloc[1:]
        if path.empty: continue
        val = path.close_s - path.close_l
        worst = path.high_s - path.low_l          # worst value reachable inside the bar
        # base: bar-close checks
        def walk(check_intrabar=False, delay=0):
            n = len(path)
            for j in range(n):
                vv = float(val.iloc[j])
                if vv <= TGT*credit:
                    jj = min(j+delay, n-1); return float(val.iloc[jj]), 'target', jj
                if check_intrabar and float(worst.iloc[j]) >= STP*credit:
                    return max(STP*credit, float(path.open_s.iloc[j]-path.open_l.iloc[j])), 'stop', j
                if vv >= STP*credit:
                    jj = min(j+delay, n-1); return float(val.iloc[jj]), 'stop', jj
            return float(val.iloc[-1]), 'time', n-1
        ex, why, j = walk()
        exI, whyI, jI = walk(check_intrabar=True)
        exD, whyD, jD = walk(delay=1)
        ts = path.index[j]
        sx, lx = float(path.close_s.iloc[j]), float(path.close_l.iloc[j])
        spot_exit = idx.asof(ts)
        lot = 65
        cost = leg_cost(-1, so, sx, d, d1, lot) + leg_cost(1, lo, lx, d, d1, lot)
        rows.append(dict(date=d, expiry=e, dte=(e-d).days, vix_prev=vp, spot=spot, credit=credit, exit=ex, why=why,
                         gross=(credit-ex)*lot, cost=cost, net=(credit-ex)*lot-cost,
                         net_intrabar=(credit-exI)*lot-cost, why_intrabar=whyI,
                         net_delay=(credit-exD)*lot-cost, net2x=(credit-ex)*lot-2*cost,
                         nifty_move=(spot_exit-spot)/spot*100, exit_ts=ts))
df = pd.DataFrame(rows).sort_values('date'); df.to_csv(OUT, index=False)
print('trades', len(df))

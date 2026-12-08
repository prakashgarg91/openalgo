import sys, pandas as pd, numpy as np
df = pd.read_csv(sys.argv[1], parse_dates=['date','expiry']).sort_values('date')
def st(x, name):
    n=len(x); m=x.mean(); sd=x.std(ddof=1); t=m/(sd/np.sqrt(n)); eq=x.cumsum(); dd=-(eq-eq.cummax()).min()
    print(f"{name:28s} n={n:4d} net={x.sum():10,.0f} mean={m:7.0f} t={t:5.2f} dd={dd:9,.0f} win={(x>0).mean():.2f}")
for c in ['net','net2x','net_delay','net_intrabar']: st(df[c], c)
print(df.why.value_counts().to_dict(), 'intrabar:', df.why_intrabar.value_counts().to_dict())
# cluster by expiry week (overlapping trades)
for c in ['net','net_intrabar','net_delay']:
    w = df.groupby('expiry')[c].sum(); st(w, f'weekly {c}')
# halves and years
h = len(df)//2; st(df.net.iloc[:h],'first half'); st(df.net.iloc[h:],'second half')
for y,g in df.groupby(df.date.dt.year): st(g.net, f'year {y}')
# without best trades
s=df.net.sort_values(ascending=False)
for k in (5,10,20): print(f'without best {k}: {s.iloc[k:].sum():,.0f}')
# by market move during the trade
df['mv']=pd.cut(df.nifty_move,[-99,-0.5,0,0.5,99])
print(df.groupby('mv',observed=True).net.agg(['count','sum','mean']).round(0))
# by week direction (Nifty move over the 2-year sample)
print('nifty move mean %:', round(df.nifty_move.mean(),3), 'share of trades where Nifty rose:', round((df.nifty_move>0).mean(),2))
# daily worst with overlap
day = df.groupby('date').net.sum(); print('worst day', round(day.min()), 'max concurrent same expiry', df.groupby('expiry').size().max())
# by DTE
print(df.groupby('dte').net.agg(['count','sum','mean']).round(0))

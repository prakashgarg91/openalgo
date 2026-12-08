import pandas as pd, numpy as np
D='/home/claude/openalgo-data/context/daily/'
def rd(f):
    x=pd.read_csv(D+f); x['d']=pd.to_datetime(x.timestamp_utc.str[:10]); return x.groupby('d').close.last()
n=rd('_NSEI.csv'); g=rd('GC_F.csv'); fx=rd('USDINR_X.csv')
idx=n.index
gold=(g.reindex(idx.union(g.index)).ffill()*fx.reindex(idx.union(fx.index)).ffill()).reindex(idx)
P=pd.DataFrame({'N':n,'G':gold}).dropna()
r=P.pct_change().fillna(0)
r['N']+= (0.013-0.0005)/252; r['G']-=0.008/252
cash=0.06/252
COST=0.0015
def strat(lb, mode='one'):
    mom=P/P.shift(lb)-1
    me=P.index.to_series().groupby(P.index.to_period('M')).last()  # month-end dates
    tgt=pd.Series(np.nan,index=P.index,dtype=object)
    for d in me:
        m=mom.loc[d]
        if m.isna().any(): continue
        best=m.idxmax(); tgt.loc[d]= best if m[best]>0 else 'C'
    # trade at next day close: position effective from day after signal+1
    hold=tgt.ffill().shift(2)  # signal day t close -> trade at t+1 close -> earn from t+2
    return hold
def run(hold, tax=False):
    ret=[];pos=None;basis=None;entry=None;val=1.0;carry=0.0;switches=0;taxpaid=0
    hv=hold.values
    for i,d in enumerate(P.index):
        h=hv[i]
        if h is None or (isinstance(h,float) and np.isnan(h)): h='C'
        if h!=pos:
            if pos is not None:
                val*= (1-COST) if pos!='C' else 1
                if tax and pos!='C':
                    gain=val-basis; held=(d-entry).days
                    if gain<0: carry+=-gain
                    else:
                        use=min(carry,gain); carry-=use; t=(gain-use)*(0.20 if held<365 else 0.125); val-=t; taxpaid+=t
                switches+=1
            if h!='C': val*=(1-COST)
            pos=h; basis=val; entry=d
        rr= cash if pos=='C' else r[pos].iat[i]
        val*=1+rr; ret.append(val)
    eq=pd.Series(ret,index=P.index)
    if tax and pos!='C':
        gain=eq.iat[-1]-basis; t=max(0,gain-carry)*0.125; eq.iat[-1]-=t
    return eq,switches
def bench(kind, tax=False):
    if kind=='N':
        eq=(1+r.N).cumprod()*(1-COST)
        if tax: eq.iat[-1]-=max(0,eq.iat[-1]-1)*0.125
        return eq
    # half/half rebalanced each January
    val=1.0*(1-COST); w={'N':0.5*val,'G':0.5*val}; out=[]; basis={'N':0.5,'G':0.5}; yr=None
    for i,d in enumerate(P.index):
        if yr is not None and d.year!=yr:
            tot=w['N']+w['G']
            for k in w:
                diff=w[k]-tot/2
                if diff>0 and tax:
                    gain=diff*(1-basis[k]/w[k]); t=max(0,gain)*0.125; tot-=t
                    basis[k]*= (w[k]-diff)/w[k]
            for k in w:
                moved=abs(w[k]-tot/2); w[k]=tot/2
            tot=w['N']+w['G']; tot-= 0  # rebalance cost small
            basis={k:(basis[k] if tax else 0) for k in w}
        yr=d.year
        for k in w: w[k]*=1+r[k].iat[i]
        out.append(w['N']+w['G'])
    eq=pd.Series(out,index=P.index)
    if tax: eq.iat[-1]-=max(0,eq.iat[-1]-1)*0.125*0.5
    return eq
def st(eq,a,b):
    e=eq[(eq.index>=a)&(eq.index<b)]; e=e/e.iat[0]; yrs=(e.index[-1]-e.index[0]).days/365.25
    return (e.iat[-1]**(1/yrs)-1)*100, (e/e.cummax()-1).min()*100
start=pd.Timestamp('2008-07-01')
periods=[('2008-07-01','2012-01-01','2008-11 new'),('2012-01-01','2019-11-01','2012-19 chosen'),('2019-11-01','2023-05-01','2019-23 checked'),('2023-05-01','2026-11-01','2023-26 unseen'),('2008-07-01','2026-11-01','FULL')]
out={}
for tax in (False,True):
    print('\n==== after tax' if tax else '\n==== before tax')
    eqs={'NiftyHold':bench('N',tax),'Half-Half':bench('H',tax)}
    for lb in (63,126,189,252):
        e,s=run(strat(lb),tax); eqs[f'DM{lb}']=e; 
        if not tax: print('switches',lb,s)
    rows=[]
    for k,e in eqs.items():
        e=e[e.index>=start]
        rows.append([k]+[f"{st(e,a,b)[0]:5.1f}%" for a,b,_ in periods]+[f"{st(e,'2008-07-01','2026-11-01')[1]:.0f}%"])
    print(pd.DataFrame(rows,columns=['rule']+[p[2] for p in periods]+['worstfall']).to_string(index=False))
    out[tax]=eqs
# stats on DM126 vs half-half (after tax not needed for t; use pre-tax monthly)
e=out[False]; m=pd.DataFrame({k:v[v.index>=start].resample('ME').last().pct_change() for k,v in e.items()}).dropna()
for k in ['DM63','DM126','DM189','DM252','NiftyHold']:
    ex=m[k]-m['Half-Half']; print(k,'monthly excess vs half-half: mean %.2f%%/mo t=%.2f n=%d'%(ex.mean()*100, ex.mean()/ex.std()*np.sqrt(len(ex)), len(ex)))
# rolling 3y windows
y=pd.DataFrame({k:v[v.index>=start].resample('ME').last() for k,v in e.items()})
w=36; rr=(y/y.shift(w)); print('share of 3-year windows DM126 beat half-half: %.0f%%'%(100*(rr.DM126>rr['Half-Half']).dropna().mean()))
print('share of 3-year windows DM126 beat Nifty hold: %.0f%%'%(100*(rr.DM126>rr['NiftyHold']).dropna().mean()))
ann=y.resample('YE').last().pct_change()*100; ann.index=ann.index.year; print(ann[['DM126','Half-Half','NiftyHold']].round(1).to_string())
# correlation check: synthetic gold vs known 4.4x 2011-2026 claim
print('gold INR multiple Oct2011->Oct2026: %.2f'%(P.G.asof(pd.Timestamp('2026-10-29'))/P.G.asof(pd.Timestamp('2011-10-31'))))
print('nifty multiple same: %.2f'%(P.N.asof(pd.Timestamp('2026-10-29'))/P.N.asof(pd.Timestamp('2011-10-31'))))

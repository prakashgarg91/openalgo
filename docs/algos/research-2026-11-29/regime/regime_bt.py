import pandas as pd, numpy as np, sys
M=float(sys.argv[1]) if len(sys.argv)>1 else 1.0
fut=pd.read_pickle('/home/claude/myscripts/fut.pkl'); pcr=pd.read_pickle('/home/claude/myscripts/pcr.pkl')
px=fut.pivot_table(index='date',columns='expiry',values='close')
oi=fut.groupby('date').open_interest.sum()
dates=px.index
held=[]; near=[]; ret=[]
for i,t in enumerate(dates):
    ex=[e for e in px.columns if e>=t and not np.isnan(px.at[t,e])]
    e=min(ex); e_hold = min([x for x in ex if x>t]) if e==t else e
    near.append(px.at[t,e_hold]); held.append(e_hold)
    if i+1<len(dates):
        n=px.at[dates[i+1],e_hold]; ret.append(n/px.at[t,e_hold]-1)
    else: ret.append(np.nan)
df=pd.DataFrame({'c':near,'held':held,'r':ret},index=dates)   # r = return from t to t+1 on contract held at t
df['oi']=oi
vix=pd.read_csv('/home/claude/openalgo-data/context/daily/_INDIAVIX.csv')
vix['date']=pd.to_datetime(vix.timestamp_utc.str[:10]); vix=vix.set_index('date').close
df['vix']=vix.reindex(df.index).ffill()
df['pcr']=pcr.pcr.reindex(df.index)
c=df.c
df['sma50']=c.rolling(50).mean(); df['sma200']=c.rolling(200).mean()
up=(c>df.sma50)&(c>c.shift(20)); dn=(c<df.sma50)&(c<c.shift(20))
df['trend']=np.where(up,'up',np.where(dn,'down','side'))
df['fear']=df.vix>df.vix.rolling(250).quantile(0.8)
dp=c-c.shift(5); doi=df.oi-df.oi.shift(5)
df['oib']=np.select([(dp>0)&(doi>0),(dp<0)&(doi>0),(dp>0)&(doi<0),(dp<0)&(doi<0)],['longbuild','shortbuild','shortcover','longunwind'],'none')
df['cond']=df.trend+'_'+np.where(df.fear,'fear','calm')
def stt(t):
    return 0.0001 if t<pd.Timestamp('2023-04-01') else (0.000125 if t<pd.Timestamp('2024-10-01') else 0.0002)
def side(t,price,buy):
    base=(0.00002+0.00002)*1.18 + 1/price
    return M*(base+(0.00002 if buy else stt(t)))
def run(pos):
    pos=pos.fillna(0).values; out=np.zeros(len(df)); trades=0
    prev=0.0; prevheld=None
    for i,t in enumerate(df.index):
        p=pos[i]; pr=df.c.iat[i]; cost=0
        if p!=prev:
            d=p-prev; cost+=abs(d)*side(t,pr,d>0); trades+=1
        elif p!=0 and prevheld is not None and df.held.iat[i]!=prevheld:
            cost+=side(t,pr,True)+side(t,pr,False)
        out[i]=p*(df.r.iat[i] if not np.isnan(df.r.iat[i]) else 0)-cost
        prev=p; prevheld=df.held.iat[i]
    return pd.Series(out,index=df.index),trades
A=pd.Series(np.where(up&~df.fear&(df.oib!='shortbuild'),1,np.where(dn&(df.oib=='shortbuild'),-1,0)),index=df.index).astype(float)
BH=pd.Series(1.0,index=df.index); T200=pd.Series(np.where(c>df.sma200,1.0,0.0),index=df.index)
T200[df.sma200.isna()]=0
# Strategy B walk-forward
conds=sorted(df.cond.unique()); B=pd.Series(0.0,index=df.index); picks={}
for Y in range(2018,2027):
    tr=(df.index.year>=Y-3)&(df.index.year<=Y-1); te=df.index.year==Y
    pk={}
    for cd in conds:
        best,bv=0,0.02
        for ch in (1,-1):
            p=pd.Series(np.where(df.cond==cd,ch,0.0),index=df.index)
            s,_=run(p); v=s[tr].mean()*252
            if v>bv: best,bv=ch,v
        pk[cd]=best
        B[te&(df.cond==cd)]=best
    picks[Y]=pk
W=df.index>=pd.Timestamp('2018-01-01')
res={}
bh,_=run(BH)
def stats(name,s,tr):
    s=s[W]; eq=(1+s).cumprod(); yrs=len(s)/252
    cagr=eq.iat[-1]**(1/yrs)-1; sh=s.mean()/s.std()*np.sqrt(252); dd=(eq/eq.cummax()-1).min()
    ex=s-bh[W]; t=ex.mean()/ex.std()*np.sqrt(len(ex))
    print(f"{name:10s} CAGR {cagr*100:6.2f}%  Sharpe {sh:5.2f}  worstfall {dd*100:6.1f}%  trades {tr:4d}  excess-t vs hold {t:5.2f}")
    return s
out={}
for nm,p in [('BuyHold',BH),('Above200',T200),('A_expert',A),('B_learner',B)]:
    s,tr=run(p); out[nm]=stats(nm,s,tr)
print('cost multiplier',M)
if M==1.0:
    yr=pd.DataFrame({k:v.groupby(v.index.year).apply(lambda x:(1+x).prod()-1)*100 for k,v in out.items()}).round(1)
    print(yr)
    sA,_=run(A); d=df[W].copy(); d['gross_long']=d.r
    print('\nNext-day Nifty return (bp) by condition, 2018+:'); print((d.groupby('cond').r.agg(['mean','count'])*[10000,1]).round(1))
    print('\nBy OI reading:'); print((d.groupby('oib').r.agg(['mean','count'])*[10000,1]).round(1))
    d['pcrq']=pd.qcut(d.pcr,5,labels=['lowest','low','mid','high','highest'])
    print('\nBy put-call ratio fifth:'); print((d.groupby('pcrq',observed=True).r.agg(['mean','count'])*[10000,1]).round(1))
    print('\nExposure A long/short/flat %:',(A[W]==1).mean().round(3),(A[W]==-1).mean().round(3),(A[W]==0).mean().round(3))
    print('Picks:'); [print(y,p) for y,p in picks.items()]
    pd.DataFrame(out).to_csv('/mnt/project-files/trading-review/regime/daily_returns.csv')

import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
from hmmlearn.hmm import GaussianHMM
x=pd.read_csv('/home/claude/openalgo-data/context/daily/_NSEI.csv'); x['d']=pd.to_datetime(x.timestamp_utc.str[:10])
p=x.groupby('d').close.last(); r=p.pct_change().dropna()
F=pd.DataFrame(index=r.index)
for h in (5,10,21):
    F[f'm{h}']=r.ewm(halflife=h).mean()
    F[f'dd{h}']=np.log(np.sqrt((np.minimum(r,0)**2).ewm(halflife=h).mean())+1e-6)
F=F.iloc[30:]; r=r.loc[F.index]
def dp(Z,mu,lam):
    T=len(Z); K=len(mu); cost=((Z[:,None,:]-mu[None])**2).sum(2)
    V=cost[0].copy(); B=np.zeros((T,K),int)
    for t in range(1,T):
        tr=V[:,None]+lam*(1-np.eye(K)); B[t]=tr.argmin(0); V=tr.min(0)+cost[t]
    s=np.zeros(T,int); s[-1]=V.argmin()
    for t in range(T-1,0,-1): s[t-1]=B[t,s[t]]
    return s
def fit_jm(Z,lam,K=2,seed=0):
    rng=np.random.default_rng(seed); best=None
    for it in range(5):
        mu=Z[rng.choice(len(Z),K,replace=False)]
        for _ in range(15):
            s=dp(Z,mu,lam)
            mu=np.array([Z[s==k].mean(0) if (s==k).any() else Z[rng.integers(len(Z))] for k in range(K)])
        loss=((Z-mu[s])**2).sum()+lam*(np.diff(s)!=0).sum()
        if best is None or loss<best[0]: best=(loss,mu,s)
    return best[1],best[2]
def run(model,lam=None):
    state=pd.Series(np.nan,index=F.index)
    for Y in range(2011,2027):
        tr=F.index.year<Y; te=F.index.year==Y
        if te.sum()==0: continue
        m,sd=F[tr].mean(),F[tr].std(); Z=((F-m)/sd).values
        Ztr=Z[tr]
        if model=='jm':
            mu,s=fit_jm(Ztr,lam)
            good=np.argmax([r[tr][s==k].mean() if (s==k).any() else -9 for k in range(2)])
            for i in np.where(te)[0]:
                st=dp(Z[max(0,i-250):i+1],mu,lam)[-1]; state.iat[i]=1.0 if st==good else 0.0
        else:
            h=GaussianHMM(2,covariance_type='full',n_iter=200,random_state=0).fit(Ztr)
            s=h.predict(Ztr); good=np.argmax([r[tr][s==k].mean() for k in range(2)])
            for i in np.where(te)[0]:
                pr=h.predict_proba(Z[max(0,i-250):i+1])[-1]; state.iat[i]=1.0 if pr[good]>0.5 else 0.0
    return state
cash=0.06/252; div=0.013/252; C=0.001
def bt(state):
    pos=state.shift(1)  # decided at close t, in place from close t+1 -> earns return of t+2: shift 1 on returns indexed by day
    pos=state.shift(1).reindex(r.index)  # state at t-1 earns r_t (r_t = close t / close t-1) => one-day delay already: signal at close t-1, trade at close t-1? use shift(2) for full delay
    pos=state.shift(2).reindex(r.index)
    W=r.index.year>=2011; pos=pos[W].fillna(1); rr=r[W]
    ch=pos.diff().abs().fillna(0)
    net=pos*(rr+div)+(1-pos)*cash-ch*C
    return net,int(ch.sum())
def stats(name,net,bh,sw):
    eq=(1+net).cumprod(); yrs=len(net)/252
    ex=net-bh; t=ex.mean()/ex.std()*np.sqrt(len(ex))
    print(f"{name:14s} {(eq.iat[-1]**(1/yrs)-1)*100:5.1f}%/yr  Sharpe {(net.mean()-cash)/net.std()*np.sqrt(252):4.2f}  worst fall {(eq/eq.cummax()-1).min()*100:6.1f}%  switches {sw:4d}  t vs hold {t:5.2f}")
    return eq
W=r.index.year>=2011; bh=(r[W]+div)
stats('Hold Nifty',bh,bh,0)
res={}
for lam in (10,30,100):
    s=run('jm',lam); net,sw=bt(s); res[f'JM{lam}']=(s,net); stats(f'JumpModel {lam}',net,bh,sw)
s=run('hmm'); net,sw=bt(s); res['HMM']=(s,net); stats('HMM',net,bh,sw)
# detection lag for big falls: peak dates
eqb=(1+bh).cumprod(); dd=eqb/eqb.cummax()-1
falls=[]; inf=False
for d,v in dd.items():
    if not inf and v<-0.10:
        pk=eqb[:d].idxmax(); falls.append((pk,d)); inf=True
    if inf and v>-0.02: inf=False
print('\nBig falls (peak date, date -10% hit): days from peak until each model went to cash, and the fall from peak at that point')
for pk,d10 in falls:
    trough=eqb[pk:].iloc[:300].idxmin(); depth=dd[trough]
    row=f"{pk.date()} (fell {depth*100:.0f}%): "
    for k,(s,net) in res.items():
        ss=s.shift(2).reindex(r.index)[pk:trough]
        z=ss[ss==0]
        if len(z): dlag=(z.index[0]-pk).days; at=(eqb[z.index[0]]/eqb[pk]-1)*100; row+=f"{k} {dlag}d at {at:.0f}%  "
        else: row+=f"{k} never  "
    print(row)
yr=pd.DataFrame({k:v[1].groupby(v[1].index.year).apply(lambda x:(1+x).prod()-1)*100 for k,v in res.items()}); yr['Hold']=bh.groupby(bh.index.year).apply(lambda x:(1+x).prod()-1)*100
print(yr.round(1).to_string())

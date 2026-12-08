import pandas as pd, numpy as np, glob
D='/home/claude/openalgo-data/'
fut=[];pcr=[]
for f in sorted(glob.glob(D+'nse_fo_eod/nifty_fo_*.csv.gz')):
    df=pd.read_csv(f,usecols=['date','instrument','expiry','kind','close','settle','open_interest'])
    fut.append(df[df.instrument=='FUTIDX'])
    o=df[df.instrument=='OPTIDX'].groupby(['date','kind']).open_interest.sum().unstack()
    pcr.append(o)
fut=pd.concat(fut); pcr=pd.concat(pcr)
fut['date']=pd.to_datetime(fut.date); fut['expiry']=pd.to_datetime(fut.expiry)
pcr.index=pd.to_datetime(pcr.index); pcr['pcr']=pcr['PE']/pcr['CE']
fut.to_pickle('/home/claude/myscripts/fut.pkl'); pcr.to_pickle('/home/claude/myscripts/pcr.pkl')
print(len(fut), fut.date.min(), fut.date.max(), fut.date.nunique()); print(pcr.pcr.describe())

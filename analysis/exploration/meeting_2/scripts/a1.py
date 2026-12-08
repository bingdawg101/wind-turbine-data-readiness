import pandas as pd, numpy as np
pd.set_option('display.width',220,'display.max_rows',300,'display.max_columns',40)
ev=pd.read_pickle('ev_A.pkl')
ev['s']=pd.to_datetime(ev.event_start,format='%d.%m.%Y %H:%M');ev['e']=pd.to_datetime(ev.event_end,format='%d.%m.%Y %H:%M')
fr=[]
for a in (0,10,11,13,21):
    d=pd.read_pickle(f'wfa_{a}.pkl'); d['time_stamp']=pd.to_datetime(d.time_stamp)
    d['ds']=(d.id.diff()!=1).cumsum()-1
    fr.append(d)
D=pd.concat(fr,ignore_index=True)
# map dataset->event
rows=[]
mp={}
for (a,k),g in D.groupby(['asset_id','ds']):
    m=ev[ev.asset==a]
    hit=[]
    for _,r in m.iterrows():
        x=g[g.id==r.event_start_id]; y=g[g.id==r.event_end_id]
        if len(x)==1 and len(y)==1 and x.time_stamp.iloc[0]==r.s and y.time_stamp.iloc[0]==r.e: hit.append(r.event_id)
    mp[(a,k)]=hit
    gap=g.time_stamp.diff()
    exp=(g.time_stamp.max()-g.time_stamp.min())/pd.Timedelta('10min')+1
    rows.append(dict(asset=a,ds=k,n=len(g),id0=g.id.iloc[0],mono=g.id.is_monotonic_increasing,t0=g.time_stamp.min(),t1=g.time_stamp.max(),events=hit,dup=g.time_stamp.duplicated().sum(),neg=(gap<pd.Timedelta(0)).sum(),gaps=(gap>pd.Timedelta('10min')).sum(),maxgap=gap.max(),miss=round(100*(exp-len(g))/exp,2),pred_n=(g.train_test=='prediction').sum()))
print(pd.DataFrame(rows).to_string())
D['event_id']=[mp[(a,k)][0] if len(mp[(a,k)])==1 else -1 for a,k in zip(D.asset_id,D.ds)]
print('total',len(D),'dup ts per asset',D.groupby('asset_id').time_stamp.apply(lambda s:s.duplicated().sum()).to_dict())
print('status counts\n',D.status_type_id.value_counts().sort_index())
print('train_test',D.train_test.value_counts().to_dict())
# prediction start vs event start
for (a,k),g in D.groupby(['asset_id','ds']):
    p=g[g.train_test=='prediction']
    print(a,k,mp[(a,k)],'pred',p.time_stamp.min(),p.time_stamp.max(),'ev',ev[ev.event_id.isin(mp[(a,k)])][['s','e']].values.tolist()[:1])
# same physical rows across datasets? overlap agreement
print(D.columns.tolist())
D.to_pickle('wfa_all.pkl')

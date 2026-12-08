import pandas as pd, numpy as np
pd.set_option('display.width',220,'display.max_rows',400,'display.max_columns',40)
D=pd.read_pickle('wfa_all.pkl')
ev=pd.read_pickle('ev_A.pkl'); ev['s']=pd.to_datetime(ev.event_start,format='%d.%m.%Y %H:%M');ev['e']=pd.to_datetime(ev.event_end,format='%d.%m.%Y %H:%M')
K=['wind_speed_3_avg','power_30_avg','sensor_13_avg','sensor_18_avg','sensor_0_avg','sensor_50']
D['h']=pd.util.hash_pandas_object(D[K].round(6),index=False)
print('### 1. where else do rows of the two odd datasets exist?')
for a,e in [(0,71),(10,40)]:
    x=D[(D.asset_id==a)&(D.event_id==e)]
    # informative rows only: generating
    q=x[x.power_30_avg>0.05]
    o=D[D.event_id!=e]
    m=q[['h','time_stamp','id']].merge(o[['h','asset_id','event_id','time_stamp']],on='h',suffixes=('','_o'))
    m['shift']=m.time_stamp-m.time_stamp_o
    print('event',e,'asset',a,'generating rows',len(q),'with exact match elsewhere',m.id.nunique())
    print(m.groupby(['asset_id','shift']).id.nunique().sort_values(ascending=False).head(6).to_string())
    print('self rows matched in own asset by ANY time, top shifts done; ambient by month vs peers:')
    p=D[(D.asset_id==a)&(D.event_id!=e)]
    print(pd.DataFrame({'odd':x.groupby(x.time_stamp.dt.to_period('M')).sensor_0_avg.mean(),'peer':p.groupby(p.time_stamp.dt.to_period('M')).sensor_0_avg.mean(),'odd_ws':x.groupby(x.time_stamp.dt.to_period('M')).wind_speed_3_avg.mean(),'peer_ws':p.groupby(p.time_stamp.dt.to_period('M')).wind_speed_3_avg.mean()}).round(1).dropna(how='all').to_string())
# same-time correlation of hourly wind between odd sets and every clean dataset/asset
print('### hourly wind corr at zero lag, odd vs clean turbine and lag search +-7d')
clean=D[~D.event_id.isin([71,40])]
base={a:g.drop_duplicates('time_stamp').set_index('time_stamp').wind_speed_3_avg.resample('1h').mean() for a,g in clean.groupby('asset_id')}
for e in (71,40):
    x=D[D.event_id==e].drop_duplicates('time_stamp').set_index('time_stamp').wind_speed_3_avg.resample('1h').mean()
    print('event',e,{a:round(x.corr(b),3) for a,b in base.items()})
    b=base[list(base)[0]]
    print(' lag(h)->corr with asset0-clean',{L:round(x.shift(L,freq='h').corr(b),3) for L in (-48,-24,-12,-6,-3,-2,-1,0,1,2,3,6,12,24,48)})
print('clean vs clean',round(base[0].corr(base[11]),3),round(base[10].corr(base[13]),3))
print('### 2. status vs labelled windows (clean datasets only)')
C=clean.sort_values(['asset_id','time_stamp','ds']).drop_duplicates(['asset_id','time_stamp']).copy()
C['anom']=False;C['norm']=False
for _,r in ev.iterrows():
    m=(C.asset_id==r.asset)&C.time_stamp.between(r.s,r.e)
    C.loc[m,'anom' if r.event_label=='anomaly' else 'norm']=True
print(pd.crosstab([C.anom,C.norm],C.status_type_id))
print(C.groupby('asset_id').apply(lambda g:pd.Series({'nz':(g.status_type_id!=0).sum(),'nz_in_anom':((g.status_type_id!=0)&g.anom).sum(),'anom':g.anom.sum()})))
print('per event status in window, transition at start?')
out=[]
for _,r in ev.iterrows():
    g=D[(D.asset_id==r.asset)&(D.event_id==r.event_id)].sort_values('id')
    w=g[g.id.between(r.event_start_id,r.event_end_id)]; bef=g[(g.id<r.event_start_id)&(g.id>=r.event_start_id-144*3)]; aft=g[(g.id>r.event_end_id)&(g.id<=r.event_end_id+144)]
    out.append(dict(ev=r.event_id,asset=r.asset,lab=r.event_label,win=w.status_type_id.value_counts(normalize=True).round(3).to_dict(),before3d=bef.status_type_id.value_counts(normalize=True).round(3).to_dict(),after1d=aft.status_type_id.value_counts(normalize=True).round(3).to_dict(),pw_med=round(w.power_30_avg.median(),3),pw_gen=round((w.power_30_avg>0.02).mean(),3)))
print(pd.DataFrame(out).sort_values(['lab','ev']).to_string())
print('nonzero spell lengths clean, asset 11')
g=C[C.asset_id==11].sort_values('time_stamp'); sp=(g.status_type_id!=g.status_type_id.shift()).cumsum()
s=g.groupby(sp).agg(st=('status_type_id','first'),t0=('time_stamp','first'),t1=('time_stamp','last'),n=('id','size'),pw=('power_30_avg','median'),an=('anom','mean'))
print(s[s.st!=0].sort_values('n',ascending=False).head(10).to_string())
C.to_pickle('wfa_clean.pkl')
print('### 3. denormalisation')
print('2000/2050',2000/2050,'1000/2050',1000/2050)
for k in (2050,):
    a=C.sensor_31_avg*k; print('s31 x2050 avg>max%',round(((a-C.sensor_31_max)>1).mean()*100,3),'avg<min%',round(((C.sensor_31_min-a)>1).mean()*100,3))
kw=C.sensor_50*6/1000; p=C.power_30_avg*2050
print('energy vs power corr',round(kw.corr(p),5),'abs diff kW pct',(kw-p).abs().quantile([.5,.9,.99,.999]).round(2).to_dict())
d0=(kw-p); print('power/energy >100kW mismatch %',round((d0.abs()>100).mean()*100,3),'n',(d0.abs()>100).sum())

import pandas as pd, numpy as np
pd.set_option('display.width',230,'display.max_rows',300,'display.max_columns',40,'display.max_colwidth',50)
C=pd.read_pickle('wfa_clean.pkl').sort_values(['asset_id','time_stamp'])
D=pd.read_pickle('wfa_all.pkl')
feat=pd.read_pickle('feat_A.pkl').set_index('sensor_name').description
temps=[c for c in C.columns if c.endswith('_avg') and (feat.get(c[:-4]) or '').startswith('Temp')]+['sensor_0_avg','sensor_43_avg']
temps=sorted(set(temps))
print('### implausible temps: per channel max, rows>=150C');
x=pd.DataFrame({c:[C[c].max(),C[c].min(),(C[c]>=150).sum(),(C[c]==205).sum()] for c in temps},index=['max','min','n>=150','n==205']).T
print(x[(x['n>=150']>0)|(x['max']>120)|(x['min']<-15)].to_string())
hi=C[(C[temps]>=150).any(axis=1)]
print('rows with any temp>=150:',len(hi)); print(hi.groupby('asset_id').size().to_dict(), 'status',hi.status_type_id.value_counts().to_dict(),'in anom',hi.anom.sum())
for c in temps:
    if (C[c]>=150).sum()==0: continue
    g=C[C[c]>=150]; 
    print(c,(feat.get(c[:-4]) or '')[:45],len(g),g.groupby(['asset_id','status_type_id']).size().to_dict(),g[c].value_counts().head(3).to_dict())
    z=g.assign(sp=(g.time_stamp.diff()>pd.Timedelta('2h')).cumsum()).groupby(['asset_id','sp']).agg(t0=('time_stamp','first'),t1=('time_stamp','last'),n=('id','size'),st=('status_type_id',lambda s:s.value_counts().to_dict()),p=('power_30_avg','median'),an=('anom','mean'))
    print(z.head(12).round(3).to_string())
print('### implausible jump before 205 on asset 10')
a=C[C.asset_id==10].set_index('time_stamp')
print(a.loc['2023-01-15 08:00':'2023-01-16 16:00',['status_type_id','sensor_13_avg','sensor_14_avg','sensor_18_avg','power_30_avg','wind_speed_3_avg']].iloc[::9].round(2).to_string())
print('### in training with status 0?')
for ev_,df in D[(D.asset_id==10)&(~D.event_id.isin([]))].groupby('event_id'):
    t=df[(df.train_test=='train')&(df[['sensor_13_avg','sensor_14_avg']].max(axis=1)>=150)]; print(ev_,len(t),'status0',(t.status_type_id==0).sum(), 'pred',((df.train_test=='prediction')&(df[['sensor_13_avg','sensor_14_avg']].max(axis=1)>=150)).sum())
print('### frozen wind asset 21 vs peers')
w=C.pivot_table(index='time_stamp',columns='asset_id',values='wind_speed_3_avg')
print(w.loc['2022-11-03 20:20':'2022-11-04 08:10'].describe().loc[['mean','min','max','std']].round(2).to_string())
print(w.loc['2022-11-02 12:10':'2022-11-02 14:10'].describe().loc[['mean','std']].round(2).to_string())
b=C[(C.asset_id==21)].set_index('time_stamp').loc['2022-11-03 20:00':'2022-11-04 14:20']
print(b[['status_type_id','wind_speed_3_avg','wind_speed_3_std','sensor_1_avg','sensor_13_avg','sensor_0_avg','sensor_18_avg','power_30_avg','train_test']].iloc[::12].round(3).to_string())
print('train rows in these frozen spells, asset21 status0', ((C.asset_id==21)&(C.status_type_id==0)&(C.wind_speed_3_avg==0.4)&(C.wind_speed_3_std==0)).sum())
print('ws_std==0 rows by asset,status');print(C[C.wind_speed_3_std==0].groupby(['asset_id','status_type_id']).size().to_string())
print('wind low-reading cross-check: asset ws<=0.5 while farm median >=4',((w.sub(w.median(axis=1),axis=0).lt(-3.5))&(w.lt(0.6))).sum().to_dict())

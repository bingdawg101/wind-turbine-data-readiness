import pandas as pd, numpy as np
pd.set_option('display.width',220,'display.max_rows',300,'display.max_columns',40)
D=pd.read_pickle('wfa_all.pkl')
ev=pd.read_pickle('ev_A.pkl'); ev['s']=pd.to_datetime(ev.event_start,format='%d.%m.%Y %H:%M');ev['e']=pd.to_datetime(ev.event_end,format='%d.%m.%Y %H:%M')
print('rows',len(D),'dups',D.duplicated(['asset_id','time_stamp']).sum(), D.duplicated(['asset_id','time_stamp']).mean())
print('### A cross-dataset agreement at same asset+timestamp')
cols=['wind_speed_3_avg','power_30_avg','sensor_13_avg','sensor_0_avg','sensor_18_avg','sensor_50','status_type_id']
for c in cols:
    n=D.groupby(['asset_id','time_stamp'])[c].nunique()
    n=n[D.groupby(['asset_id','time_stamp']).size()>1]
    print(c,'multi-ts',len(n),'disagree',(n>1).sum())
print('### B clock changes: rows/hour, each dataset covering date')
for day,hrs in [('2022-03-27',(0,4)),('2022-10-30',(0,4)),('2023-03-26',(0,4)),('2023-10-29',(0,4))]:
    x=D[(D.time_stamp>=day+' 00:00')&(D.time_stamp<day+' 05:00')]
    t=x.groupby(['asset_id','ds',x.time_stamp.dt.hour]).size().unstack(fill_value=0)
    print(day); print(t.to_string())
print('### C contamination')
A=ev[ev.event_label=='anomaly']
out=[]
for (a,k),g in D.groupby(['asset_id','ds']):
    me=g.event_id.iloc[0]; tr=g[g.train_test=='train']
    hits={}
    for _,r in A[(A.asset==a)&(A.event_id!=me)].iterrows():
        n=tr.time_stamp.between(r.s,r.e).sum()
        if n: hits[int(r.event_id)]=int(n)
    pr=g[g.train_test=='prediction']
    ph={int(r.event_id):int(pr.time_stamp.between(r.s,r.e).sum()) for _,r in A[(A.asset==a)&(A.event_id!=me)].iterrows() if pr.time_stamp.between(r.s,r.e).sum()}
    out.append(dict(asset=a,event=me,label=ev[ev.event_id==me].event_label.iloc[0],train=len(tr),train_in_other_anomaly=hits,pct=round(100*sum(hits.values())/len(tr),2),pred_overlap_other=ph,train_status_nonzero=round(100*(tr.status_type_id!=0).mean(),1)))
print(pd.DataFrame(out).to_string())
print('train_test ordering: any train after prediction?', D.groupby(['asset_id','ds']).apply(lambda g:(g.train_test.map({'train':0,'prediction':1}).diff()<0).sum()).sum())
print('### D physical unique rows, status, power')
U=D.sort_values(['asset_id','time_stamp','ds']).drop_duplicates(['asset_id','time_stamp'])
print('unique',len(U)); print(U.groupby(['asset_id','status_type_id']).size().unstack())
print('power range',U.power_30_avg.min(),U.power_30_avg.max(),'pct',U.power_30_avg.quantile([.001,.5,.999]).to_dict())
print('power by status/wind bin')
U['wb']=pd.cut(U.wind_speed_3_avg,[0,3,5,7,9,11,13,16,40],right=False)
print(U.groupby(['status_type_id','wb'],observed=True).power_30_avg.agg(['size','median',lambda s:(s<=0.005).mean()]).round(3).to_string())
print('### F identities (unique rows)')
ang=lambda x:(x+180)%360-180
ss=ang(U.sensor_1_avg-U.sensor_2_avg-U.sensor_42_avg)
print('s1-s2-s42 abs err pct',ss.abs().quantile([.5,.9,.99,.999,1]).round(2).to_dict(),'frac<0.2deg',(ss.abs()<0.2).mean())
d=U.wind_speed_3_avg-U.wind_speed_4_avg
print('ws3-ws4 by bin'); print(U.assign(d=d,eq=(d.abs()<1e-9)).groupby('wb',observed=True).agg(n=('d','size'),eq=('eq','mean'),mean_d=('d','mean'),std_d=('d','std'),r=('d',lambda s:np.nan)).round(3).to_string())
print('corr ws3,ws4',U[['wind_speed_3_avg','wind_speed_4_avg']].corr().iloc[0,1])
print('ws identical by status & power>0.05'); print(U.assign(eq=(d.abs()<1e-9),gen=U.power_30_avg>0.02).groupby(['status_type_id','gen']).eq.agg(['size','mean']).round(3))
print('s51==47+48+49',((U.sensor_51-U.sensor_47-U.sensor_48-U.sensor_49).abs()<1e-6).mean(),'s50==44+45+46',((U.sensor_50-U.sensor_44-U.sensor_45-U.sensor_46).abs()<1e-6).mean())
print(U[['sensor_44','sensor_45','sensor_46','sensor_47','sensor_48','sensor_49','sensor_50','sensor_51']].describe().T[['min','50%','max']])
print('### G consistency')
for s in ['wind_speed_3','sensor_5','sensor_18','reactive_power_27','reactive_power_28','power_29','power_30','sensor_31','sensor_52']:
    a,mx,mn=U[s+'_avg'],U[s+'_max'],U[s+'_min']
    print(s,'avg>max',round(((a-mx)>1e-6).mean()*100,3),'avg<min',round(((mn-a)>1e-6).mean()*100,3),'nan%',round(a.isna().mean()*100,3),'min',a.min(),'max',a.max())
print('nan pct top'); print(U.isna().mean().sort_values(ascending=False).head(12).round(4).to_string())
print('### H shared gaps')
g=[]
for a,x in U.groupby('asset_id'):
    x=x.sort_values('time_stamp'); gp=x.time_stamp.diff(); m=gp>pd.Timedelta('1h')
    for t,dt in zip(x.time_stamp[m],gp[m]): g.append((a,t-dt,t,dt))
G=pd.DataFrame(g,columns=['a','from','to','dt'])
print(len(G)); print(G.groupby(['from','to']).a.agg(lambda s:sorted(s)).reset_index().assign(dt=lambda z:z.to-z['from']).sort_values('from').to_string())
U.to_pickle('wfa_unique.pkl')

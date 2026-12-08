import pandas as pd, numpy as np
from db import eng
pd.set_option('display.width',230,'display.max_rows',300,'display.max_columns',40,'display.max_colwidth',50)
C=pd.read_pickle('wfa_clean.pkl').sort_values(['asset_id','time_stamp'])
print('### full FPR by wind bin (6h run, % of rows)')
gap=(C.groupby('asset_id').time_stamp.diff()!=pd.Timedelta('10min')).values
def run(c):
    v=C[c].values;b=gap|np.r_[True,v[1:]!=v[:-1]];r=np.cumsum(b);return r,np.bincount(r)[r]
wb=pd.cut(C.wind_speed_3_avg,[0,3,5,11,13,40],right=False,labels=['<3','3-5','5-11','11-13','13+'])
L={}
for c in ['sensor_0_avg','sensor_13_avg','sensor_41_avg','sensor_42_avg','sensor_5_avg','sensor_52_avg','sensor_18_avg','sensor_26_avg','sensor_22_avg','wind_speed_3_avg','power_30_avg']:
    r,l=run(c);L[c]=(r,l);print(c.ljust(18),pd.Series(l>=36).groupby(wb.values,observed=True).mean().mul(100).round(1).to_dict())
print('### longest runs per key channel (any power)')
for c in ['wind_speed_3_avg','wind_speed_4_avg','sensor_1_avg','sensor_2_avg','sensor_18_avg','sensor_23_avg','sensor_14_avg','sensor_37_avg','sensor_42_avg','power_29_avg','power_30_avg','sensor_0_avg','sensor_13_avg']:
    r,l=run(c);df=pd.DataFrame({'r':r,'t':C.time_stamp.values,'a':C.asset_id.values,'v':C[c].values,'p':C.power_30_avg.values,'w':C.wind_speed_3_avg.values,'wstd':C.wind_speed_3_std.values,'st':C.status_type_id.values})
    g=df.groupby('r').agg(a=('a','first'),t0=('t','first'),t1=('t','last'),n=('p','size'),val=('v','first'),pmed=('p','median'),pmax=('p','max'),wmean=('w','mean'),wstdm=('wstd','mean'),st=('st','max')).sort_values('n',ascending=False).head(4)
    print(c);print(g.round(3).to_string(header=False))
print('### simultaneous freeze across independent channels')
chs=['wind_speed_3_avg','sensor_1_avg','sensor_18_avg','sensor_23_avg','sensor_32_avg','power_30_avg','sensor_50','sensor_51']
same=np.vstack([np.r_[False,C[c].values[1:]==C[c].values[:-1]] for c in chs]).T&~gap[:,None]
cnt=same.sum(1); print('rows by #channels unchanged from previous row',pd.Series(cnt).value_counts().sort_index().to_dict())
A=C.assign(all8=cnt==len(chs))
print('all-8 unchanged rows',A.all8.sum(),'power>0.02:',(A.all8&(A.power_30_avg>.02)).sum()); print(A[A.all8].groupby(['asset_id',A.time_stamp.dt.date]).size().sort_values(ascending=False).head(10).to_string())
print('### wind frozen while power moves: wind_speed_3_avg unchanged >=1h with std>0.3 or power varying')
r,l=run('wind_speed_3_avg')
df=pd.DataFrame({'r':r,'a':C.asset_id.values,'t':C.time_stamp.values,'p':C.power_30_avg.values,'v':C.wind_speed_3_avg.values,'s':C.wind_speed_3_std.values,'ws4':C.wind_speed_4_avg.values})
g=df.groupby('r').agg(a=('a','first'),t0=('t','first'),n=('p','size'),v=('v','first'),prange=('p',lambda x:x.max()-x.min()),s=('s','mean'),ws4r=('ws4',lambda x:x.max()-x.min()))
print('runs>=6',(g.n>=6).sum(),'>=12',(g.n>=12).sum(),'>=36',(g.n>=36).sum()); print(g[g.n>=9].sort_values('n',ascending=False).head(15).round(3).to_string())
print('ws std==0 rows while power>0.05',((C.wind_speed_3_std==0)&(C.power_30_avg>.05)).sum())
print('### status-4 spells WFA')
sp=[]
for a,g in C.groupby('asset_id'):
    i=(g.status_type_id!=g.status_type_id.shift()).cumsum()
    s=g.groupby(i).agg(st=('status_type_id','first'),t0=('time_stamp','first'),t1=('time_stamp','last'),an=('anom','mean'));s['a']=a;sp.append(s)
S=pd.concat(sp);S['d']=(S.t1-S.t0)/pd.Timedelta('1D');s4=S[S.st==4];s3=S[S.st==3]
print('s4 spells',len(s4),'approx14d',s4.d.between(13.9,14.1).sum(),'labelled',(s4.an>0).sum(),'unlabelled',(s4.an==0).sum(),'| s3 spells',len(s3),'approx3d',s3.d.between(2.9,3.1).sum())
print('### farm B,C: status-0 contamination and shift')
e=eng('CAREtoCompare')
for w,ws in (('B','wind_speed_59_avg'),('C','wind_speed_236_avg')):
    d=pd.read_sql(f"SELECT time_stamp,asset_id,id,train_test,status_type_id,{ws} ws FROM WF{w}_scada",e);d['time_stamp']=pd.to_datetime(d.time_stamp);d['ds']=(d.id.diff()!=1).cumsum()-1
    ev=pd.read_pickle(f'ev_{w}.pkl');ev['s']=pd.to_datetime(ev.event_start,format='%d.%m.%Y %H:%M');ev['e']=pd.to_datetime(ev.event_end,format='%d.%m.%Y %H:%M')
    dm={}
    for (a,k),g in d.groupby(['asset_id','ds']):
        for _,r in ev[ev.asset_id==a].iterrows():
            x=g[g.id==r.event_start_id]
            if len(x)==1 and x.time_stamp.iloc[0]==r.s: dm[(a,k)]=r.event_id
    A=ev[ev.event_label=='anomaly'];tot=tot0=0;rows=[]
    for (a,k),g in d.groupby(['asset_id','ds']):
        tr=g[g.train_test=='train'];m=np.zeros(len(tr),bool)
        for _,r in A[(A.asset_id==a)&(A.event_id!=dm.get((a,k)))].iterrows(): m|=tr.time_stamp.between(r.s,r.e).values
        rows.append(dict(a=a,ev=dm.get((a,k)),train=len(tr),c=int(m.sum()),c0=int((m&(tr.status_type_id==0).values).sum())))
    R=pd.DataFrame(rows);R['pct']=100*R.c/R.train;R['pct0']=100*R.c0/R.train
    print(w,'datasets',len(R),'contaminated',(R.c>0).sum(),'contaminated rows',R.c.sum(),'of which status0',R.c0.sum(),'max pct',round(R.pct.max(),2),'max pct status0',round(R.pct0.max(),2)); print(R.sort_values('pct0',ascending=False).head(5).round(2).to_string())
    # shift search
    res=[]
    for a,x in d.groupby('asset_id'):
        dss={k:g.drop_duplicates('time_stamp').set_index('time_stamp').ws.round(4) for k,g in x.groupby('ds')}
        ks=list(dss)
        for i in range(len(ks)):
            for j in range(i+1,len(ks)):
                P,Q=dss[ks[i]],dss[ks[j]];n=len(P.index.intersection(Q.index))
                if n<500: continue
                ag=(P.loc[P.index.intersection(Q.index)]==Q.loc[P.index.intersection(Q.index)]).mean()
                if ag<.99:
                    best=(0,0)
                    for L in (-24,-23,-1,1,23,24,-48,48):
                        q=Q.copy();q.index=q.index+pd.Timedelta(hours=L);I=P.index.intersection(q.index)
                        f=(P.loc[I]==q.loc[I]).mean()
                        if f>best[1]:best=(L,round(f,3))
                    res.append(dict(a=a,evi=dm.get((a,ks[i])),evj=dm.get((a,ks[j])),n=n,agree=round(ag,3),bestlag=best[0],f=best[1]))
    Q=pd.DataFrame(res);print(w,'disagreeing pairs',len(Q));
    if len(Q):print(Q.to_string());print('freq of event among pairs',pd.concat([Q.evi,Q.evj]).value_counts().head(12).to_dict())
    print('dataset t0 for those',d.groupby(['asset_id','ds']).time_stamp.min().reset_index().assign(ev=lambda z:[dm.get((a,k)) for a,k in zip(z.asset_id,z.ds)]).query('ev in @Q.evi or ev in @Q.evj').head(20).to_string() if len(Q) else '')

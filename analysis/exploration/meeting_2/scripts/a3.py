import pandas as pd, numpy as np, itertools
pd.set_option('display.width',220,'display.max_rows',400,'display.max_columns',40)
D=pd.read_pickle('wfa_all.pkl')
K=['wind_speed_3_avg','power_30_avg','sensor_13_avg','sensor_18_avg']
def key(df): return df[K].round(6)
print('### pairwise disagreement + best lag')
res=[]
for a,x in D.groupby('asset_id'):
    dss={k:g.drop_duplicates('time_stamp').set_index('time_stamp')[K] for k,g in x.groupby('ds')}
    for i,j in itertools.combinations(dss,2):
        A,B=dss[i],dss[j]; idx=A.index.intersection(B.index)
        if len(idx)<500: continue
        neq=(A.loc[idx,K].round(6).ne(B.loc[idx,K].round(6))).any(axis=1)
        best={}
        for L in [-120,-60,-10,0,10,60,120]:
            b=B.copy(); b.index=b.index+pd.Timedelta(minutes=L)
            id2=A.index.intersection(b.index)
            best[L]=round(float((A.loc[id2,'wind_speed_3_avg'].round(6)==b.loc[id2,'wind_speed_3_avg'].round(6)).mean()),3)
        res.append(dict(a=a,i=i,j=j,n=len(idx),disagree=round(neq.mean(),3),first=neq[neq].index.min() if neq.any() else None,last=neq[neq].index.max() if neq.any() else None,**{f'L{k}':v for k,v in best.items()}))
R=pd.DataFrame(res); print(R.to_string())
print('### when do disagreements occur (asset 0, pair by month)')
x=D[D.asset_id==0]
A=x[x.ds==3].drop_duplicates('time_stamp').set_index('time_stamp');B=x[x.ds==1].drop_duplicates('time_stamp').set_index('time_stamp');idx=A.index.intersection(B.index)
ne=(A.loc[idx,K].round(6).ne(B.loc[idx,K].round(6))).any(axis=1); print(ne.groupby(ne.index.to_period('M')).mean().round(3).to_string())
print('### sensor_31')
U=pd.read_pickle('wfa_unique.pkl')
s=U[['sensor_31_avg','sensor_31_max','sensor_31_min','sensor_31_std','reactive_power_27_avg','reactive_power_28_avg','power_30_avg']]
print(s.describe().T[['min','50%','max']]); print(s.sample(8,random_state=1).round(4).to_string())
print('corr',s[['sensor_31_avg','sensor_31_max','sensor_31_min']].corr().round(3).to_string())
for c in ['sensor_31_max','sensor_31_min']:
    m=s[c].abs()>1e-3; print(c,'median avg/x',(s.sensor_31_avg[m]/s[c][m]).median())
print('avg-based scale fit: avg vs (max+min)/2 slope',np.polyfit((s.sensor_31_max+s.sensor_31_min)/2,s.sensor_31_avg,1))
print('by status share of avg>max',((s.sensor_31_avg-s.sensor_31_max)>1e-6).groupby(U.status_type_id).mean().round(3).to_dict())
print('### status of anomaly rows in others training')
ev=pd.read_pickle('ev_A.pkl'); ev['s']=pd.to_datetime(ev.event_start,format='%d.%m.%Y %H:%M');ev['e']=pd.to_datetime(ev.event_end,format='%d.%m.%Y %H:%M')
for _,r in ev[ev.event_label=='anomaly'].iterrows():
    w=D[(D.asset_id==r.asset)&(D.event_id==r.event_id)&(D.id.between(r.event_start_id,r.event_end_id))]
    print(r.event_id,r.asset,r.event_description[:26],len(w),'pct status0',round(100*(w.status_type_id==0).mean(),1),'train_test',w.train_test.value_counts().to_dict())
print('### status0 stopped above 5 m/s')
z=U[(U.status_type_id==0)&(U.wind_speed_3_avg>=5)]
print(len(z),(z.power_30_avg<=0.005).sum(),round((z.power_30_avg<=0.005).mean()*100,2))
z2=U[(U.status_type_id!=0)&(U.wind_speed_3_avg>=5)]; print('non0 >=5ms producing >0.05',round((z2.power_30_avg>0.05).mean()*100,1),len(z2))
print('total identity failures');
r=(U.sensor_50-U.sensor_44-U.sensor_45-U.sensor_46).abs(); print(r[r>1e-6].describe().round(1).to_dict())

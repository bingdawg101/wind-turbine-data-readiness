import pandas as pd, numpy as np
pd.set_option('display.width',230,'display.max_rows',400,'display.max_columns',40,'display.max_colwidth',60)
C=pd.read_pickle('wfa_clean.pkl').sort_values(['asset_id','time_stamp'])
feat=pd.read_pickle('feat_A.pkl').set_index('sensor_name').description
print('clean unique rows',len(C),'status0 >=5ms & power<=0.005:',(lambda z:(len(z),(z.power_30_avg<=.005).sum(),round((z.power_30_avg<=.005).mean()*100,2)))(C[(C.status_type_id==0)&(C.wind_speed_3_avg>=5)]))
z=C[(C.status_type_id!=0)&(C.wind_speed_3_avg>=5)];print('non0 >=5 ms producing>0.05',len(z),round((z.power_30_avg>.05).mean()*100,1))
print('### status spells, all assets')
sp=[]
for a,g in C.groupby('asset_id'):
    i=((g.status_type_id!=g.status_type_id.shift())).cumsum()
    s=g.groupby(i).agg(st=('status_type_id','first'),t0=('time_stamp','first'),t1=('time_stamp','last'),n=('id','size'),pw=('power_30_avg','median'),gen=('power_30_avg',lambda x:(x>.02).mean()),an=('anom','mean'),nm=('norm','mean')); s['asset']=a; sp.append(s)
S=pd.concat(sp); S['days']=(S.t1-S.t0)/pd.Timedelta('1D')
print(S[S.st!=0].sort_values(['asset','t0'])[['asset','st','t0','t1','days','n','pw','gen','an']].round(3).to_string())
num=[c for c in C.columns if c.endswith('_avg') or c in [f'sensor_{i}' for i in range(44,52)]]
print('### run-lengths')
gapbreak=C.groupby('asset_id').time_stamp.diff()!=pd.Timedelta('10min')
rows=[];runs_all=[]
wb=pd.cut(C.wind_speed_3_avg,[0,3,5,11,13,40],right=False)
gen=(C.power_30_avg>.02).values
rl={}
for c in num:
    v=C[c].values; b=gapbreak.values|np.r_[True,v[1:]!=v[:-1]]
    rid=np.cumsum(b); ln=np.bincount(rid)[rid]; rl[c]=ln
    u=np.unique(np.round(v[np.isfinite(v)],6)); res=np.median(np.diff(u)) if len(u)>1 else np.nan
    rows.append(dict(sensor=c,desc=(feat.get(c.replace('_avg',''),'') or '')[:40],uniq=len(u),res=round(res,5),constant=round((v==np.median(v)).mean()*100,1),r1h=round((ln>=6).mean()*100,1),r6h=round((ln>=36).mean()*100,1),r24h=round((ln>=144).mean()*100,1),max_d=round(ln.max()/144,1),r6h_gen=round((ln[gen]>=36).mean()*100,2)))
T=pd.DataFrame(rows); print(T.sort_values('r6h',ascending=False).to_string())
print('### 6h run FPR by wind bin for selected')
for c in ['sensor_0_avg','sensor_13_avg','sensor_12_avg','sensor_41_avg','sensor_42_avg','sensor_5_avg','sensor_18_avg','sensor_52_avg','wind_speed_3_avg','power_30_avg']:
    print(c,pd.Series(rl[c]>=36).groupby(wb.values,observed=True).mean().mul(100).round(1).to_dict())
print('### longest runs while generating, per sensor')
rec=[]
for c in num:
    v=C[c].values;b=gapbreak.values|np.r_[True,v[1:]!=v[:-1]];rid=np.cumsum(b)
    df=pd.DataFrame({'rid':rid,'t':C.time_stamp.values,'a':C.asset_id.values,'p':C.power_30_avg.values,'w':C.wind_speed_3_avg.values,'val':v,'st':C.status_type_id.values})
    g=df.groupby('rid').agg(t0=('t','first'),t1=('t','last'),a=('a','first'),n=('p','size'),p=('p','median'),pmin=('p','min'),pmax=('p','max'),w=('w','median'),wstd=('w','std'),val=('val','first'),st=('st','max'))
    g=g[(g.n>=6)&(g.p>.05)]
    g['sensor']=c; rec.append(g.sort_values('n',ascending=False).head(4))
R=pd.concat(rec).sort_values('n',ascending=False)
print(R[['sensor','a','t0','t1','n','val','p','pmin','pmax','w','wstd','st']].round(3).head(45).to_string())
print('### 19 energy/power mismatches')
d=(C.sensor_50*6/1000-C.power_30_avg*2050); m=C[d.abs()>100].assign(d=d)[['asset_id','time_stamp','status_type_id','wind_speed_3_avg','power_30_avg','sensor_50','d']]; print(m.round(3).to_string())

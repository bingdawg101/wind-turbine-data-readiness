import pandas as pd, numpy as np
from db import eng
pd.set_option('display.width',230,'display.max_rows',300,'display.max_columns',40,'display.max_colwidth',50)
e=eng('CAREtoCompare')
for w in 'BC':
    cols=pd.read_sql(f"SELECT column_name c FROM information_schema.columns WHERE table_schema='CAREtoCompare' AND table_name='WF{w}_scada'",e).c.tolist()
    ws=[c for c in cols if 'wind' in c.lower() and 'avg' in c.lower()][:1]; pw=[c for c in cols if c.lower().startswith('power') and 'avg' in c.lower()][:1]
    print(w,len(cols),cols[:6],'ws',ws,'pw',pw)
    use=['time_stamp','asset_id','id','train_test','status_type_id']+ws+pw
    d=pd.read_sql(f"SELECT {','.join(use)} FROM WF{w}_scada",e); d['time_stamp']=pd.to_datetime(d.time_stamp); d['ds']=(d.id.diff()!=1).cumsum()-1
    ev=pd.read_pickle(f'ev_{w}.pkl'); ev['s']=pd.to_datetime(ev.event_start,format='%d.%m.%Y %H:%M');ev['e']=pd.to_datetime(ev.event_end,format='%d.%m.%Y %H:%M')
    print('rows',len(d),'datasets',d.ds.nunique(),'events',len(ev),'dup frac',round(d.duplicated(['asset_id','time_stamp']).mean(),3))
    print('status counts',d.status_type_id.value_counts().sort_index().to_dict())
    out=[]; dmap={}
    for (a,k),g in d.groupby(['asset_id','ds']):
        for _,r in ev[ev.asset_id==a].iterrows():
            x=g[g.id==r.event_start_id]; y=g[g.id==r.event_end_id]
            if len(x)==1 and len(y)==1 and x.time_stamp.iloc[0]==r.s and y.time_stamp.iloc[0]==r.e:
                dmap[(a,k)]=r.event_id; w_=g[g.id.between(r.event_start_id,r.event_end_id)]
                vc=w_.status_type_id.value_counts(normalize=True); out.append(dict(ev=r.event_id,a=a,lab=r.event_label,n=len(w_),top=int(vc.index[0]),top_pct=round(vc.iloc[0]*100,1),s0=round((w_.status_type_id==0).mean()*100,1),s0245=round(w_.status_type_id.isin([0,2]).mean()*100,1)))
    O=pd.DataFrame(out); print('matched',len(O),'of',len(ev),'datasets',d.groupby(['asset_id','ds']).ngroups)
    print(O.groupby('lab').agg(n=('ev','size'),s0_med=('s0','median'),s0_min=('s0','min'),s0_max=('s0','max')))
    print(O.sort_values(['lab','s0']).to_string())
    # 24h-shift test: exact matching of informative wind rows
    if ws:
        v=ws[0]; res=[]
        for a,x in d.groupby('asset_id'):
            dss={k:g.drop_duplicates('time_stamp').set_index('time_stamp')[v] for k,g in x.groupby('ds')}
            ks=list(dss)
            for i in range(len(ks)):
                for j in range(i+1,len(ks)):
                    A,B=dss[ks[i]],dss[ks[j]]; idx=A.index.intersection(B.index)
                    if len(idx)<500: continue
                    res.append((a,ks[i],ks[j],len(idx),round((A.loc[idx].round(5)==B.loc[idx].round(5)).mean(),3)))
        Q=pd.DataFrame(res,columns=['a','i','j','n','agree']); print('pairs',len(Q),'agree>.99',(Q.agree>.99).sum()); print(Q[Q.agree<.99].to_string())
    # contamination
    A=ev[ev.event_label=='anomaly']; cnt=[]
    for (a,k),g in d.groupby(['asset_id','ds']):
        me=dmap.get((a,k)); tr=g[g.train_test=='train']; n=0
        for _,r in A[(A.asset_id==a)&(A.event_id!=me)].iterrows(): n+=tr.time_stamp.between(r.s,r.e).sum()
        cnt.append(round(100*n/max(len(tr),1),2))
    print('training contamination: datasets>0',sum(c>0 for c in cnt),'of',len(cnt),'max %',max(cnt))

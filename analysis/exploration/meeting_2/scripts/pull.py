import time, pandas as pd
from db import eng
e=eng('CAREtoCompare')
print(pd.read_sql("SELECT asset_id,count(*) n,min(time_stamp) t0,max(time_stamp) t1 FROM WFA_scada GROUP BY 1",e),flush=True)
for w in 'BC':
    ev=pd.read_sql(f"SELECT * FROM WF{w}_event_info",e); ev.to_pickle(f'ev_{w}.pkl')
    print(w,list(ev.columns)); print(ev[ev.event_label=='anomaly'].iloc[:,[0,1,-1]].to_string(),flush=True)
pd.read_sql("SELECT * FROM WFA_event_info",e).to_pickle('ev_A.pkl')
pd.read_sql("SELECT * FROM WFA_feature_description",e).to_pickle('feat_A.pkl')
for a in (0,10,11,13,21):
    t=time.time(); d=pd.read_sql(f"SELECT * FROM WFA_scada WHERE asset_id={a}",e)
    d.to_pickle(f'wfa_{a}.pkl'); print(a,d.shape,round(time.time()-t),'s',flush=True)
print('DONE')

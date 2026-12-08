import pandas as pd
D=pd.read_pickle('wfa_all.pkl')
feat=pd.read_pickle('feat_A.pkl').set_index('sensor_name').description
t=[c for c in D.columns if c.endswith('_avg') and (feat.get(c[:-4]) or '').startswith('Temp')]
hi=(D[t]>=150).any(axis=1)
x=D[hi&(D.train_test=='train')&(D.status_type_id==0)]
print('train+status0 with temp>=150, per event:',x.groupby(['asset_id','event_id']).size().to_dict())
tr=D[D.train_test=='train']; print('all train hi',(hi&(D.train_test=='train')).sum(),'status0',len(x),'datasets affected',x.groupby(['asset_id','event_id']).ngroups,'of 22')
a=D[(D.asset_id==21)&hi&(D.status_type_id==0)]; print(a.time_stamp.min(),a.time_stamp.max(),a.time_stamp.nunique())

import sys, pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
OUT=sys.argv[1]
INK,SEC,GRID,BG,BLUE,GREY='#0b0b0b','#52514e','#e4e3df','#fcfcfb','#2a78d6','#a8a79f'
plt.rcParams.update({'font.size':10,'text.color':INK,'axes.labelcolor':SEC,'xtick.color':SEC,'ytick.color':SEC,'axes.edgecolor':GRID,'figure.facecolor':BG,'axes.facecolor':BG,'savefig.facecolor':BG,'font.family':'DejaVu Sans'})
C=pd.read_pickle('wfa_clean.pkl').sort_values(['asset_id','time_stamp'])
gap=(C.groupby('asset_id').time_stamp.diff()!=pd.Timedelta('10min')).values
def runlen(c):
    v=C[c].values;b=gap|np.r_[True,v[1:]!=v[:-1]];r=np.cumsum(b);return np.bincount(r)[r]
chs=[('sensor_26_avg','Grid frequency (6 distinct values)'),('sensor_22_avg','Phase displacement (9 distinct values)'),('sensor_52_avg','Rotor speed'),('sensor_0_avg','Ambient temperature (1 °C steps)'),('sensor_41_avg','Hydraulic oil temperature (1 °C steps)'),('sensor_5_avg','Pitch angle'),('sensor_42_avg','Nacelle direction'),('sensor_13_avg','Generator bearing temperature (1 °C steps)'),('power_30_avg','Grid power'),('wind_speed_3_avg','Wind speed')]
bins=['<3','3–5','5–11','11–13','13+']
wb=pd.cut(C.wind_speed_3_avg,[0,3,5,11,13,40],right=False,labels=bins)
base=(C.status_type_id==0).values&~C.anom.values
M=pd.DataFrame({lab:pd.Series((runlen(c)>=36)[base]).groupby(wb.values[base],observed=False).mean()*100 for c,lab in chs}).T[bins]
M.to_csv(f'{OUT}/fig1_frozen_false_alarms.csv'); print(M.round(1).to_string()); print('n rows',base.sum(),pd.Series(wb.values[base]).value_counts().to_dict())
cm=LinearSegmentedColormap.from_list('b',['#f4f8fd','#cde2fb','#86b6ef','#2a78d6','#184f95','#0d366b'])
fig,ax=plt.subplots(figsize=(9,4.9))
ax.imshow(M.values,cmap=cm,vmin=0,vmax=100,aspect='auto')
ax.set_xticks(range(5),[b+' m/s' for b in bins]);ax.set_yticks(range(len(M)),M.index);ax.tick_params(length=0)
ax.set_xticks(np.arange(-.5,5),minor=True);ax.set_yticks(np.arange(-.5,len(M)),minor=True);ax.grid(which='minor',color=BG,lw=2);ax.tick_params(which='minor',length=0)
for s in ax.spines.values(): s.set_visible(False)
ax.xaxis.tick_top()
for i in range(len(M)):
    for j in range(5):
        v=M.values[i,j];ax.text(j,i,f'{v:.0f}%' if v>=1 else ('<1%' if v>0 else '0%'),ha='center',va='center',fontsize=9.5,color='white' if v>=38 else INK)
fig.suptitle('A simple frozen-sensor rule flags healthy signals, varying with wind speed',x=.01,ha='left',fontsize=12.5,fontweight='bold')
fig.text(.01,.015,'Share of rows inside a run of identical values lasting 6 hours or more. Wind Farm A, 5 turbines; status 0 rows outside labelled anomaly windows.',fontsize=8.5,color=SEC)
fig.tight_layout(rect=(0,.04,1,.95));fig.savefig(f'{OUT}/fig1_frozen_false_alarms.png',dpi=200);plt.close(fig)
t0,t1=pd.Timestamp('2022-11-01'),pd.Timestamp('2022-11-06')
W=C[C.time_stamp.between(t0,t1)]
fig,axs=plt.subplots(2,1,figsize=(9,5.2),sharex=True)
for ax,c,yl,lab_y in ((axs[0],'wind_speed_3_avg','Wind speed (m/s)',None),(axs[1],'sensor_13_avg','Bearing temp (°C)',None)):
    P=W[W.asset_id!=21].pivot_table(index='time_stamp',columns='asset_id',values=c)
    ax.fill_between(P.index,P.min(axis=1),P.max(axis=1),color=GREY,alpha=.45,lw=0,label='Other 4 turbines (range)')
    a=W[W.asset_id==21].set_index('time_stamp')[c].reindex(pd.date_range(t0,t1,freq='10min'))
    ax.plot(a.index,a.values,color=BLUE,lw=2,label='Turbine 21')
    ax.set_ylabel(yl);ax.grid(axis='y',color=GRID,lw=.8);ax.set_axisbelow(True);ax.tick_params(length=0)
    for s in ('top','right','left'): ax.spines[s].set_visible(False)
    ax.axvspan(pd.Timestamp('2022-11-03 20:20'),pd.Timestamp('2022-11-04 08:10'),color='#cde2fb',alpha=.45,lw=0,zorder=0)
axs[0].set_ylim(0,14.5);axs[0].legend(frameon=False,loc='upper left',ncol=2,fontsize=9)
axs[0].annotate('Stuck at 0.4 m/s with zero variance for 12 h;\nthe other turbines average about 4 m/s',xy=(pd.Timestamp('2022-11-03 22:00'),.4),xytext=(pd.Timestamp('2022-11-02 16:00'),10.2),fontsize=9,color=INK,arrowprops=dict(arrowstyle='-',color=SEC,lw=.8))
axs[1].annotate('Reads exactly 205 °C, yet status says normal',xy=(pd.Timestamp('2022-11-04 08:00'),205),xytext=(pd.Timestamp('2022-11-04 10:30'),165),fontsize=9,color=INK,arrowprops=dict(arrowstyle='-',color=SEC,lw=.8))
axs[1].set_xlim(t0,t1);import matplotlib.dates as md;axs[1].xaxis.set_major_locator(md.DayLocator());axs[1].xaxis.set_major_formatter(md.DateFormatter('%d %b %Y'))
fig.suptitle('Turbine 21: several channels stuck at once while status says normal',x=.01,ha='left',fontsize=12.5,fontweight='bold')
fig.text(.01,.012,'Wind Farm A, dates as stored (the authors shift dates to anonymise). Breaks are missing rows. Status is 0 in the shaded period.',fontsize=8.5,color=SEC)
fig.tight_layout(rect=(0,.04,1,.95));fig.savefig(f'{OUT}/fig2_turbine21_stuck_sensors.png',dpi=200);plt.close(fig)

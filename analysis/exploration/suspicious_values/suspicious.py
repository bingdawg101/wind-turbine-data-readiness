"""Shared loading, flag rules and chart helpers for the suspicious-values notebooks.

Every notebook in this folder imports this file, so each suspicious value is defined once.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[2]
CARE_CACHE = HERE.parent / 'meeting_2' / 'cache'   # created by meeting_2/findings_evidence.ipynb
EDP_CACHE = HERE / 'cache'
FIGURES = HERE / 'figures'
TEN_MIN = pd.Timedelta('10min')

TURBINES = [0, 10, 11, 13, 21]
# Farm A turbine -> original EDP turbine. Matched exactly on values for all but turbine 10,
# which is absent from the OpenEDP tables and is inferred from the EDP failures list.
EDP_NAME = {0: 'T07', 10: 'T09', 11: 'T01', 13: 'T11', 21: 'T06'}

# Colours: reference palette slots 1-3 (validated for colour-vision deficiency), grey for context
INK, SEC, GRID, BG = '#0b0b0b', '#52514e', '#e4e3df', '#fcfcfb'
BLUE, ORANGE, AQUA, GREY, FAULT_SHADE = '#2a78d6', '#eb6834', '#1baf7a', '#a8a79f', '#efeeea'
COLOUR = {'zero_variance_wind': BLUE, 'impossible_temperature': ORANGE, 'normal_status_no_power': AQUA}
LABEL = {'zero_variance_wind': 'Wind speed with zero variance',
         'impossible_temperature': 'Temperature of 150 °C or more',
         'normal_status_no_power': 'Status normal but no power in 5 m/s+ wind'}


# ---------- Loading ----------

def load_farm_a():
    """Return (df, windows).

    df: one row per turbine and timestamp. The datasets for events 71 and 40 are left out
        because their timestamps are 24 hours late, so turbines 0 and 10 start in April 2022.
        `training_sets` counts how many datasets use the row as status 0 training data.
        `labelled_fault` marks rows inside a labelled anomaly window.
    windows: the labelled event windows.
    """
    if not (CARE_CACHE / 'WFA_scada.parquet').exists():
        raise FileNotFoundError('Run analysis/exploration/meeting_2/findings_evidence.ipynb first: it downloads the data.')
    a = pd.read_parquet(CARE_CACHE / 'WFA_scada.parquet')
    windows = pd.read_parquet(CARE_CACHE / 'WFA_events.parquet').rename(columns={'asset': 'asset_id'})
    windows['start'] = pd.to_datetime(windows.event_start, format='%d.%m.%Y %H:%M')
    windows['end'] = pd.to_datetime(windows.event_end, format='%d.%m.%Y %H:%M')

    # A new dataset starts wherever the row counter stops counting up by 1; match each to its event
    a['time_stamp'] = pd.to_datetime(a.time_stamp)
    a['ds'] = (a.id.diff() != 1).cumsum() - 1
    match = {}
    for (asset, ds), g in a.groupby(['asset_id', 'ds']):
        t = g.set_index('id').time_stamp
        hits = [r.event_id for r in windows[windows.asset_id == asset].itertuples()
                if t.get(r.event_start_id) == r.start and t.get(r.event_end_id) == r.end]
        assert len(hits) == 1, (asset, ds, hits)
        match[(asset, ds)] = hits[0]
    a['event_id'] = [match[k] for k in zip(a.asset_id, a.ds)]

    # Event 40's window is stored in its dataset's late clock, so move it back to match the rest
    late = windows.event_id == 40
    windows.loc[late, ['start', 'end']] -= pd.Timedelta('1D')

    a = a[~a.event_id.isin([71, 40])]
    training = (a[(a.train_test == 'train') & (a.status_type_id == 0)]
                .groupby(['asset_id', 'time_stamp']).event_id.nunique().rename('training_sets').reset_index())
    df = (a.sort_values(['asset_id', 'time_stamp', 'ds']).drop_duplicates(['asset_id', 'time_stamp'])
          .merge(training, on=['asset_id', 'time_stamp'], how='left').reset_index(drop=True))
    df['training_sets'] = df.training_sets.fillna(0).astype(int)
    df['labelled_fault'] = False
    for r in windows[windows.event_label == 'anomaly'].itertuples():
        df.loc[(df.asset_id == r.asset_id) & df.time_stamp.between(r.start, r.end), 'labelled_fault'] = True
    return df, windows[['asset_id', 'event_id', 'event_label', 'event_description', 'start', 'end']]


def descriptions():
    """Sensor column name -> description from the Farm A feature table."""
    f = pd.read_parquet(CARE_CACHE / 'WFA_features.parquet').set_index('sensor_name').description
    return {f'{name}_avg': text for name, text in f.items()}


def temperature_channels():
    """Average-value columns that measure a temperature."""
    d = descriptions()
    return [c for c, text in d.items() if 'temperature' in str(text).lower()]


# ---------- Flag rules ----------

def flag_impossible_temperature(df, limit=150):
    """Any temperature channel at or above `limit` °C. Almost all such rows are 205 °C readings; notebook 01 lists the exceptions."""
    return (df[temperature_channels()] >= limit).any(axis=1)


def flag_zero_variance_wind(df):
    """Wind speed that did not vary at all within the 10 minutes."""
    return df.wind_speed_3_std == 0


def flag_normal_status_no_power(df, min_wind=5, max_power=0.005):
    """Status 0 (normal), wind of at least `min_wind` m/s, but power at or below `max_power` (about 10 kW)."""
    return (df.status_type_id == 0) & (df.wind_speed_3_avg >= min_wind) & (df.power_30_avg <= max_power)


def add_flags(df):
    for name, rule in (('zero_variance_wind', flag_zero_variance_wind), ('impossible_temperature', flag_impossible_temperature),
                       ('normal_status_no_power', flag_normal_status_no_power)):
        df[name] = rule(df)
    return df


# ---------- Comparisons with the other turbines ----------

def _from_others(df, col, func):
    wide = df.pivot_table(index='time_stamp', columns='asset_id', values=col)
    parts = [func(wide.drop(columns=a)).rename('value').reset_index().assign(asset_id=a) for a in wide.columns]
    return df[['asset_id', 'time_stamp']].merge(pd.concat(parts), on=['asset_id', 'time_stamp'], how='left')['value'].values


def neighbour_median(df, col):
    """Median of `col` across the other turbines at the same time."""
    return _from_others(df, col, lambda w: w.median(axis=1))


def neighbours_generating(df, threshold=0.05):
    """Share of the other turbines producing more than `threshold` power at the same time."""
    return _from_others(df, 'power_30_avg', lambda w: (w > threshold).sum(axis=1) / w.notna().sum(axis=1))


# ---------- Episodes ----------

def episodes(df, mask, max_gap='1h', **extra):
    """Group flagged rows into episodes: same turbine, no more than `max_gap` between flagged rows."""
    f = df[mask].sort_values(['asset_id', 'time_stamp'])
    new = (f.asset_id != f.asset_id.shift()) | (f.time_stamp.diff() > pd.Timedelta(max_gap))
    out = f.assign(episode=new.cumsum().values).groupby('episode').agg(
        turbine=('asset_id', 'first'), start=('time_stamp', 'first'), end=('time_stamp', 'last'), rows=('time_stamp', 'size'),
        status=('status_type_id', lambda s: ', '.join(f'{k}: {v}' for k, v in s.value_counts().items())),
        in_labelled_fault=('labelled_fault', 'any'), status0_training_rows=('training_sets', lambda s: int((s > 0).sum())), **extra)
    return out.reset_index(drop=True)


# ---------- Original EDP data ----------

def edp(name, sql):
    """Read a small OpenEDP extract, caching it in ./cache. The first run needs the Durham VPN."""
    path = EDP_CACHE / f'{name}.parquet'
    if path.exists():
        return pd.read_parquet(path)
    cred = json.load(open(PROJECT / 'sql_cred.json'))   # credentials are never printed
    engine = create_engine(URL.create('mysql+pymysql', username=cred['user'], password=cred['passwd'],
                                      host=cred['server'], database='OpenEDP'), hide_parameters=True)
    out = pd.read_sql(sql, engine)
    EDP_CACHE.mkdir(exist_ok=True)
    out.to_parquet(path)
    return out


def edp_to_farm_a_time(timestamps):
    """OpenEDP is in local Portuguese time. Converting to UTC and adding 6 years reproduces Farm A's timestamps."""
    utc = (pd.to_datetime(timestamps).dt.tz_localize('Europe/Lisbon', ambiguous='NaT', nonexistent='NaT')
           .dt.tz_convert('UTC').dt.tz_localize(None))
    return utc + pd.DateOffset(years=6)


# ---------- Charts ----------

def style():
    plt.rcParams.update({'font.size': 10, 'text.color': INK, 'axes.labelcolor': SEC, 'xtick.color': SEC, 'ytick.color': SEC,
                         'axes.edgecolor': GRID, 'figure.facecolor': BG, 'axes.facecolor': BG, 'savefig.facecolor': BG,
                         'legend.frameon': False})


def tidy(ax, grid_axis='y'):
    for side in ('top', 'right', 'left'):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)
    if grid_axis:
        ax.grid(axis=grid_axis, color=GRID, lw=.8)
    ax.set_axisbelow(True)


def date_axis(ax, days=None):
    if days:
        ax.xaxis.set_major_locator(mdates.DayLocator(interval=days))
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%d %b'))
    else:
        ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))


def shade_faults(ax, windows, turbine, label=True):
    for i, w in enumerate(windows[(windows.asset_id == turbine) & (windows.event_label == 'anomaly')].itertuples()):
        ax.axvspan(w.start, w.end, color=FAULT_SHADE, lw=0, zorder=0, label='Labelled fault window' if label and i == 0 else None)


def against_neighbours(ax, df, turbine, col, start, end, colour, ylabel):
    """Plot one turbine's signal over the range of the other four turbines."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    w = df[df.time_stamp.between(start, end)]
    peers = w[w.asset_id != turbine].pivot_table(index='time_stamp', columns='asset_id', values=col)
    ax.fill_between(peers.index, peers.min(axis=1), peers.max(axis=1), color=GREY, alpha=.45, lw=0, label='Other 4 turbines (range)')
    line = w[w.asset_id == turbine].set_index('time_stamp')[col].reindex(pd.date_range(start, end, freq='10min'))
    ax.plot(line.index, line.values, color=colour, lw=2, label=f'Turbine {turbine}')
    ax.set_ylabel(ylabel)
    ax.set_xlim(start, end)
    tidy(ax)


def presence_timeline(ax, df, flags, windows):
    """One row per turbine: a tick for every day with at least one flagged row, over the labelled fault windows."""
    n = len(flags)
    for i, turbine in enumerate(TURBINES):
        y0 = len(TURBINES) - 1 - i
        for k, w in enumerate(windows[(windows.asset_id == turbine) & (windows.event_label == 'anomaly')].itertuples()):
            ax.fill_between([w.start, w.end], y0 - .45, y0 + .45, color=FAULT_SHADE, lw=0, zorder=0,
                            label='Labelled fault window' if i == 0 and k == 0 else None)
        t = df.loc[df.asset_id == turbine, 'time_stamp']
        ax.hlines(y0, t.min(), t.max(), color=GRID, lw=1, zorder=1)
        for j, name in enumerate(flags):
            days = df.loc[df[name] & (df.asset_id == turbine), 'time_stamp'].dt.normalize().unique()
            y = y0 + (j - (n - 1) / 2) * .26
            ax.scatter(days, np.full(len(days), y), marker='|', s=110, lw=2.2, color=COLOUR[name], zorder=2,
                       label=LABEL[name] if i == 0 else None)
    ax.set_yticks(range(len(TURBINES)), [f'Turbine {t}' for t in reversed(TURBINES)])
    ax.set_ylim(-.6, len(TURBINES) - .4)
    tidy(ax, grid_axis=None)
    date_axis(ax)


def finish(fig, title, note, name, top=.95):
    """Title, footnote, layout, and save to ./figures/<name>.png. Lower `top` to leave room for a figure legend."""
    fig.suptitle(title, x=.01, ha='left', fontsize=12.5, fontweight='bold')
    if note:
        fig.text(.01, .012, note, fontsize=8.5, color=SEC)
    fig.tight_layout(rect=(0, .045 if note else 0, 1, top))
    FIGURES.mkdir(exist_ok=True)
    fig.savefig(FIGURES / f'{name}.png', dpi=200)
    plt.show()

"""Load CARE to Compare data from the Durham SQL server (or the local cache).

Credentials are read from sql_cred.json at the project root and never printed.
Each 10-minute row gets the dataset it belongs to (`event_id`), found by splitting
on restarts of the `id` row counter and matching each piece to exactly one
labelled event (method from logbook sessions 003 and 004).
"""
import json
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

PROJECT = Path(__file__).resolve().parents[2]
CRED = PROJECT / "sql_cred.json"
OLD_CACHE = PROJECT / "analysis" / "exploration" / "meeting_2" / "cache"   # written 3 Nov 2026
CACHE = Path(__file__).resolve().parent / "cache"
CACHE.mkdir(exist_ok=True)

LIGHT = ["time_stamp", "asset_id", "id", "train_test", "status_type_id"]
NORMAL_STATUS = (0, 2)   # paper table 3.3: 0 normal operation, 2 idling


def engine():
    c = json.load(open(CRED))   # never printed
    return create_engine(
        URL.create("mysql+pymysql", username=c["user"], password=c["passwd"],
                   host=c["server"], database="CAREtoCompare"),
        hide_parameters=True, connect_args={"connect_timeout": 15})


def _cached(name, query, columns=None, old_name=None):
    """Read from this folder's cache, else the 3 Nov cache, else the server."""
    for folder, n in ((CACHE, name), (OLD_CACHE, old_name or name)):
        p = folder / f"{n}.parquet"
        if p.exists():
            df = pd.read_parquet(p, columns=columns)
            if columns is None or set(columns) <= set(df.columns):
                return df
    df = pd.read_sql(query, engine())
    df.to_parquet(CACHE / f"{name}.parquet")
    return df


def load_events(farm):
    ev = _cached(f"WF{farm}_events", f"SELECT * FROM WF{farm}_event_info")
    ev = ev.rename(columns={"asset": "asset_id"})
    ev["start"] = pd.to_datetime(ev.event_start, format="%d.%m.%Y %H:%M")
    ev["end"] = pd.to_datetime(ev.event_end, format="%d.%m.%Y %H:%M")
    ev["farm"] = farm
    return ev


def load_light(farm):
    """The five columns the score needs, for every row of one farm."""
    old = {"A": "WFA_scada", "B": "WFB_light", "C": "WFC_light"}[farm]
    q = f"SELECT {', '.join(LIGHT)} FROM WF{farm}_scada"
    return _cached(f"WF{farm}_light", q, columns=LIGHT, old_name=old)


def add_datasets(df, ev):
    """Label each row with the event (dataset) it belongs to."""
    df = df.copy()
    df["time_stamp"] = pd.to_datetime(df.time_stamp)
    df["piece"] = (df.id.diff() != 1).cumsum() - 1
    match = {}
    for (asset, piece), g in df.groupby(["asset_id", "piece"]):
        t = g.set_index("id").time_stamp
        hits = [r.event_id for r in ev[ev.asset_id == asset].itertuples()
                if t.get(r.event_start_id) == r.start and t.get(r.event_end_id) == r.end]
        assert len(hits) == 1, (asset, piece, hits)
        match[(asset, piece)] = hits[0]
    df["event_id"] = [match[k] for k in zip(df.asset_id, df.piece)]
    return df.drop(columns="piece")


def load_farm(farm):
    ev = load_events(farm)
    df = add_datasets(load_light(farm), ev)
    df["farm"] = farm
    return df, ev


def build_datasets(farms=("A", "B", "C")):
    """Return (rows, datasets).

    rows: one row per 10-minute record, with farm, event_id, prediction flag,
          normal-status flag and in_event flag (inside the labelled event window).
    datasets: one row per dataset (95), with its label and sizes.
    """
    frames, info = [], []
    for f in farms:
        df, ev = load_farm(f)
        df = df.merge(ev[["event_id", "event_label", "event_start_id", "event_end_id", "event_description"]],
                      on="event_id", how="left")
        df["pred"] = df.train_test.eq("prediction")
        df["normal_status"] = df.status_type_id.isin(NORMAL_STATUS)
        df["in_event"] = df.id.between(df.event_start_id, df.event_end_id)
        frames.append(df)
    rows = pd.concat(frames, ignore_index=True)
    rows = rows.sort_values(["farm", "event_id", "id"]).reset_index(drop=True)
    for (f, e), g in rows.groupby(["farm", "event_id"], sort=True):
        p = g[g.pred]
        info.append(dict(
            farm=f, event_id=e, asset_id=g.asset_id.iloc[0], label=g.event_label.iloc[0],
            description=g.event_description.iloc[0], rows=len(g), train_rows=int((~g.pred).sum()),
            pred_rows=len(p), event_rows=int(g.in_event.sum()),
            event_in_pred=bool((g.in_event & g.pred).sum() == g.in_event.sum()),
            pred_normal_status=int(p.normal_status.sum()),
            event_normal_status=int((g.in_event & g.normal_status).sum())))
    return rows, pd.DataFrame(info)

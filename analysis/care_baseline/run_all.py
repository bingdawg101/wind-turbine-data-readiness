"""Train and predict every dataset of one farm, in parallel, and save the predictions.

Usage: OMP_NUM_THREADS=2 ../../.venv/bin/python run_all.py <farm> <scaler> <seed> [jobs]
Writes cache/preds_<farm>_<scaler>_s<seed>.pkl = {"preds": {(farm, event_id): 0/1 array}, "diag": DataFrame}
"""
import pickle, sys, time
import pandas as pd
from joblib import Parallel, delayed
from care_data import CACHE, add_datasets, load_events
from care_model import run_dataset

farm, scaler, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
jobs = int(sys.argv[4]) if len(sys.argv) > 4 else 4
ev = load_events(farm)


def groups_for_asset(path):
    df = add_datasets(pd.read_parquet(path), ev)
    return [(eid, g) for eid, g in df.groupby("event_id")]


def one(eid, g):
    t = time.time()
    p, re, eps, d = run_dataset(g, farm, seed=seed, scaler=scaler)
    return eid, p, dict(event_id=eid, seconds=round(time.time() - t), **d)


if farm == "A":
    full = pd.read_parquet(CACHE / "WFA_full_with_events.parquet")
    tasks = [(eid, g) for eid, g in full.groupby("event_id")]
else:
    tasks = []
    for path in sorted(CACHE.glob(f"WF{farm}_avg_asset*.parquet")):
        tasks += groups_for_asset(path)
print(f"Farm {farm}: {len(tasks)} datasets, scaler={scaler}, seed={seed}", flush=True)
t0 = time.time()
out = Parallel(n_jobs=jobs, verbose=5)(delayed(one)(eid, g) for eid, g in tasks)
res = {"preds": {(farm, eid): p for eid, p, _ in out}, "diag": pd.DataFrame([d for *_, d in out])}
pickle.dump(res, open(CACHE / f"preds_{farm}_{scaler}_s{seed}.pkl", "wb"))
print(f"DONE in {time.time() - t0:.0f} s", flush=True)

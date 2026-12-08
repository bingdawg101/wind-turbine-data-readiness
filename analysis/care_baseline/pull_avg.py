"""Pull the 10-minute average columns for Farms B and C from the Durham server, one
turbine at a time (the full tables are too big for 8 GB of memory), and cache them as
float32 parquet files in cache/. Read-only; credentials are never printed."""
import sys, time
import numpy as np, pandas as pd
from sqlalchemy import text
from care_data import engine, CACHE, LIGHT

for farm in sys.argv[1:] or ["B", "C"]:
    e = engine()
    with e.connect() as c:
        cols = [r[0] for r in c.execute(text(f"SHOW COLUMNS FROM WF{farm}_scada"))]
        assets = [r[0] for r in c.execute(text(f"SELECT DISTINCT asset_id FROM WF{farm}_scada ORDER BY asset_id"))]
    avg = [x for x in cols if x.endswith("_avg")]
    for a in assets:
        out = CACHE / f"WF{farm}_avg_asset{a}.parquet"
        if out.exists():
            continue
        t = time.time()
        df = pd.read_sql(f"SELECT {', '.join(LIGHT + avg)} FROM WF{farm}_scada WHERE asset_id = {int(a)}", e)
        df[avg] = df[avg].astype(np.float32)
        df.to_parquet(out, compression="zstd")
        print(f"Farm {farm} asset {a}: {df.shape} in {time.time() - t:.0f} s", flush=True)
print("DONE", flush=True)

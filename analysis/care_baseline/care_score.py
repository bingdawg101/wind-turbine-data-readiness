"""The CARE score, written from Gück, Roelofs & Faulstich (2024), section 4.1 (pp. 12-17).

A model's output for one dataset is a 0/1 array over that dataset's prediction rows
(1 = anomaly detected), in the same order as the rows (sorted by `id`).

Sub-scores
  Coverage   F_beta (beta = 0.5) on anomaly datasets, prediction rows with normal status only
  Accuracy   tn / (fp + tn) on normal datasets, prediction rows with normal status only
  Reliability event-based F_beta over all datasets: alarm if max criticality >= 72
  Earliness  weighted score on the rows of each anomaly event (weight 1 for the first
             half, falling linearly to 0 at the end)
CARE = 0 if nothing was detected anywhere; Acc if mean Acc < 0.5;
       else (F + WS + EF + 2 Acc) / 5.

Two points the paper leaves open are switches here, so their effect can be shown:
  criticality_on  'normal'  counter moves on normal-status rows (what the text implies)
                  'as_printed' counter moves when s_ti = 0, as Algorithm 1 is printed,
                  which the paper defines as abnormal status
  ws_normal_only  False (default) uses every row of the event window, as eq. 3 is written;
                  True uses only normal-status rows, like Coverage.
"""
import numpy as np
import pandas as pd

BETA = 0.5
TC = 72


def f_beta(tp, fp, fn, beta=BETA):
    den = (1 + beta**2) * tp + beta**2 * fn + fp
    return (1 + beta**2) * tp / den if den > 0 else 0.0


def criticality(pred, normal_status, on="normal"):
    """Algorithm 1. pred and normal_status are 0/1 arrays of the prediction rows."""
    crit = np.zeros(len(pred) + 1, dtype=np.int64)
    move = normal_status.astype(bool) if on == "normal" else ~normal_status.astype(bool)
    for i in range(len(pred)):
        if move[i]:
            crit[i + 1] = crit[i] + 1 if pred[i] else max(crit[i] - 1, 0)
        else:
            crit[i + 1] = crit[i]
    return crit[1:]


def ws_weights(m):
    """Earliness weights for an event of m rows: 1 for the first half, then linear to 0."""
    if m == 1:
        return np.ones(1)
    x = np.arange(m) / (m - 1)
    return np.where(x <= 0.5, 1.0, 2 * (1 - x))


def score_dataset(g, pred, criticality_on="normal", ws_normal_only=False):
    """Sub-score pieces for one dataset. g = its prediction rows (sorted by id)."""
    pred = np.asarray(pred).astype(bool)
    assert len(pred) == len(g), "one prediction per prediction row"
    ns = g.normal_status.to_numpy()
    truth = g.in_event.to_numpy()
    out = {"farm": g.farm.iloc[0], "event_id": g.event_id.iloc[0], "label": g.event_label.iloc[0]}
    crit = criticality(pred, ns, criticality_on)
    out["max_crit"] = int(crit.max()) if len(crit) else 0
    out["alarm"] = out["max_crit"] >= TC
    out["n_detected"] = int(pred.sum())
    if out["label"] == "anomaly":
        p, t = pred[ns], truth[ns]
        tp, fp, fn = int((p & t).sum()), int((p & ~t).sum()), int((~p & t).sum())
        out.update(tp=tp, fp=fp, fn=fn, F=f_beta(tp, fp, fn))
        ev = truth & (ns if ws_normal_only else True)
        w = ws_weights(int(truth.sum()))
        if ws_normal_only:
            w = w[ns[truth]]
        pe = pred[ev]
        out["WS"] = float((w * pe).sum() / w.sum()) if w.sum() > 0 else 0.0
    else:
        p = pred[ns]
        tn, fp = int((~p).sum()), int(p.sum())
        out.update(tn=tn, fp=fp, Acc=tn / (fp + tn) if (fp + tn) else np.nan)
    return out


def care_score(rows, predictions, criticality_on="normal", ws_normal_only=False, by_farm=False):
    """Score a full set of predictions.

    rows: the `rows` table from care_data.build_datasets (all farms to be scored)
    predictions: dict {(farm, event_id): 0/1 array over that dataset's prediction rows}
    Returns (summary dict, per-dataset DataFrame).
    """
    per = []
    pr = rows[rows.pred]
    for (f, e), g in pr.groupby(["farm", "event_id"], sort=True):
        per.append(score_dataset(g, predictions[(f, e)], criticality_on, ws_normal_only))
    per = pd.DataFrame(per)

    def summarise(d):
        an, no = d[d.label == "anomaly"], d[d.label == "normal"]
        tp = int((an.alarm).sum()); fn = int((~an.alarm).sum()); fp = int((no.alarm).sum())
        s = dict(F=an.F.mean(), WS=an.WS.mean(), EF=f_beta(tp, fp, fn), Acc=no.Acc.mean(),
                 anomaly_sets=len(an), normal_sets=len(no), alarms_true=tp, alarms_false=fp)
        if d.n_detected.sum() == 0:
            s["CARE"], s["case"] = 0.0, "nothing detected"
        elif s["Acc"] < 0.5:
            s["CARE"], s["case"] = s["Acc"], "Acc < 0.5"
        else:
            s["CARE"] = (s["F"] + s["WS"] + s["EF"] + 2 * s["Acc"]) / 5
            s["case"] = "weighted average"
        return s

    summary = summarise(per)
    if by_farm:
        summary["by_farm"] = {f: summarise(d) for f, d in per.groupby("farm")}
    return summary, per


# ------------------------------------------------------------- trivial strategies
def trivial_predictions(rows, kind, seed=0):
    rng = np.random.default_rng(seed)
    out = {}
    for (f, e), g in rows[rows.pred].groupby(["farm", "event_id"], sort=True):
        n = len(g)
        if kind == "all normal":
            out[(f, e)] = np.zeros(n, bool)
        elif kind == "all anomaly":
            out[(f, e)] = np.ones(n, bool)
        elif kind == "random":
            out[(f, e)] = rng.random(n) < 0.5
        else:
            raise ValueError(kind)
    return out

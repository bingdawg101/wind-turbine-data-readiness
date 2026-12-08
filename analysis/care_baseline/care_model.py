"""Autoencoder normal-behaviour model following Gück et al. (2024), section 4.2.2 and the
table on p. 19, built with scikit-learn (no extra downloads).

From the paper (Farm A column of the table):
  hidden layers 44-25-4-25-44, Adam, learning rate 0.0018, input noise 0.06, batch 64
  train on 75 % of normal training rows, validate on 25 %, at most 200 epochs,
  stop when the validation reconstruction error has not fallen for 3 epochs
  adaptive threshold: a second network (one hidden layer, 23 units, ReLU, Adam, at most
  300 epochs) learns the expected reconstruction error eps from the input; a row is an
  anomaly if its reconstruction error > eps + gamma, gamma = 0.344
  extra training filter: drop rows where wind is in the operating range but power ~ 0

Farm B: 40-15-40, lr 0.003, no noise, adaptive threshold (23 -> 36 units, gamma 0.234).
Farm C: 133-83-20-83-133, lr 0.0056, no noise, fixed threshold chosen to maximise F0.5
against the status labels on validation data.

Choices the paper does not state (my assumptions, reported in the notebook):
  Farms B and C use the 10-minute average columns only (the authors advise averages for
  Farm B; the full Farm C table does not fit in 8 GB of memory); counters become the change
  per row; for Farm C the validation pool is 25 % of all training rows so abnormal-status
  rows exist to set the threshold against;
  activation tanh in the autoencoder; standard scaling fitted on the training rows;
  angles (wind directions, nacelle direction, pitch average) turned into sin and cos;
  columns constant in the training rows dropped; rare missing values filled with the
  training median; operating range 4-25 m/s and "power ~ 0" = below 1 % of rated power.
"""
import copy
import warnings

import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import MinMaxScaler, StandardScaler

META = ["time_stamp", "asset_id", "id", "train_test", "status_type_id"]
SETTINGS = {
    "A": dict(hidden=(44, 25, 4, 25, 44), lr=0.0018, noise=0.06, batch=64, threshold="adaptive",
              nn_hidden=23, gamma=0.344, angles=["sensor_1", "sensor_2", "sensor_5", "sensor_42"],
              counters=[], wind="wind_speed_3_avg", power="power_30_avg"),
    "B": dict(hidden=(40, 15, 40), lr=0.003, noise=0.0, batch=64, threshold="adaptive",
              nn_hidden=36, gamma=0.234, angles=["sensor_4", "sensor_10", "sensor_21"],
              counters=["sensor_0", "sensor_1", "sensor_2", "sensor_3"],
              wind="wind_speed_61_avg", power="power_62_avg"),
    "C": dict(hidden=(133, 83, 20, 83, 133), lr=0.0056, noise=0.0, batch=64, threshold="fixed",
              angles=["sensor_16", "sensor_76", "sensor_100", "sensor_101", "sensor_102", "sensor_103",
                      "sensor_104", "sensor_105", "sensor_123", "sensor_124", "sensor_125", "sensor_126"],
              counters=[], wind="wind_speed_236_avg", power="power_6_avg"),
}
WIND_RANGE = (4.0, 25.0)
POWER_ZERO = 0.01


def features(df, cfg):
    """Sensor columns ready for the model: angles as sin/cos, counters as the change per row."""
    X = df.drop(columns=[c for c in META if c in df.columns])
    for c in cfg["counters"]:
        col = c + "_avg"
        if col in X:
            X[col] = X[col].diff().fillna(0)
    extra = {}
    for a in cfg["angles"]:
        col = a + "_avg"
        if col in X:
            r = np.deg2rad(X.pop(col).astype(float))
            extra[col + "_sin"], extra[col + "_cos"] = np.sin(r), np.cos(r)
    return pd.concat([X, pd.DataFrame(extra, index=X.index)], axis=1).astype(float)


def train_filter(g, cfg):
    """Rows the autoencoder may learn from: training rows, normal status, and not
    'wind in range but no power'."""
    in_range = g[cfg["wind"]].between(*WIND_RANGE)
    no_power = g[cfg["power"]] < POWER_ZERO
    return (g.train_test == "train") & g.status_type_id.isin((0, 2)) & ~(in_range & no_power)


def recon_error(model, X):
    return np.linalg.norm(X - model.predict(X), axis=1)


def fit_autoencoder(Xtr, Xva, cfg, seed, max_epochs=200, patience=3, log=None):
    rng = np.random.default_rng(seed)
    ae = MLPRegressor(hidden_layer_sizes=cfg["hidden"], activation="tanh", solver="adam",
                      learning_rate_init=cfg["lr"], batch_size=cfg["batch"], random_state=seed)
    best, best_err, wait, hist = None, np.inf, 0, []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        for epoch in range(max_epochs):
            idx = rng.permutation(len(Xtr))
            Xn = Xtr[idx] + rng.normal(0, cfg["noise"], Xtr.shape) if cfg["noise"] else Xtr[idx]
            ae.partial_fit(Xn, Xtr[idx])
            err = float(np.mean(recon_error(ae, Xva)))
            hist.append(err)
            if err < best_err - 1e-6:
                best, best_err, wait = copy.deepcopy(ae), err, 0
            else:
                wait += 1
                if wait >= patience:
                    break
    return best, hist


def fit_threshold_net(Xva, re_va, cfg, seed):
    nn = MLPRegressor(hidden_layer_sizes=(cfg["nn_hidden"],), activation="relu", solver="adam",
                      max_iter=300, early_stopping=True, n_iter_no_change=3, random_state=seed)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        nn.fit(Xva, re_va)
    return nn


def best_f05_threshold(re, abnormal):
    """Farm C: the constant threshold that maximises F0.5 at telling abnormal-status rows
    from normal ones on the validation data (paper p. 19)."""
    if abnormal.sum() == 0:
        return float(np.max(re))
    cands = np.unique(np.quantile(re, np.linspace(0.5, 1.0, 501)))
    best, best_f = cands[-1], -1.0
    for t in cands:
        p = re > t
        tp = (p & abnormal).sum(); fp = (p & ~abnormal).sum(); fn = (~p & abnormal).sum()
        den = 1.25 * tp + 0.25 * fn + fp
        f = 1.25 * tp / den if den else 0.0
        if f > best_f:
            best, best_f = t, f
    return float(best)


def run_dataset(g, farm="A", seed=0, gamma=None, scaler="standard"):
    """Train on one dataset's normal training rows; return predictions for its
    prediction rows (sorted by id) plus diagnostics."""
    cfg = SETTINGS[farm]
    gamma = cfg.get("gamma") if gamma is None else gamma
    g = g.sort_values("id")
    is_train = (g.train_test == "train").values
    keep = train_filter(g, cfg).values
    X_all = features(g, cfg)
    train = X_all[keep]
    sd = train.std()
    const = sd.index[(sd == 0) | sd.isna()]
    X_all = X_all.drop(columns=const)
    train = train.drop(columns=const)
    med = train.median()
    X_all = X_all.fillna(med)
    train = train.fillna(med)
    sc = (StandardScaler() if scaler == "standard" else MinMaxScaler()).fit(train)
    rng = np.random.default_rng(seed)
    if cfg["threshold"] == "adaptive":
        Xt = sc.transform(train)
        va_mask = rng.random(len(Xt)) < 0.25
        Xfit, Xva = Xt[~va_mask], Xt[va_mask]
        ae, hist = fit_autoencoder(Xfit, Xva, cfg, seed)
        re_va = recon_error(ae, Xva)
        nn = fit_threshold_net(Xva, re_va, cfg, seed)
    else:
        # validation pool = 25 % of all training rows (normal and abnormal status), so a
        # threshold can be chosen against the status labels; the AE learns from normal rows only
        tr_idx = np.flatnonzero(is_train)
        va_rows = np.zeros(len(g), bool)
        va_rows[tr_idx[rng.random(len(tr_idx)) < 0.25]] = True
        Xfit = sc.transform(X_all[keep & ~va_rows])
        Xva_norm = sc.transform(X_all[keep & va_rows])
        ae, hist = fit_autoencoder(Xfit, Xva_norm, cfg, seed)
        Xva_all = sc.transform(X_all[va_rows])
        re_va = recon_error(ae, Xva_all)
        abnormal = ~g.status_type_id.isin((0, 2)).values[va_rows]
        thr = best_f05_threshold(re_va, abnormal)
    pred_rows = (g.train_test == "prediction").values
    Xp = sc.transform(X_all[pred_rows])
    re_p = recon_error(ae, Xp)
    eps = nn.predict(Xp) + gamma if cfg["threshold"] == "adaptive" else np.full(len(re_p), thr)
    pred = re_p > eps
    diag = dict(train_rows=int(keep.sum()), dropped_by_filter=int(is_train.sum() - keep.sum()),
                features=int(Xfit.shape[1]), epochs=len(hist), val_error=float(min(hist)),
                val_re_median=float(np.median(re_va)), pred_re_median=float(np.median(re_p)),
                flagged_pct=float(100 * pred.mean()))
    return pred, re_p, eps, diag

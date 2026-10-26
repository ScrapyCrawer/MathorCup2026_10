# -*- coding: utf-8 -*-
"""Q1 建模核心函数：严格 CV、PLS2 / Ridge / XGBoost、连续 + 等级指标。

约定
----
- 输入：data/processed/q1/ 下的 chemistry_log10.csv（保留缺失）、sensory_std.csv、
  sensory_grades.csv、column_metadata.csv、sensory_dimensions.csv、
  calibration_params.csv、split_train_test.csv、cv_folds.csv。
- 预处理（插补 / 缩尾 / 标准化）只在训练折内 fit，再 transform 验证/测试折。
- 主模型不带风格；风格 one-hot 只用于敏感性对照。
- 标签默认用 1%/99% 稳健锚定（sensory_grades.csv）；端点版只做对照。
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.cross_decomposition import PLSRegression
from sklearn.linear_model import Ridge
from sklearn.metrics import cohen_kappa_score, mean_absolute_error, r2_score

ID = ["beer", "beer_id", "tasting_category_fine"]
MISSING_COLS = ["amyl.acetate", "aroma_hops_sum", "methylpyrazine", "X2.3.butanedione"]

# __file__ = <root>/src/q1/q1_model.py
ROOT = Path(__file__).resolve().parents[2]
PROC = ROOT / "data" / "processed" / "q1"
TAB = ROOT / "output" / "q1" / "table"
FIG = ROOT / "output" / "q1" / "figure"

try:
    import xgboost as xgb
    HAS_XGB = True
except Exception:
    xgb = None
    HAS_XGB = False

# 小样本下的保守配置；XGBoost 给 3 档，覆盖“更浅/更深/更强正则”三种方向
XGB_BASE = {
    "objective": "reg:squarederror", "tree_method": "hist",
    "n_jobs": 4, "random_state": 42, "verbosity": 0,
}
MODEL_GRIDS = {
    "pls": [{"n_components": k} for k in [2, 3, 5, 8, 10, 12, 15, 20, 25]],
    "ridge": [{"alpha": a} for a in [0.1, 1.0, 10.0, 100.0, 1000.0]],
    "xgb": [
        {**XGB_BASE, "n_estimators": 300, "max_depth": 3, "learning_rate": 0.05,
         "subsample": 0.8, "colsample_bytree": 0.6, "reg_lambda": 10.0,
         "min_child_weight": 5},
        {**XGB_BASE, "n_estimators": 500, "max_depth": 2, "learning_rate": 0.03,
         "subsample": 0.8, "colsample_bytree": 0.4, "reg_lambda": 20.0,
         "min_child_weight": 10},
        {**XGB_BASE, "n_estimators": 200, "max_depth": 4, "learning_rate": 0.05,
         "subsample": 0.8, "colsample_bytree": 0.8, "reg_lambda": 5.0,
         "min_child_weight": 3},
    ],
}

METRIC_KEYS = ["r2", "mae", "rmse", "spearman", "qwk", "adj1", "acc"]


def config_label(name: str, params: dict) -> str:
    """给表格用的短配置名，完整 JSON 仍保留在 config 列。"""
    if name == "pls":
        return f"k={params['n_components']}"
    if name == "ridge":
        return f"alpha={params['alpha']}"
    if name == "xgb":
        return (f"d{params['max_depth']}/n{params['n_estimators']}"
                f"/lr{params['learning_rate']}")
    return str(params)


# ---------------------------------------------------------------- 数据
def load_data() -> dict:
    """读取预处理产物，返回字典。"""
    return {
        "chem": pd.read_csv(PROC / "chemistry_log10.csv"),
        "sens": pd.read_csv(PROC / "sensory_std.csv"),
        "grades": pd.read_csv(PROC / "sensory_grades.csv"),
        "meta": pd.read_csv(PROC / "column_metadata.csv"),
        "dims": pd.read_csv(PROC / "sensory_dimensions.csv"),
        "calib": pd.read_csv(PROC / "calibration_params.csv"),
        "split": pd.read_csv(PROC / "split_train_test.csv"),
        "folds": pd.read_csv(PROC / "cv_folds.csv"),
    }


def build_features(chem: pd.DataFrame, use_style: bool = False):
    """构造特征矩阵；返回 (DataFrame, 特征列名)。

    - 缺失指示变量：只对缺失率 >3% 的 4 列生成；
    - use_style=True 时加 22 类风格的 one-hot（drop_first），仅用于敏感性。
    """
    feat = [c for c in chem.columns if c not in ID]
    X = chem[ID + feat].copy()
    for c in MISSING_COLS:
        X[f"miss_{c}"] = X[c].isna().astype(int)
    if use_style:
        dummies = pd.get_dummies(
            X["tasting_category_fine"], prefix="style", drop_first=True, dtype=float)
        X = pd.concat([X, dummies], axis=1)
    fcols = [c for c in X.columns if c not in ID]
    return X.set_index("beer")[fcols], fcols


def build_targets(sens: pd.DataFrame, grades: pd.DataFrame, sens_cols: list):
    """返回连续目标 Yz 与等级目标 Yg，索引均为 beer。"""
    Yz = sens.set_index("beer")[sens_cols].astype(float)
    Yg = grades.set_index("beer")[sens_cols].astype(int)
    return Yz, Yg


# ---------------------------------------------------------------- 预处理
class Preprocessor:
    """训练折内拟合：中位数插补 -> 1%/99% 缩尾 -> 标准化。"""

    def __init__(self, winsor=(0.01, 0.99)):
        self.winsor = winsor

    def fit(self, X: pd.DataFrame):
        self.median_ = X.median()
        self.lo_ = X.quantile(self.winsor[0])
        self.hi_ = X.quantile(self.winsor[1])
        Xc = X.clip(self.lo_, self.hi_, axis=1).fillna(self.median_)
        self.mean_ = Xc.mean()
        self.std_ = Xc.std(ddof=0).replace(0, 1.0)
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        Xc = X.clip(self.lo_, self.hi_, axis=1).fillna(self.median_)
        return (Xc - self.mean_) / self.std_


# ---------------------------------------------------------------- 模型
def fit_model(name: str, params: dict, Xtr, Ytr):
    """在训练数据上拟合一个模型；XGBoost 返回逐目标模型列表。"""
    if name == "pls":
        m = PLSRegression(n_components=params["n_components"], scale=False)
        m.fit(Xtr, Ytr)
        return m
    if name == "ridge":
        m = Ridge(alpha=params["alpha"])
        m.fit(Xtr, Ytr)
        return m
    if name == "xgb":
        if not HAS_XGB:
            raise ImportError(
                "xgboost 未安装：conda install -n mcm -c conda-forge xgboost")
        return [xgb.XGBRegressor(**params).fit(Xtr, Ytr[:, j], verbose=False)
                for j in range(Ytr.shape[1])]
    raise ValueError(f"unknown model: {name}")


def predict_model(model, name: str, Xte) -> np.ndarray:
    """模型预测；XGBoost 把逐目标模型拼回矩阵。"""
    if name in ("pls", "ridge"):
        return np.asarray(model.predict(Xte))
    if name == "xgb":
        return np.column_stack([m.predict(Xte) for m in model])
    raise ValueError(f"unknown model: {name}")


def fit_predict(name: str, params: dict, Xtr, Ytr, Xte) -> np.ndarray:
    return predict_model(fit_model(name, params, Xtr, Ytr), name, Xte)


# ---------------------------------------------------------------- 评价
def predict_grades(pred_z: np.ndarray, sens_cols: list,
                   calib: pd.DataFrame, method: str = "robust") -> np.ndarray:
    """把标准化预测映射回 0-6；a/b 来自 calibration_params.csv。"""
    c = calib.set_index("dimension").loc[sens_cols]
    a = c[f"a_{method}"].to_numpy()
    b = c[f"b_{method}"].to_numpy()
    return np.clip(np.round(pred_z * a + b), 0, 6).astype(int)


def dim_metrics(yz_true, yz_pred, yg_true, yg_pred) -> dict:
    """单维连续 + 等级指标；常量目标/单一类别时返回 NaN。"""
    yz_true = np.asarray(yz_true, dtype=float)
    yz_pred = np.asarray(yz_pred, dtype=float)
    yg_true = np.asarray(yg_true, dtype=int)
    yg_pred = np.asarray(yg_pred, dtype=int)
    out = {
        "r2": r2_score(yz_true, yz_pred) if np.std(yz_true) > 0 else np.nan,
        "mae": mean_absolute_error(yz_true, yz_pred),
        "rmse": float(np.sqrt(np.mean((yz_true - yz_pred) ** 2))),
        "spearman": (spearmanr(yz_true, yz_pred).correlation
                     if np.std(yz_true) > 0 and np.std(yz_pred) > 0 else np.nan),
        "qwk": (cohen_kappa_score(yg_true, yg_pred, weights="quadratic",
                                  labels=list(range(7)))
                if len(np.unique(yg_true)) > 1 else np.nan),
        "adj1": float(np.mean(np.abs(yg_true - yg_pred) <= 1)),
        "acc": float(np.mean(yg_true == yg_pred)),
    }
    return out


def evaluate_predictions(pred_z: np.ndarray, Yz: pd.DataFrame, Yg: pd.DataFrame,
                         calib: pd.DataFrame, sens_cols: list,
                         dims: pd.DataFrame, method: str = "robust") -> pd.DataFrame:
    """逐维指标表，合并 family。"""
    Pg = predict_grades(pred_z, sens_cols, calib, method)
    rows = []
    for j, c in enumerate(sens_cols):
        m = dim_metrics(Yz.iloc[:, j].to_numpy(), pred_z[:, j],
                        Yg.iloc[:, j].to_numpy(), Pg[:, j])
        rows.append({"dimension": c, **m})
    out = pd.DataFrame(rows).merge(
        dims[["dimension", "family", "set"]], on="dimension", how="left")
    return out


def macro_summary(per_dim: pd.DataFrame) -> dict:
    return {k: float(np.nanmean(per_dim[k])) for k in METRIC_KEYS}


# ---------------------------------------------------------------- CV
def cv_predict(X: pd.DataFrame, Yz: pd.DataFrame, folds: pd.Series,
               name: str, params: dict) -> np.ndarray:
    """5 折 out-of-fold 预测；预处理在每个训练折内 fit。"""
    Y = Yz.to_numpy(dtype=float)
    pred = np.full(Y.shape, np.nan)
    for k in sorted(np.unique(folds)):
        tr = (folds != k).to_numpy()
        te = (folds == k).to_numpy()
        pre = Preprocessor().fit(X.loc[tr])
        pred[te] = fit_predict(name, params, pre.transform(X.loc[tr]),
                               Y[tr], pre.transform(X.loc[te]))
    return pred


def run_grid(X: pd.DataFrame, Yz: pd.DataFrame, Yg: pd.DataFrame,
             folds: pd.Series, sens_cols: list, calib: pd.DataFrame,
             dims: pd.DataFrame, name: str, grids: list):
    """跑一组超参数；返回 (配置汇总表, 最优配置的逐维表, 最优配置)。"""
    rows, store = [], {}
    for params in grids:
        pred = cv_predict(X, Yz, folds, name, params)
        per_dim = evaluate_predictions(pred, Yz, Yg, calib, sens_cols, dims)
        key = json.dumps(params, sort_keys=True)
        rows.append({"model": name, "config": key,
                     "config_label": config_label(name, params),
                     **macro_summary(per_dim)})
        store[key] = per_dim
    # Q1 的目标是 0-6 等级，优先按 QWK 选配置，R² 作为并列时的次序
    res = (pd.DataFrame(rows)
           .sort_values(["qwk", "r2"], ascending=False)
           .reset_index(drop=True))
    best_cfg = res.loc[0, "config"]
    return res, store[best_cfg], best_cfg


# ---------------------------------------------------------------- 测试集 / 鲁棒性
def fit_full_predict(Xtr: pd.DataFrame, Ytr: np.ndarray, Xte: pd.DataFrame,
                     name: str, params: dict):
    """在完整训练集上拟合，返回 (测试预测, 预处理器, 模型)。"""
    pre = Preprocessor().fit(Xtr)
    model = fit_model(name, params, pre.transform(Xtr), Ytr)
    pred = predict_model(model, name, pre.transform(Xte))
    return pred, pre, model


def mask_columns(X: pd.DataFrame, rate: float, seed: int) -> pd.DataFrame:
    """按列随机置缺，模拟整列化合物测量失败。"""
    rng = np.random.default_rng(seed)
    n = int(round(rate * X.shape[1]))
    cols = rng.choice(X.columns, size=n, replace=False)
    Xm = X.copy()
    Xm[cols] = np.nan
    return Xm

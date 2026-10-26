# -*- coding: utf-8 -*-
"""Q2 逐感官维度的重要性通道。

六条通道
--------
1. XGBoost gain；
2. XGBoost TreeSHAP（平均绝对贡献）；
3. PLS2 系数（k=10，Q1 最优）；
4. ElasticNet 系数（逐维内层 CV）；
5. 6.csv 的 44×50 化学-感官交叉相关（先验）；
6. 1.csv 的单变量 Spearman |ρ|（边际关联，抗小样本过拟合）。

约定
----
- 目标：4.csv 的连续标准化值（`sensory_std.csv`），不是 0–6 伪标签。
- 特征：227 个单体化合物/理化指标 + 4 个缺失指示变量；4 个 ``Total ...``
  汇总节点不进入特征，避免聚合变量抢走单体化合物的贡献。
- 候选池：Top-3/Top-10 只在 **216 个单体化合物** 中提名；11 个理化指标
  （pH、色度、苦度、CO2 等）作为协变量参与模型，但单独放在辅助表里。
- 缺失指示变量不参与 Top 排名。
- 所有通道按维度独立排序；不做跨维度标准化。
"""
from __future__ import annotations

import sys
import warnings
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cross_decomposition import PLSRegression
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import ElasticNet, ElasticNetCV

try:
    import xgboost as xgb
except ImportError as e:  # pragma: no cover
    raise ImportError("需要 xgboost：conda install -n mcm -c conda-forge xgboost") from e

try:
    import q2_graph as qg
except ImportError:  # 直接运行脚本时
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import q2_graph as qg

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
Q1DAT = PROC / "q1"
Q2DAT = PROC / "q2"
Q1_TAB = ROOT / "output" / "q1" / "table"

ID = ["beer", "beer_id", "tasting_category_fine"]
MISSING_COLS = ["amyl.acetate", "aroma_hops_sum",
                "methylpyrazine", "X2.3.butanedione"]

# Q1 选出的 XGBoost 最优配置（d2/n500/lr0.03）
XGB_PARAMS = dict(
    objective="reg:squarederror", tree_method="hist", n_jobs=4,
    random_state=42, verbosity=0, importance_type="gain",
    n_estimators=500, max_depth=2, learning_rate=0.03,
    subsample=0.8, colsample_bytree=0.4, reg_lambda=20.0,
    min_child_weight=10,
)


# ---------------------------------------------------------------- 数据
def load_data() -> dict:
    """读取 Q2 重要性分析所需输入。"""
    nodes = pd.read_csv(Q2DAT / "node_metadata.csv")
    graph_nodes = pd.read_csv(Q2DAT / "graph_nodes.csv")
    nodes = nodes.merge(graph_nodes[["node", "module"]], on="node", how="left")
    return dict(
        chem=pd.read_csv(RAW / "1.csv"),
        chem_log=pd.read_csv(Q1DAT / "chemistry_log10.csv"),
        sens=pd.read_csv(Q1DAT / "sensory_std.csv"),
        nodes=nodes,
        dims=pd.read_csv(Q1DAT / "sensory_dimensions.csv"),
        q1_metrics=pd.read_csv(Q1_TAB / "t8_per_dim_metrics.csv"),
        thr=pd.read_excel(RAW / "8.xlsx", sheet_name="Sensory thresholds"),
    )


def build_feature_matrix(chem_log: pd.DataFrame, sens: pd.DataFrame,
                         nodes: pd.DataFrame, dims: pd.DataFrame):
    """返回 (Xf, Xs, Y, candidate, feat_model)。

    Xf: 中位数插补 + 1%/99% 缩尾后的特征（XGBoost 用）；
    Xs: 再标准化（PLS2 / ElasticNet 用）；
    Y : 连续标准化感官目标；
    candidate: 227 个可提名的化合物/理化指标；
    feat_model: candidate + 4 个缺失指示变量。
    """
    cand = nodes.loc[~nodes["is_aggregate"], "feature"].tolist()
    X0 = chem_log.set_index("beer")[cand].astype(float)

    miss = pd.DataFrame(index=X0.index)
    for c in MISSING_COLS:
        if c in chem_log.columns:
            miss[f"miss_{c}"] = chem_log.set_index("beer")[c].isna().astype(int)
    X = pd.concat([X0, miss], axis=1)

    med = X.median()
    lo = X.quantile(0.01)
    hi = X.quantile(0.99)
    Xf = X.clip(lo, hi, axis=1).fillna(med)
    Xs = (Xf - Xf.mean()) / Xf.std(ddof=0).replace(0, 1.0)

    dim_cols = dims["dimension"].tolist()
    Y = sens.set_index("beer").loc[Xf.index, dim_cols].astype(float)
    if Y.isna().any().any():
        raise ValueError("感官目标存在缺失")
    return Xf, Xs, Y, cand, list(Xf.columns)


def predictability_table(q1_metrics: pd.DataFrame,
                         dims: pd.DataFrame) -> pd.DataFrame:
    """Q1 PLS2 分维指标 + 可信度门槛。"""
    p = (q1_metrics.loc[q1_metrics["model"] == "pls",
                       ["dimension", "r2", "spearman", "qwk"]]
         .merge(dims[["dimension", "set", "family"]], on="dimension", how="left"))
    p["gate"] = np.where((p["spearman"] >= 0.2) & (p["r2"] > 0),
                         "ok", "exploratory")
    return p


# ---------------------------------------------------------------- 通道
def fit_xgb(Xf: pd.DataFrame, Y: pd.DataFrame, params: dict | None = None):
    """逐维 XGBoost；返回 gain 与 mean|SHAP| 两个 231×50 矩阵。"""
    p = dict(XGB_PARAMS if params is None else params)
    gain = np.zeros((Xf.shape[1], Y.shape[1]))
    shap = np.zeros_like(gain)
    dmat = xgb.DMatrix(Xf, feature_names=list(Xf.columns))
    for j, d in enumerate(Y.columns):
        m = xgb.XGBRegressor(**p).fit(Xf, Y[d].to_numpy())
        gain[:, j] = m.feature_importances_
        c = m.get_booster().predict(dmat, pred_contribs=True)
        shap[:, j] = np.abs(c[:, :-1]).mean(axis=0)
    return (pd.DataFrame(gain, index=Xf.columns, columns=Y.columns),
            pd.DataFrame(shap, index=Xf.columns, columns=Y.columns))


def fit_xgb_gain(X: pd.DataFrame, Y: pd.DataFrame,
                 n_estimators: int = 150, n_jobs: int = 1) -> pd.DataFrame:
    """只取 gain 的轻量 XGBoost，供 bootstrap 使用。"""
    p = dict(XGB_PARAMS)
    p["n_estimators"] = n_estimators
    p["n_jobs"] = n_jobs
    gain = np.zeros((X.shape[1], Y.shape[1]))
    for j, d in enumerate(Y.columns):
        m = xgb.XGBRegressor(**p).fit(X, Y[d].to_numpy())
        gain[:, j] = m.feature_importances_
    return pd.DataFrame(gain, index=X.columns, columns=Y.columns)


def fit_pls(Xs: pd.DataFrame, Y: pd.DataFrame, k: int = 10) -> pd.DataFrame:
    """PLS2 多输出系数；返回 |coef| 的 231×50 矩阵。"""
    m = PLSRegression(n_components=k, scale=False).fit(Xs, Y)
    coef = np.abs(np.asarray(m.coef_))
    if coef.shape == (Y.shape[1], Xs.shape[1]):
        coef = coef.T
    return pd.DataFrame(coef, index=Xs.columns, columns=Y.columns)


def fit_univariate(chem_log: pd.DataFrame, Y: pd.DataFrame,
                   feat_model: list) -> pd.DataFrame:
    """逐维单变量 Spearman |ρ|；缺失按成对删除。"""
    cols = [c for c in feat_model if c in chem_log.columns]
    X = chem_log.set_index("beer")[cols].astype(float)
    out = pd.DataFrame(0.0, index=feat_model, columns=Y.columns)
    for d in Y.columns:
        out.loc[cols, d] = X.corrwith(Y[d], method="spearman").abs()
    return out


def fit_enet(Xs: pd.DataFrame, Y: pd.DataFrame, seed: int = 42):
    """逐维 ElasticNetCV；返回 |coef| 矩阵与每维超参数。"""
    warnings.filterwarnings("ignore", category=ConvergenceWarning)
    coef = np.zeros((Xs.shape[1], Y.shape[1]))
    rows = []
    for j, d in enumerate(Y.columns):
        m = ElasticNetCV(
            l1_ratio=[0.1, 0.5, 0.9], alphas=10, cv=5,
            max_iter=5000, random_state=seed, n_jobs=4,
        ).fit(Xs, Y[d].to_numpy())
        coef[:, j] = m.coef_
        rows.append(dict(dimension=d, alpha=float(m.alpha_),
                         l1_ratio=float(m.l1_ratio_),
                         n_nonzero=int((m.coef_ != 0).sum())))
    return (pd.DataFrame(coef, index=Xs.columns, columns=Y.columns),
            pd.DataFrame(rows))


def fit_enet_fixed(Xs: pd.DataFrame, Y: pd.DataFrame,
                   params: pd.DataFrame) -> pd.DataFrame:
    """固定全样本 ElasticNet 超参数，供 bootstrap 快速重采样。"""
    coef = np.zeros((Xs.shape[1], Y.shape[1]))
    pm = params.set_index("dimension")
    for j, d in enumerate(Y.columns):
        if d not in pm.index:
            continue
        alpha = float(pm.loc[d, "alpha"])
        l1 = float(pm.loc[d, "l1_ratio"])
        m = ElasticNet(alpha=alpha, l1_ratio=l1,
                       max_iter=5000).fit(Xs, Y[d].to_numpy())
        coef[:, j] = m.coef_
    return pd.DataFrame(coef, index=Xs.columns, columns=Y.columns)


def build_prior6(chem: pd.DataFrame, thr: pd.DataFrame,
                 feat_model: list, dim_cols: list):
    """把 6.csv 的 44×50 交叉相关映射到 231×50 先验矩阵。"""
    c6 = pd.read_csv(RAW / "6.csv", index_col=0)
    sn = pd.read_excel(RAW / "8.xlsx", sheet_name="Sensory names")

    col_map = {}
    for _, r in sn.iterrows():
        rn = str(r["R_name"]).strip()
        for col in ["CleanName_PanelFeedback", "CleanName_PaperLong",
                    "CleanName_Paper"]:
            v = r.get(col)
            if pd.notna(v):
                col_map.setdefault(qg.norm_name(v), rn)

    name_map, feat_by_norm = qg.name_lookup(chem, thr)
    prior = pd.DataFrame(0.0, index=feat_model, columns=dim_cols)
    unmatched = []
    for row in c6.index:
        f = qg.resolve_feature(row, name_map, feat_by_norm)
        if f not in prior.index:
            unmatched.append(str(row))
            continue
        for col in c6.columns:
            d = col_map.get(qg.norm_name(col))
            if d in prior.columns:
                v = float(c6.loc[row, col])
                if np.isfinite(v):
                    prior.loc[f, d] = max(prior.loc[f, d], abs(v))
    return prior, unmatched


# ---------------------------------------------------------------- 排序与融合
def percentile_ranks(mats: dict, candidate: list) -> dict:
    """每个通道在候选池内按维度转成 0–1 百分位（越大越重要）。"""
    return {k: v.loc[candidate].rank(axis=0, pct=True, method="average")
            for k, v in mats.items()}


def fuse(ranks: dict, weights: dict) -> pd.DataFrame:
    """加权百分位融合。"""
    score = None
    for k, w in weights.items():
        cur = ranks[k] * w
        score = cur if score is None else score + cur
    return score


def _top_set(s: pd.Series, k: int = 20) -> set:
    s = s[s > 0].sort_values(ascending=False)
    return set(s.head(k).index)


def channel_agreement(mats: dict, candidate: list,
                      dim_cols: list) -> pd.DataFrame:
    """通道两两的逐维 Spearman 与 Top-20 Jaccard 均值。"""
    rows = []
    for a, b in combinations(mats, 2):
        rhos, jacs = [], []
        for d in dim_cols:
            x = mats[a].loc[candidate, d].to_numpy()
            y = mats[b].loc[candidate, d].to_numpy()
            if np.std(x) > 0 and np.std(y) > 0:
                rhos.append(stats.spearmanr(x, y).correlation)
            ta = _top_set(mats[a][d].loc[candidate])
            tb = _top_set(mats[b][d].loc[candidate])
            jacs.append(len(ta & tb) / len(ta | tb) if (ta | tb) else np.nan)
        rows.append(dict(channel_a=a, channel_b=b,
                         mean_spearman=float(np.nanmean(rhos)),
                         mean_jaccard=float(np.nanmean(jacs))))
    return pd.DataFrame(rows)


def top_table(score: pd.DataFrame, nodes: pd.DataFrame,
              pred: pd.DataFrame, candidate: list | None = None,
              k: int = 10) -> pd.DataFrame:
    """每维在候选池中取融合分数前 k；补模块、类别、来源、可信度。"""
    if candidate is None:
        candidate = nodes.loc[(~nodes["is_aggregate"]) &
                              (nodes["feature_type"] == "compound"),
                              "feature"].tolist()
    meta = (nodes.loc[~nodes["is_aggregate"]]
            .set_index("feature")[["node", "module", "chemical_class",
                                   "origin", "feature_type"]])
    gate = pred.set_index("dimension")["gate"]
    rows = []
    for d in score.columns:
        s = score.loc[candidate, d].sort_values(ascending=False).head(k)
        for rank, (f, val) in enumerate(s.items(), 1):
            r = meta.loc[f] if f in meta.index else None
            rows.append(dict(
                dimension=d, rank=rank, feature=f,
                node=(r["node"] if r is not None else ""),
                score=float(val),
                module=(r["module"] if r is not None else ""),
                chemical_class=(r["chemical_class"] if r is not None else ""),
                origin=(r["origin"] if r is not None else ""),
                feature_type=(r["feature_type"] if r is not None else ""),
                gate=gate.get(d, ""),
            ))
    return pd.DataFrame(rows)

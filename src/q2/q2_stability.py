# -*- coding: utf-8 -*-
"""Q2 Top-3 融合与 bootstrap 稳定性。

规则
----
- 六通道权重沿用 `03_importance.ipynb` 的固定先验：
  XGB-gain 0.25、XGB-SHAP 0.15、PLS2 0.15、ElasticNet 0.15、
  6.csv 先验 0.15、单变量 Spearman 0.15。
- bootstrap 200 次：每次有放回抽 250 个样本，重算 XGB-gain / PLS2 /
  ElasticNet（固定全样本超参数）；SHAP / 6.csv / 单变量用全样本固定值。
- 最终分数：``0.6 × 融合百分位 + 0.4 × bootstrap Top-3 入选频率``。
- 冗余：最终 Top-3 中若两个化合物 ``|rho| > 0.9``，保留分数高者。
"""
from __future__ import annotations

import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from scipy import stats

try:
    import q2_importance as qi
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import q2_importance as qi

ROOT = Path(__file__).resolve().parents[2]
PROC = ROOT / "data" / "processed"
Q2DAT = PROC / "q2"

WEIGHTS = {
    "xgb_gain": 0.25, "xgb_shap": 0.15, "pls2": 0.15,
    "enet": 0.15, "prior6": 0.15, "univariate": 0.15,
}
CHANNEL_NAMES = {
    "xgb_gain": "XGB-gain", "xgb_shap": "XGB-SHAP", "pls2": "PLS2",
    "enet": "ElasticNet", "prior6": "6.csv 先验",
    "univariate": "单变量 Spearman",
}


def load_inputs() -> dict:
    """读取 03 的产物与 bootstrap 需要的特征/目标。"""
    d = qi.load_data()
    Xf, Xs, Y, cand, feat = qi.build_feature_matrix(
        d["chem_log"], d["sens"], d["nodes"], d["dims"])
    mats_full = {
        k: pd.read_csv(Q2DAT / f"importance_{k}.csv", index_col=0)
        for k in WEIGHTS
    }
    scores = pd.read_csv(Q2DAT / "importance_scores.csv", index_col=0)
    pred = pd.read_csv(Q2DAT / "dim_predictability.csv")
    enet_params = pd.read_csv(Q2DAT / "enet_params.csv")
    comp = d["nodes"][(~d["nodes"]["is_aggregate"]) &
                      (d["nodes"]["feature_type"] == "compound")]["feature"].tolist()
    return dict(d=d, Xf=Xf, Xs=Xs, Y=Y, cand=cand, comp=comp,
                mats_full=mats_full, scores=scores, pred=pred,
                enet_params=enet_params)


# ---------------------------------------------------------------- bootstrap
def _one_boot(seed, Xf, Xs, Y, cand, comp, fixed, weights,
              enet_params, n_estimators):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(Xf), len(Xf))
    Xb, Xbs, Yb = Xf.iloc[idx], Xs.iloc[idx], Y.iloc[idx]
    mats = {
        "xgb_gain": qi.fit_xgb_gain(Xb, Yb, n_estimators=n_estimators, n_jobs=1),
        "xgb_shap": fixed["xgb_shap"],
        "pls2": qi.fit_pls(Xbs, Yb, k=10),
        "enet": qi.fit_enet_fixed(Xbs, Yb, enet_params),
        "prior6": fixed["prior6"],
        "univariate": fixed["univariate"],
    }
    ranks = qi.percentile_ranks(mats, cand)
    score = qi.fuse(ranks, weights)
    return {dim: score.loc[comp, dim].nlargest(3).index.tolist()
            for dim in Y.columns}


def run_bootstrap(Xf, Xs, Y, cand, comp, mats_full, enet_params,
                  n_boot: int = 200, n_estimators: int = 150,
                  n_jobs: int = 8, seed0: int = 2026):
    """并行 bootstrap；返回每次的 {dim: [top3 features]}。"""
    fixed = {k: mats_full[k] for k in ("xgb_shap", "prior6", "univariate")}
    seeds = np.arange(seed0, seed0 + n_boot)
    return Parallel(n_jobs=n_jobs, verbose=5)(
        delayed(_one_boot)(int(s), Xf, Xs, Y, cand, comp, fixed,
                           WEIGHTS, enet_params, n_estimators)
        for s in seeds)


def frequency_table(results, comp: list, dims: list) -> pd.DataFrame:
    """Top-3 入选频率：行=候选化合物，列=感官维度。"""
    freq = pd.DataFrame(0.0, index=comp, columns=dims)
    for res in results:
        for dim, feats in res.items():
            freq.loc[feats, dim] += 1.0
    return freq / len(results)


# ---------------------------------------------------------------- 稳定性/一致性
def stability_grade(freq: float) -> str:
    if freq >= 0.7:
        return "high"
    if freq >= 0.4:
        return "medium"
    return "low"


def _topk(s: pd.Series, k: int = 3) -> set:
    s = s[s > 0].sort_values(ascending=False)
    return set(s.head(k).index)


def method_jaccard(mats: dict, comp: list, dims: list, k: int = 3):
    """通道两两 Top-k Jaccard：返回 (汇总表, 逐维长表)。"""
    summary, by_dim = [], []
    for a, b in combinations(mats, 2):
        vals = []
        for d in dims:
            ta = _topk(mats[a][d].loc[comp], k)
            tb = _topk(mats[b][d].loc[comp], k)
            j = len(ta & tb) / len(ta | tb) if (ta | tb) else np.nan
            vals.append(j)
            by_dim.append(dict(channel_a=a, channel_b=b, dimension=d,
                               jaccard=j))
        summary.append(dict(channel_a=a, channel_b=b,
                            mean_jaccard=float(np.nanmean(vals)),
                            n_dim=int(np.sum(np.isfinite(vals)))))
    return pd.DataFrame(summary), pd.DataFrame(by_dim)


# ---------------------------------------------------------------- 最终选择
def _dedup_select(order, R: pd.DataFrame, k: int = 3):
    """按 order 依次选，遇到 |rho|>0.9 的已选化合物就跳过。"""
    selected = []
    for f in order:
        if any(abs(R.loc[f, g]) > 0.9 for g in selected):
            continue
        selected.append(f)
        if len(selected) == k:
            break
    return selected


def final_table(scores: pd.DataFrame, freq: pd.DataFrame,
                nodes: pd.DataFrame, pred: pd.DataFrame,
                R: pd.DataFrame, comp: list, dims: list,
                w_fusion: float = 0.6, w_freq: float = 0.4,
                k: int = 3) -> pd.DataFrame:
    """最终 Top-k：0.6×融合 + 0.4×bootstrap 频率，再做 |rho|>0.9 去冗余。"""
    fused = scores.loc[comp]
    fq = freq.loc[comp]
    final = w_fusion * fused + w_freq * fq
    meta = (nodes.loc[~nodes["is_aggregate"]]
            .set_index("feature")[["node", "module", "chemical_class",
                                   "origin", "feature_type"]])
    gate = pred.set_index("dimension")["gate"]

    rows = []
    for dim in dims:
        raw_order = final[dim].sort_values(ascending=False).index.tolist()
        selected = _dedup_select(raw_order, R, k)
        raw_rank = {f: i + 1 for i, f in enumerate(raw_order)}
        for rank, f in enumerate(selected, 1):
            r = meta.loc[f]
            rows.append(dict(
                dimension=dim, rank=rank, feature=f,
                node=r["node"], module=r["module"],
                chemical_class=r["chemical_class"], origin=r["origin"],
                feature_type=r["feature_type"],
                final_score=float(final.loc[f, dim]),
                fused_score=float(fused.loc[f, dim]),
                boot_freq=float(fq.loc[f, dim]),
                stability=stability_grade(float(fq.loc[f, dim])),
                raw_rank=int(raw_rank[f]),
                gate=gate.get(dim, ""),
            ))
    return pd.DataFrame(rows)


def rule_sensitivity(scores: pd.DataFrame, freq: pd.DataFrame,
                     R: pd.DataFrame, comp: list, dims: list,
                     k: int = 3) -> pd.DataFrame:
    """三种规则的逐维 Top-k Jaccard：0.6/0.4、纯融合、纯频率。"""
    fused = scores.loc[comp]
    fq = freq.loc[comp]
    blend = 0.6 * fused + 0.4 * fq
    rows = []
    for dim in dims:
        freq_order = (pd.DataFrame({"freq": fq[dim], "fused": fused[dim]})
                      .sort_values(["freq", "fused"], ascending=False,
                                   kind="mergesort").index.tolist())
        orders = {
            "blend_0.6_0.4": blend[dim].sort_values(ascending=False).index.tolist(),
            "fusion_only": fused[dim].sort_values(ascending=False).index.tolist(),
            "freq_only": freq_order,
        }
        sets = {k2: set(_dedup_select(v, R, k)) for k2, v in orders.items()}
        for a, b in combinations(sets, 2):
            ta, tb = sets[a], sets[b]
            rows.append(dict(dimension=dim, rule_a=a, rule_b=b,
                             jaccard=(len(ta & tb) / len(ta | tb)
                                      if (ta | tb) else np.nan)))
    return pd.DataFrame(rows)

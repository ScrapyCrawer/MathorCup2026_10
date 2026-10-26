# -*- coding: utf-8 -*-
"""Q3 公共路径、数据读取、风格划分、特征分组与 PCA 预审。

本模块只做 Q3 第一步（01_preprocess）需要的准备工作：
- 读取 Q1 的 log10 化学矩阵与 Q2 的节点/阈值/Top-3；
- 生成风格样本表和 30% 留出划分；
- 生成 231 个特征的分组与缺陷标记；
- 生成缺陷约束表、逐风格缺陷基线；
- 计算描述性 PCA（全局中位数插补，仅用于 k 选择，不用于最终训练）。
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
Q1DAT = PROC / "q1"
Q2DAT = PROC / "q2"
Q3DAT = PROC / "q3"
Q3 = ROOT / "output" / "q3"
TAB = Q3 / "table"
FIG = Q3 / "figure"

for _d in (Q3DAT, TAB, FIG):
    _d.mkdir(parents=True, exist_ok=True)

ID = ["beer", "beer_id", "tasting_category_fine"]
STYLE_COL = "tasting_category_fine"
MAIN_MIN_N = 8
HOLDOUT_FRAC = 0.30

# 主缺陷：有明确阈值或必须单独约束的化合物
PRIMARY_DEFECTS = {
    "DMS": "DMS",
    "H2S": "H2S",
    "Diacetyl": "X2.3.butanedione",
    "4VG": "X4VG",
    "t2n": "X.E..2.nonenal",
    "Stale hops": "alpha.humulene",
}
# 辅助缺陷/质量项：有阈值就约束，无阈值就只做源浓度上限
AUX_DEFECTS = {
    "Methanethiol": "MeSH",
    "Diethyl sulfide": "DES",
    "Carbon disulfide": "CS2",
    "SO2": "SO2.mg.L.",
    "Acetaldehyde": "acetaldehyde",
}
DEFECT_FEATURES = list(dict.fromkeys(
    list(PRIMARY_DEFECTS.values()) + list(AUX_DEFECTS.values())))

_MASS = {"g/L": 1.0, "mg/L": 1e-3, "ug/L": 1e-6, "µg/L": 1e-6}


def unit_factor(src: str, dst: str):
    """质量浓度单位换算；不可换算返回 None。"""
    src, dst = str(src).strip(), str(dst).strip()
    if src == dst:
        return 1.0
    if src in _MASS and dst in _MASS:
        return _MASS[src] / _MASS[dst]
    return None


def load_inputs() -> dict:
    """读取 Q3 第一步所需输入，并做基本核对。"""
    chem = pd.read_csv(Q1DAT / "chemistry_log10.csv")
    meta = pd.read_csv(Q1DAT / "column_metadata.csv")
    sens = pd.read_csv(Q1DAT / "sensory_std.csv")
    dims = pd.read_csv(Q1DAT / "sensory_dimensions.csv")
    nodes = pd.read_csv(Q2DAT / "node_metadata.csv")
    thr = pd.read_csv(Q2DAT / "threshold_check.csv")
    top3 = pd.read_csv(Q2DAT / "final_top3.csv")
    joint = pd.read_csv(Q2DAT / "stability_rationality_joint.csv")

    feats = [c for c in chem.columns if c not in ID]
    assert len(feats) == 231, len(feats)
    assert set(feats) == set(nodes["feature"]), "1.csv 特征与 Q2 节点表不一致"
    assert chem[STYLE_COL].notna().all()
    return dict(chem=chem, meta=meta, sens=sens, dims=dims,
                nodes=nodes, thr=thr, top3=top3, joint=joint, feats=feats)


def style_summary(chem: pd.DataFrame, seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame]:
    """返回 (风格汇总表, 样本划分表)。

    主风格（n>=8）按风格内 30% 留出；小风格全部标 `loo` 池，
    后续用留一法评价，避免 30% 只剩 1 条。
    """
    style = chem[["beer", STYLE_COL]].copy().rename(columns={STYLE_COL: "style"})
    counts = style["style"].value_counts()
    rng = np.random.default_rng(seed)

    rows, splits = [], []
    for s in sorted(counts.index, key=lambda x: (-counts[x], x)):
        beers = style.loc[style["style"] == s, "beer"].to_numpy()
        n = len(beers)
        role = "main" if n >= MAIN_MIN_N else "exploratory"
        if role == "main":
            n_hold = max(2, int(round(n * HOLDOUT_FRAC)))
            n_hold = min(n_hold, n - 4)  # 至少留 4 条训练
            perm = rng.permutation(beers)
            hold = set(perm[:n_hold])
            n_train = n - n_hold
            cv_scheme = "holdout30"
        else:
            hold = set()
            n_train = n
            cv_scheme = "loo"
        for beer in beers:
            splits.append(dict(
                beer=int(beer), style=s, role=role,
                split="holdout" if beer in hold else "train",
                cv_scheme=cv_scheme))
        rows.append(dict(
            style=s, n=n, share=n / len(style), role=role,
            n_train=n_train, n_holdout=len(hold), cv_scheme=cv_scheme))

    summary = pd.DataFrame(rows).sort_values(
        ["n", "style"], ascending=[False, True]).reset_index(drop=True)
    split = pd.DataFrame(splits).sort_values(["style", "beer"]).reset_index(drop=True)
    return summary, split


def _threshold_log10(threshold_median, threshold_unit, obs_unit, comparable):
    """把阈值换算到 10**chem_log 的尺度，再取 log10。"""
    if not bool(comparable) or not np.isfinite(threshold_median):
        return np.nan, np.nan, "无阈值/不可比"
    factor = unit_factor(threshold_unit, obs_unit)
    if factor is None or threshold_median <= 0:
        return np.nan, np.nan, "单位不可换算"
    return float(np.log10(threshold_median * factor)), factor, ""


def feature_groups(chem: pd.DataFrame, nodes: pd.DataFrame,
                   thr: pd.DataFrame, meta: pd.DataFrame) -> pd.DataFrame:
    """231 个特征的分组、化学类别、来源、缺陷标记与阈值信息。"""
    g = nodes[["node", "feature", "feature_type", "chemical_class", "origin",
               "is_aggregate", "threshold_mean", "threshold_median", "unit"]].copy()
    g = g.merge(meta[["feature", "column_unit"]], on="feature", how="left",
                validate="one_to_one")
    g = g.merge(thr[["feature", "threshold_unit", "obs_unit", "comparable",
                     "unit_note", "obs_median", "obs_p95", "obs_max",
                     "exceed_rate"]],
                on="feature", how="left", validate="one_to_one")
    g["group"] = g["feature_type"]
    g["is_primary_defect"] = g["feature"].isin(PRIMARY_DEFECTS.values())
    g["is_aux_defect"] = g["feature"].isin(AUX_DEFECTS.values())
    g["is_defect"] = g["is_primary_defect"] | g["is_aux_defect"]
    g["has_threshold"] = g["comparable"].fillna(False).astype(bool)

    order = {"aggregate": 2, "physicochemical": 1, "compound": 0}
    g["_order"] = g["group"].map(order).fillna(9)
    g = g.sort_values(["_order", "feature"]).drop(columns="_order").reset_index(drop=True)
    assert len(g) == len(chem.columns) - len(ID)
    return g


def defect_constraints(groups: pd.DataFrame) -> pd.DataFrame:
    """主/辅缺陷的阈值、log10 上界、真实超阈率。"""
    label = {**PRIMARY_DEFECTS, **AUX_DEFECTS}
    rows = []
    for name, feat in label.items():
        r = groups.loc[groups["feature"] == feat].iloc[0]
        log10_thr, factor, note = _threshold_log10(
            r["threshold_median"], r["threshold_unit"], r["obs_unit"], r["comparable"])
        rows.append(dict(
            name=name, feature=feat, kind="primary" if feat in PRIMARY_DEFECTS.values() else "auxiliary",
            threshold_mean=r["threshold_mean"],
            threshold_median=r["threshold_median"],
            threshold_unit=r["threshold_unit"], obs_unit=r["obs_unit"],
            factor=factor, log10_threshold_median=log10_thr,
            comparable=bool(r["comparable"]) if pd.notna(r["comparable"]) else False,
            obs_median=r["obs_median"], obs_p95=r["obs_p95"], obs_max=r["obs_max"],
            real_exceed_rate=r["exceed_rate"], unit_note=note or r["unit_note"],
        ))
    out = pd.DataFrame(rows)
    out["kind"] = pd.Categorical(out["kind"], ["primary", "auxiliary"], ordered=True)
    return out.sort_values(["kind", "name"]).reset_index(drop=True)


def defect_style_baseline(chem: pd.DataFrame, groups: pd.DataFrame) -> pd.DataFrame:
    """每个缺陷特征 × 风格的观测中位数、95% 分位、超阈率。"""
    rows = []
    for _, r in groups.loc[groups["is_defect"]].iterrows():
        f = r["feature"]
        x = chem[["beer", STYLE_COL, f]].dropna()
        thr_log10, _, _ = _threshold_log10(
            r["threshold_median"], r["threshold_unit"], r["obs_unit"], r["comparable"])
        for s, sub in x.groupby(STYLE_COL):
            vals = np.power(10.0, sub[f].astype(float).to_numpy())
            exceed = np.nan
            if np.isfinite(thr_log10):
                exceed = float(np.mean(sub[f].astype(float).to_numpy() > thr_log10))
            rows.append(dict(
                feature=f, style=s, n=len(sub),
                obs_median=float(np.nanmedian(vals)),
                obs_p95=float(np.nanquantile(vals, 0.95)),
                obs_max=float(np.nanmax(vals)),
                exceed_rate=exceed,
            ))
    return pd.DataFrame(rows)


def marginal_params(chem: pd.DataFrame, groups: pd.DataFrame) -> pd.DataFrame:
    """逐特征边缘分布审计；全局中位数仅作描述，最终训练在折内重估。"""
    feats = groups["feature"].tolist()
    rows = []
    for f in feats:
        x = chem[f].astype(float)
        v = x.dropna()
        rows.append(dict(
            feature=f,
            group=groups.loc[groups["feature"] == f, "group"].iloc[0],
            n=int(v.size), missing=int(x.isna().sum()),
            missing_rate=float(x.isna().mean()),
            median=float(v.median()) if len(v) else np.nan,
            p01=float(v.quantile(0.01)) if len(v) else np.nan,
            p99=float(v.quantile(0.99)) if len(v) else np.nan,
            min=float(v.min()) if len(v) else np.nan,
            max=float(v.max()) if len(v) else np.nan,
            skew=float(v.skew()) if len(v) > 2 else np.nan,
            kurtosis=float(v.kurtosis()) if len(v) > 3 else np.nan,
            n_unique=int(v.nunique()),
            tie_ratio=float(1 - v.nunique() / len(v)) if len(v) else np.nan,
            is_constant=bool(v.nunique() <= 1),
        ))
    return pd.DataFrame(rows)


def pca_audit(chem: pd.DataFrame, groups: pd.DataFrame,
              k_main: int = 20, candidates=(12, 20, 30, 61)):
    """描述性 PCA：全局中位数插补 + 标准化；返回方差表、载荷、得分。"""
    feats = groups["feature"].tolist()
    X = chem.set_index("beer")[feats].astype(float)
    X = X.fillna(X.median())
    Z = StandardScaler().fit_transform(X)
    pca = PCA().fit(Z)
    ratio = pca.explained_variance_ratio_
    cum = np.cumsum(ratio)

    var = pd.DataFrame({
        "k": np.arange(1, len(ratio) + 1),
        "explained_variance_ratio": ratio,
        "cumulative": cum,
        "candidate": [int(k) in set(candidates) for k in range(1, len(ratio) + 1)],
    })
    scores = pd.DataFrame(
        pca.transform(Z)[:, :k_main],
        index=X.index,
        columns=[f"PC{i}" for i in range(1, k_main + 1)]).reset_index()
    loadings = pd.DataFrame(
        pca.components_[:k_main].T,
        index=feats,
        columns=[f"PC{i}" for i in range(1, k_main + 1)]).reset_index(names="feature")
    return var, loadings, scores, pca, X


def setup_payload(chem: pd.DataFrame, styles: pd.DataFrame,
                  groups: pd.DataFrame, constraints: pd.DataFrame,
                  var: pd.DataFrame, k_main: int = 20) -> dict:
    """写入 q3_setup.json 的配置与关键数字。"""
    counts = styles.set_index("style")["n"].to_dict()
    main = styles.loc[styles["role"] == "main", "style"].tolist()
    small = styles.loc[styles["role"] == "exploratory", "style"].tolist()
    cand = [12, 20, 30, 61]
    variance = {int(k): float(var.loc[var["k"] == k, "cumulative"].iloc[0]) for k in cand}
    q1_tab = ROOT / "output" / "q1" / "table" / "t7_test_model_comparison.csv"
    q1_info = {"model": "pls", "n_components": 10, "r2": None, "qwk": None}
    if q1_tab.exists():
        t7 = pd.read_csv(q1_tab)
        row = t7.loc[t7["model"] == "pls"].head(1)
        if len(row):
            q1_info.update(model=str(row.iloc[0]["model"]),
                           r2=float(row.iloc[0]["r2"]),
                           qwk=float(row.iloc[0]["qwk"]))
    return dict(
        seed=42, style_col=STYLE_COL,
        n_samples=int(len(chem)), n_styles=int(styles.shape[0]),
        style_counts={k: int(v) for k, v in counts.items()},
        main_styles=main, small_styles=small, main_min_n=MAIN_MIN_N,
        holdout_frac=HOLDOUT_FRAC,
        feature_counts={
            "total": int(groups.shape[0]),
            "compound": int((groups["group"] == "compound").sum()),
            "physicochemical": int((groups["group"] == "physicochemical").sum()),
            "aggregate": int((groups["group"] == "aggregate").sum()),
        },
        defect_primary={k: v for k, v in PRIMARY_DEFECTS.items()},
        defect_aux={k: v for k, v in AUX_DEFECTS.items()},
        threshold_policy="median 主用，mean 敏感性",
        pca_k_main=int(k_main), pca_k_candidates=cand,
        pca_cumulative={k: variance[k] for k in cand},
        n_synthetic_per_style=200,
        q1_sensory_model=q1_info,
        sensory_dims=int(pd.read_csv(Q1DAT / "sensory_std.csv").shape[1] - len(ID)),
        generated_space="231 维（216 化合物 + 11 理化 + 4 汇总）",
        aggregate_policy="汇总列不硬加总，只做均值/方向一致性检查",
    )


def export_step1(d: dict, styles: pd.DataFrame, split: pd.DataFrame,
                 groups: pd.DataFrame, constraints: pd.DataFrame,
                 style_base: pd.DataFrame, marginal: pd.DataFrame,
                 var: pd.DataFrame, loadings: pd.DataFrame,
                 scores: pd.DataFrame, setup: dict) -> None:
    """写 data/processed/q3 与 output/q3/table。"""
    files = {
        "style_summary.csv": styles,
        "style_split.csv": split,
        "feature_groups.csv": groups,
        "defect_constraints.csv": constraints,
        "defect_style_baseline.csv": style_base,
        "marginal_params.csv": marginal,
        "pca_variance.csv": var,
        "pca_loadings.csv": loadings,
        "pca_scores.csv": scores,
    }
    for name, df in files.items():
        df.to_csv(Q3DAT / name, index=False, encoding="utf-8-sig")
    (Q3DAT / "q3_setup.json").write_text(
        json.dumps(setup, ensure_ascii=False, indent=2), encoding="utf-8")

    table_map = {
        "t01_style_summary.csv": styles,
        "t02_feature_groups.csv": groups,
        "t03_defect_constraints.csv": constraints,
        "t04_pca_variance.csv": var,
        "t05_style_split.csv": split,
        "t06_defect_style_baseline.csv": style_base,
    }
    for name, df in table_map.items():
        df.to_csv(TAB / name, index=False, encoding="utf-8-sig")


def readme_step1(styles: pd.DataFrame, groups: pd.DataFrame,
                 constraints: pd.DataFrame, var: pd.DataFrame,
                 setup: dict) -> str:
    """生成 01_preprocess 的 README 文本。"""
    c = constraints.set_index("feature")
    v = var.set_index("k")["cumulative"]
    return f"""# Q3 中间数据说明（第一步）

生成脚本：`src/q3/01_preprocess.ipynb`

## 文件

| 文件 | 行×列 | 说明 |
|---|---|---|
| `style_summary.csv` | {styles.shape[0]}×{styles.shape[1]} | 22 风格样本量、主/探索性、训练/留出数 |
| `style_split.csv` | 250×5 | 每款酒的风格、角色、split、cv_scheme |
| `feature_groups.csv` | {groups.shape[0]}×{groups.shape[1]} | 231 特征分组、化学类别、来源、缺陷标记、阈值 |
| `defect_constraints.csv` | {constraints.shape[0]}×{constraints.shape[1]} | 主/辅缺陷阈值、log10 上界、真实超阈率 |
| `defect_style_baseline.csv` | — | 缺陷 × 风格的观测中位数/95%/超阈率 |
| `marginal_params.csv` | 231×15 | 逐特征缺失、分位、偏度、峰度、重复值 |
| `pca_variance.csv` | 231×4 | 每个 k 的解释方差比例与累计 |
| `pca_loadings.csv` | 231×{1 + setup['pca_k_main']} | 主 k={setup['pca_k_main']} 的载荷 |
| `pca_scores.csv` | 250×{1 + setup['pca_k_main']} | 主 k={setup['pca_k_main']} 的得分 |
| `q3_setup.json` | — | Q3 主配置、风格、缺陷、PCA 候选 |

## 关键数字

- 231 个特征：{setup['feature_counts']['compound']} 化合物 + {setup['feature_counts']['physicochemical']} 理化 + {setup['feature_counts']['aggregate']} 汇总。
- 主风格（n≥{setup['main_min_n']}）：{len(setup['main_styles'])} 类；小风格：{len(setup['small_styles'])} 类。
- PCA 主 k={setup['pca_k_main']}，累计解释方差 {setup['pca_cumulative'][setup['pca_k_main']]:.3f}。
- k=61（85% 方差）累计 {setup['pca_cumulative'][61]:.3f}；仅作敏感性。
- 缺陷主项：DMS、H2S、双乙酰、4VG、t2n、α-葎草烯；t2n 无阈值。
- 缺陷约束表 {constraints.shape[0]} 行，primary {int((constraints['kind']=='primary').sum())} / auxiliary {int((constraints['kind']=='auxiliary').sum())}。

## 口径

- 第一步 PCA 使用全局中位数插补，仅用于描述性 k 选择；正式训练时在折内重估中位数。
- 主风格按 30% 留出；小风格全部标 `loo` 池，不强行 30%。
- 4 个汇总列保留在 231 维中，但不做硬加总约束；第二步只做均值/方向一致性检查。
- 缺陷阈值主用 median，mean 作敏感性；t2n 没有 8.xlsx 阈值，只能用源浓度/风格分位上限。
"""

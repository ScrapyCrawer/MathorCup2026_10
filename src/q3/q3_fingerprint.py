# -*- coding: utf-8 -*-
"""Q3 第五步：风味指纹与敏感性。

三路证据：
1. 风格均值 vs 全局均值的 log2FC；
2. 风格分类器 TreeSHAP 的 mean|SHAP|；
3. Q2 Top-3（A/B 证据加权）。
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import shap
from scipy.stats import spearmanr
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier

import q3_common as qc

WEIGHTS = {"fc": 0.40, "shap": 0.35, "q2": 0.25}
SMALL_WEIGHTS = {"fc": 0.60, "q2": 0.40}
KEY_DIMS = ["alcohol", "body", "bitternes", "A_esters_all", "A_hops_all"]


def load_inputs() -> dict:
    chem = pd.read_csv(qc.Q1DAT / "chemistry_log10.csv")
    sens = pd.read_csv(qc.Q1DAT / "sensory_std.csv")
    dims = pd.read_csv(qc.Q1DAT / "sensory_dimensions.csv")
    styles = pd.read_csv(qc.Q3DAT / "style_summary.csv")
    split = pd.read_csv(qc.Q3DAT / "style_split.csv")
    groups = pd.read_csv(qc.Q3DAT / "feature_groups.csv")
    joint = pd.read_csv(qc.Q2DAT / "stability_rationality_joint.csv")
    syn = pd.read_csv(qc.Q3DAT / "synthetic_profiles.csv")
    return dict(chem=chem, sens=sens, dims=dims, styles=styles, split=split,
                groups=groups, joint=joint, syn=syn,
                features=groups["feature"].tolist(),
                compounds=groups.loc[groups["group"] == "compound", "feature"].tolist())


def style_dims(inp: dict, top_n: int = 5) -> pd.DataFrame:
    """每风格 vs 其余样本的 Cohen's d；取正向 top_n。"""
    sens = inp["sens"].set_index("beer")
    dims = inp["dims"]["dimension"].tolist()
    rows = []
    for _, r in inp["styles"].iterrows():
        s = r["style"]
        beers = inp["split"].loc[inp["split"]["style"] == s, "beer"]
        a = sens.loc[beers, dims].astype(float)
        b = sens.drop(index=beers)[dims].astype(float)
        m1, m0 = a.mean(), b.mean()
        s1, s0 = a.std(ddof=1), b.std(ddof=1)
        pooled = np.sqrt(((len(a) - 1) * s1 ** 2 + (len(b) - 1) * s0 ** 2)
                         / max(len(a) + len(b) - 2, 1))
        d = (m1 - m0) / pooled.replace(0, np.nan)
        d = d.fillna(0.0).sort_values(ascending=False)
        for rank, (dim, val) in enumerate(d.head(top_n).items(), 1):
            rows.append(dict(style=s, rank=rank, dimension=dim, cohens_d=float(val)))
    return pd.DataFrame(rows)


def _q2_map(joint: pd.DataFrame, dims: list, compounds: list,
            support_mode: str = "AB") -> pd.Series:
    """把 Q2 的 A/B 证据映射到化合物权重。"""
    out = pd.Series(0.0, index=compounds)
    sub = joint[joint["dimension"].isin(dims)]
    for r in sub.itertuples():
        v = str(r.joint_verdict)
        if support_mode == "AB":
            w = 1.0 if v.startswith("A") else 0.5 if v.startswith("B") else 0.0
        else:
            w = 1.0 if v.startswith("A") else 0.0
        if w > 0 and r.feature in out.index:
            out[r.feature] = max(out.loc[r.feature], w)
    return out


def _fit_classifier(inp: dict):
    chem, split, styles = inp["chem"], inp["split"], inp["styles"]
    features = inp["features"]
    main = styles.loc[styles["role"] == "main", "style"].tolist()
    tr = chem.merge(split.loc[split["split"] == "train", ["beer"]], on="beer")
    tr = tr.loc[tr["tasting_category_fine"].isin(main)].copy()
    X = tr[features].astype(float)
    med = X.median()
    X = X.fillna(med)
    le = LabelEncoder().fit(main)
    y = le.transform(tr["tasting_category_fine"])
    clf = XGBClassifier(
        objective="multi:softprob", num_class=len(main),
        n_estimators=250, max_depth=3, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8, reg_lambda=2.0,
        n_jobs=4, random_state=42, eval_metric="mlogloss",
    ).fit(X, y, verbose=False)
    return clf, le, med


def shap_evidence(inp: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """main 风格的 TreeSHAP mean|SHAP|；返回 (长表, 16×231 矩阵)。"""
    clf, le, med = _fit_classifier(inp)
    X = inp["chem"].merge(
        inp["split"].loc[inp["split"]["split"] == "train", ["beer"]], on="beer")
    X = X.loc[X["tasting_category_fine"].isin(le.classes_)].copy()
    Xf = X[inp["features"]].astype(float).fillna(med)
    explainer = shap.TreeExplainer(clf)
    sv = explainer.shap_values(Xf)
    n, p = Xf.shape
    c = len(le.classes_)
    rows, mat = [], {}
    for style in le.classes_:
        idx = int(np.where(le.classes_ == style)[0][0])
        if isinstance(sv, list):
            arr = np.asarray(sv[idx])
        else:
            arr = np.asarray(sv)
            if arr.ndim == 3:
                if arr.shape[2] == c:
                    arr = arr[:, :, idx]
                elif arr.shape[0] == c:
                    arr = arr[idx, :, :]
                else:
                    raise ValueError(f"unexpected SHAP shape {arr.shape}")
        vals = np.abs(arr).mean(axis=0)
        mat[style] = vals
        for f, v in zip(inp["features"], vals):
            rows.append(dict(style=style, feature=f, mean_abs_shap=float(v)))
    return pd.DataFrame(rows), pd.DataFrame(mat, index=inp["features"]).T


def _fc_table(inp: dict, source: str = "real") -> pd.DataFrame:
    """风格均值相对全局均值的 log2FC；source=real 或 fidelity。"""
    compounds = inp["compounds"]
    if source == "real":
        df = inp["chem"].copy()
        group = "tasting_category_fine"
    else:
        df = inp["syn"].loc[inp["syn"]["version"] == "fidelity"].copy()
        group = "style"
    X = df[compounds].astype(float)
    X = X.fillna(X.median())
    gmean = X.mean()
    rows = []
    for style in inp["styles"]["style"]:
        sub = X.loc[df[group] == style]
        if len(sub) == 0:
            continue
        diff = sub.mean() - gmean
        for f, v in diff.items():
            rows.append(dict(style=style, feature=f, log2fc=float(v * np.log2(10))))
    return pd.DataFrame(rows)


def _pct(s: pd.Series) -> pd.Series:
    if s.abs().sum() < 1e-12:
        return pd.Series(0.0, index=s.index)
    return s.abs().rank(pct=True, method="average").fillna(0.0)


def build_fingerprint(inp: dict, dim_top_n: int = 5,
                      weights: dict = WEIGHTS,
                      support_mode: str = "AB",
                      fc_source: str = "real") -> pd.DataFrame:
    """返回全部风格 × 216 化合物的指纹表。"""
    dims = style_dims(inp, top_n=dim_top_n)
    fc = _fc_table(inp, source=fc_source)
    _, shap_mat = shap_evidence(inp)
    q2 = {}
    for style in inp["styles"]["style"]:
        ds = dims.loc[dims["style"] == style, "dimension"].tolist()
        q2[style] = _q2_map(inp["joint"], ds, inp["compounds"], support_mode)

    rows = []
    for style in inp["styles"]["style"]:
        role = inp["styles"].loc[inp["styles"]["style"] == style, "role"].iloc[0]
        f = fc.loc[fc["style"] == style].set_index("feature")["log2fc"].reindex(inp["compounds"])
        f = f.fillna(0.0)
        if style in shap_mat.index:
            sh = shap_mat.loc[style].reindex(inp["compounds"]).fillna(0.0)
            w = weights
        else:
            sh = pd.Series(0.0, index=inp["compounds"])
            w = SMALL_WEIGHTS
        q = q2[style]
        fp, sp, qp = _pct(f), _pct(sh), _pct(q)
        if style in shap_mat.index:
            score = w["fc"] * fp + w["shap"] * sp + w["q2"] * qp
        else:
            score = w["fc"] * fp + w["q2"] * qp
        for c in inp["compounds"]:
            rows.append(dict(
                style=style, role=role, compound=c,
                log2fc=float(f[c]), direction="up" if f[c] >= 0 else "down",
                shap_mean_abs=float(sh[c]) if style in shap_mat.index else np.nan,
                q2_weight=float(q[c]),
                fc_pct=float(fp[c]), shap_pct=float(sp[c]), q2_pct=float(qp[c]),
                fingerprint_score=float(score[c]),
            ))
    out = pd.DataFrame(rows)
    out["rank"] = out.groupby("style")["fingerprint_score"].rank(ascending=False, method="first").astype(int)
    out = out.sort_values(["style", "rank"]).reset_index(drop=True)
    return out


def _top_set(df: pd.DataFrame, style: str, k: int = 10) -> set:
    return set(df.loc[(df["style"] == style) & (df["rank"] <= k), "compound"])


def bootstrap_stability(inp: dict, fp: pd.DataFrame, B: int = 100,
                        seed: int = 42) -> pd.DataFrame:
    """风格内 bootstrap 的 log2FC 稳定性；SHAP/Q2 固定。"""
    rng = np.random.default_rng(seed)
    compounds = inp["compounds"]
    global_mean = inp["chem"][compounds].astype(float).fillna(
        inp["chem"][compounds].astype(float).median()).mean()
    base = {s: _top_set(fp, s) for s in fp["style"].unique()}
    rows = []
    for style in inp["styles"]["style"]:
        sub = inp["chem"].loc[inp["chem"]["tasting_category_fine"] == style, compounds].astype(float)
        sub = sub.fillna(sub.median())
        base_sub = fp.loc[fp["style"] == style].set_index("compound").reindex(compounds)
        role = base_sub["role"].iloc[0]
        w = WEIGHTS if role == "main" else SMALL_WEIGHTS
        base_score = base_sub["fingerprint_score"]
        js, rhos = [], []
        for _ in range(B):
            idx = rng.integers(0, len(sub), len(sub))
            diff = sub.iloc[idx].mean() - global_mean
            f = diff * np.log2(10)
            fc_pct = _pct(f)
            if role == "main":
                score = (w["fc"] * fc_pct +
                         w["shap"] * base_sub["shap_pct"] +
                         w["q2"] * base_sub["q2_pct"])
            else:
                score = w["fc"] * fc_pct + w["q2"] * base_sub["q2_pct"]
            top = set(score.sort_values(ascending=False).head(10).index)
            js.append(len(top & base[style]) / len(top | base[style]) if (top | base[style]) else 1.0)
            rhos.append(spearmanr(score, base_score).statistic)
        rows.append(dict(style=style, n=len(sub),
                         jaccard_mean=float(np.nanmean(js)),
                         jaccard_sd=float(np.nanstd(js)),
                         rank_rho_mean=float(np.nanmean(rhos)),
                         rank_rho_sd=float(np.nanstd(rhos))))
    return pd.DataFrame(rows)


def sensitivity(inp: dict, base: pd.DataFrame) -> pd.DataFrame:
    """指纹对权重、Q2 支持口径、top 维度和真实/合成 FC 的敏感性。"""
    scenarios = []
    # 权重
    for name, w in [
        ("base", WEIGHTS),
        ("fc_heavy", {"fc": 0.55, "shap": 0.25, "q2": 0.20}),
        ("shap_heavy", {"fc": 0.25, "shap": 0.50, "q2": 0.25}),
    ]:
        alt = build_fingerprint(inp, dim_top_n=5, weights=w)
        scenarios.append((name, alt))
    # Q2 只用 A
    alt = build_fingerprint(inp, dim_top_n=5, weights=WEIGHTS, support_mode="A")
    scenarios.append(("q2_A_only", alt))
    # Q2 维度 3 / 8
    for n in [3, 8]:
        alt = build_fingerprint(inp, dim_top_n=n, weights=WEIGHTS)
        scenarios.append((f"top_dims_{n}", alt))
    # 合成谱 log2FC
    alt = build_fingerprint(inp, dim_top_n=5, weights=WEIGHTS, fc_source="fidelity")
    scenarios.append(("synthetic_fc", alt))

    rows = []
    for name, alt in scenarios:
        js = []
        for style in base["style"].unique():
            a, b = _top_set(base, style), _top_set(alt, style)
            js.append(len(a & b) / len(a | b) if (a | b) else 1.0)
        rows.append(dict(scenario=name, n_styles=len(js),
                         jaccard_mean=float(np.mean(js)),
                         jaccard_min=float(np.min(js)),
                         jaccard_p05=float(np.quantile(js, 0.05))))
    return pd.DataFrame(rows)


def export(inp: dict, fp: pd.DataFrame, dims: pd.DataFrame,
           stab: pd.DataFrame, sens: pd.DataFrame) -> None:
    top = fp[fp["rank"] <= 10].copy()
    files = {
        "fingerprint_full.csv": fp,
        "fingerprint_top10.csv": top,
        "fingerprint_dims.csv": dims,
        "fingerprint_stability.csv": stab,
        "fingerprint_sensitivity.csv": sens,
    }
    for name, df in files.items():
        df.to_csv(qc.Q3DAT / name, index=False, encoding="utf-8-sig")
    table_map = {
        "t24_fingerprint_full.csv": fp,
        "t25_fingerprint_top10.csv": top,
        "t26_fingerprint_dims.csv": dims,
        "t27_fingerprint_stability.csv": stab,
        "t28_fingerprint_sensitivity.csv": sens,
    }
    for name, df in table_map.items():
        df.to_csv(qc.TAB / name, index=False, encoding="utf-8-sig")

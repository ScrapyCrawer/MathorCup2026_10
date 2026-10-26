# -*- coding: utf-8 -*-
"""Q3 第三步：生成质量、风格分类与感官画像验证。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from scipy.stats import spearmanr, wasserstein_distance
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import f1_score, accuracy_score
from xgboost import XGBClassifier

import q3_common as qc

# Q1 打分器
sys.path.insert(0, str(qc.ROOT / "src" / "q1"))
import q1_model as qm


def load_inputs() -> dict:
    setup = json.loads((qc.Q3DAT / "q3_setup.json").read_text(encoding="utf-8"))
    chem = pd.read_csv(qc.Q1DAT / "chemistry_log10.csv")
    sens = pd.read_csv(qc.Q1DAT / "sensory_std.csv")
    dims = pd.read_csv(qc.Q1DAT / "sensory_dimensions.csv")
    split = pd.read_csv(qc.Q3DAT / "style_split.csv")
    styles = pd.read_csv(qc.Q3DAT / "style_summary.csv")
    groups = pd.read_csv(qc.Q3DAT / "feature_groups.csv")
    syn = pd.read_csv(qc.Q3DAT / "synthetic_profiles.csv")
    return dict(setup=setup, chem=chem, sens=sens, dims=dims, split=split,
                styles=styles, groups=groups, syn=syn,
                features=groups["feature"].tolist())


def _prep_real(chem: pd.DataFrame, features: list, train_beers) -> tuple[pd.DataFrame, pd.Series]:
    """训练折中位数插补后的 231 维矩阵 + 标准化器。"""
    X = chem.set_index("beer").loc[train_beers, features].astype(float)
    med = X.median()
    X = X.fillna(med)
    scaler = StandardScaler().fit(X)
    return X, med, scaler


def _mmd_rbf(A: np.ndarray, B: np.ndarray) -> float:
    """RBF 核 MMD；带宽用合并样本的中位距离。"""
    Z = np.vstack([A, B])
    D = cdist(Z, Z, metric="euclidean")
    med = np.median(D[D > 0]) if np.any(D > 0) else 1.0
    gamma = 1.0 / (med ** 2 + 1e-12)
    K = np.exp(-gamma * (D ** 2))
    n = len(A)
    Kaa = K[:n, :n]
    Kbb = K[n:, n:]
    Kab = K[:n, n:]
    return float(Kaa.mean() + Kbb.mean() - 2 * Kab.mean())


def _energy(A: np.ndarray, B: np.ndarray) -> float:
    D_ab = cdist(A, B).mean()
    D_aa = cdist(A, A).mean()
    D_bb = cdist(B, B).mean()
    return float(2 * D_ab - D_aa - D_bb)


def distribution_metrics(chem: pd.DataFrame, syn: pd.DataFrame, features: list,
                         styles: pd.DataFrame, split: pd.DataFrame,
                         version: str, scope: str = "all") -> pd.DataFrame:
    """逐风格 Wasserstein/MMD/energy；scope=all 或 holdout。"""
    train_beers = set(split.loc[split["split"] == "train", "beer"])
    X_train, med, scaler = _prep_real(chem, features, list(train_beers))
    rows = []
    for _, r in styles.iterrows():
        s = r["style"]
        if scope == "holdout" and r["role"] != "main":
            continue
        if scope == "holdout":
            beers = split.loc[(split["style"] == s) & (split["split"] == "holdout"), "beer"]
            real_scope = "holdout"
        else:
            beers = split.loc[split["style"] == s, "beer"]
            real_scope = "all"
        real = chem.set_index("beer").loc[beers, features].astype(float).fillna(med)
        sg = syn[(syn["style"] == s) & (syn["version"] == version)]
        if len(sg) == 0 or len(real) == 0:
            continue
        synth = sg[features].astype(float)
        w, w_norm = [], []
        for f in features:
            a = real[f].to_numpy()
            b = synth[f].to_numpy()
            wd = wasserstein_distance(a, b)
            iqr = np.subtract(*np.percentile(a, [75, 25]))
            scale = float(iqr) if iqr > 1e-9 else float(np.std(a)) if np.std(a) > 1e-9 else 1.0
            w.append(wd)
            w_norm.append(wd / scale)
        A = scaler.transform(real[features])
        B = scaler.transform(synth[features])
        rows.append(dict(
            style=s, version=version, role=r["role"], real_scope=real_scope,
            n_real=len(real), n_synth=len(synth),
            wasserstein_median=float(np.median(w)),
            wasserstein_p95=float(np.quantile(w, 0.95)),
            wasserstein_norm_median=float(np.median(w_norm)),
            wasserstein_norm_p95=float(np.quantile(w_norm, 0.95)),
            mmd=_mmd_rbf(A, B), energy=_energy(A, B),
        ))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 风格分类器
def style_classifier(inp: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """只用真实训练数据训练 XGBoost，评价合成谱的目标风格概率。"""
    chem, syn = inp["chem"], inp["syn"]
    styles, split = inp["styles"], inp["split"]
    features = inp["features"]
    main = styles.loc[styles["role"] == "main", "style"].tolist()
    train = split.loc[split["split"] == "train"]
    tr = chem.merge(train[["beer"]], on="beer", how="inner")
    tr = tr[tr["tasting_category_fine"].isin(main)].copy()
    X = tr[features].astype(float)
    med = X.median()
    X = X.fillna(med)
    le = LabelEncoder().fit(main)
    y = le.transform(tr["tasting_category_fine"])

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_rows = []
    for fold, (ti, vi) in enumerate(cv.split(X, y), 1):
        clf = XGBClassifier(
            objective="multi:softprob", num_class=len(main),
            n_estimators=250, max_depth=3, learning_rate=0.05,
            subsample=0.8, colsample_bytree=0.8, reg_lambda=2.0,
            n_jobs=4, random_state=42, eval_metric="mlogloss",
        )
        clf.fit(X.iloc[ti], y[ti], verbose=False)
        pred = clf.predict(X.iloc[vi])
        cv_rows.append(dict(fold=fold,
                            macro_f1=float(f1_score(y[vi], pred, average="macro")),
                            accuracy=float(accuracy_score(y[vi], pred))))
    cv_df = pd.DataFrame(cv_rows)

    clf = XGBClassifier(
        objective="multi:softprob", num_class=len(main),
        n_estimators=250, max_depth=3, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8, reg_lambda=2.0,
        n_jobs=4, random_state=42, eval_metric="mlogloss",
    )
    clf.fit(X, y, verbose=False)
    syn_main = syn[syn["style"].isin(main)].copy()
    Xs = syn_main[features].astype(float).fillna(med)
    proba = clf.predict_proba(Xs)
    pred = clf.predict(Xs)
    rows = []
    for s in main:
        idx = le.transform([s])[0]
        for v in ["compliant", "fidelity"]:
            sub = (syn_main["style"].to_numpy() == s) & (syn_main["version"].to_numpy() == v)
            p = proba[sub, idx]
            p_all = proba[sub]
            ent = -np.sum(p_all * np.log(p_all + 1e-12), axis=1)
            rows.append(dict(
                style=s, version=v, n=int(sub.sum()),
                target_prob_mean=float(np.mean(p)),
                target_prob_median=float(np.median(p)),
                entropy_mean=float(np.mean(ent)),
                entropy_norm=float(np.mean(ent) / np.log(len(main))),
                pred_match_rate=float(np.mean(pred[sub] == idx)),
                cv_macro_f1=float(cv_df["macro_f1"].mean()),
                cv_accuracy=float(cv_df["accuracy"].mean()),
            ))
    return pd.DataFrame(rows), cv_df, pd.DataFrame({"class": le.classes_})


# ---------------------------------------------------------------- 感官打分
def fit_sensory_scorer(inp: dict) -> dict:
    """在 Q3 训练折上拟合 PLS2 感官打分器。"""
    chem, sens = inp["chem"], inp["sens"]
    split = inp["split"]
    dims = inp["dims"]["dimension"].tolist()
    train = split.loc[split["split"] == "train", "beer"]
    chem_tr = chem.loc[chem["beer"].isin(train)].copy()
    sens_tr = sens.loc[sens["beer"].isin(train)].copy()
    X = qm.build_features(chem_tr)[0]
    Y = sens_tr.set_index("beer").loc[X.index, dims].astype(float)
    pre = qm.Preprocessor().fit(X)
    from sklearn.cross_decomposition import PLSRegression
    model = PLSRegression(n_components=10, scale=False).fit(pre.transform(X), Y)
    return dict(pre=pre, model=model, columns=X.columns.tolist(),
                dims=dims, train=list(train))


def score_synthetic(inp: dict, scorer: dict) -> pd.DataFrame:
    syn = inp["syn"].copy()
    syn["beer"] = np.arange(len(syn))
    syn["beer_id"] = np.arange(len(syn))
    syn["tasting_category_fine"] = syn["style"]
    X = qm.build_features(syn)[0]
    pred = scorer["model"].predict(scorer["pre"].transform(X[scorer["columns"]]))
    out = syn[["sample_id", "style", "version"]].copy()
    out[scorer["dims"]] = pred
    return out


def scorer_metrics(inp: dict, scorer: dict) -> pd.DataFrame:
    """在留出真实样本上检查打分器，不影响合成谱生成。"""
    chem, sens = inp["chem"], inp["sens"]
    split = inp["split"]
    hold = split.loc[split["split"] == "holdout", "beer"]
    chem_h = chem.loc[chem["beer"].isin(hold)]
    X = qm.build_features(chem_h)[0]
    pred = scorer["model"].predict(scorer["pre"].transform(X[scorer["columns"]]))
    Y = sens.set_index("beer").loc[X.index, scorer["dims"]].astype(float)
    rows = []
    for j, d in enumerate(scorer["dims"]):
        y = Y[d].to_numpy()
        p = pred[:, j]
        rho = spearmanr(y, p).statistic
        r2 = 1 - np.sum((y - p) ** 2) / np.sum((y - y.mean()) ** 2)
        rows.append(dict(dimension=d, r2=float(r2), spearman=float(rho),
                         mae=float(np.mean(np.abs(y - p)))))
    return pd.DataFrame(rows)


def sensory_validation(inp: dict, scores: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """真实 vs 合成的 50 维连续感官画像。"""
    sens = inp["sens"]
    split, styles = inp["split"], inp["styles"]
    dims = inp["dims"]["dimension"].tolist()
    rows, profile, summary = [], [], []
    for _, r in styles.iterrows():
        s = r["style"]
        if r["role"] == "main":
            beers = split.loc[(split["style"] == s) & (split["split"] == "holdout"), "beer"]
            scope = "holdout"
        else:
            beers = split.loc[split["style"] == s, "beer"]
            scope = "all"
        real = sens.set_index("beer").loc[beers, dims].astype(float)
        for v in ["compliant", "fidelity"]:
            sg = scores[(scores["style"] == s) & (scores["version"] == v)]
            for d in dims:
                a = real[d].to_numpy()
                b = sg[d].to_numpy()
                profile.append(dict(style=s, version=v, dimension=d, real_scope=scope,
                                    n_real=len(a), n_synth=len(b),
                                    real_mean=float(np.mean(a)), synth_mean=float(np.mean(b))))
                rows.append(dict(style=s, version=v, dimension=d, real_scope=scope,
                                 n_real=len(a), n_synth=len(b),
                                 real_mean=float(np.mean(a)), synth_mean=float(np.mean(b)),
                                 abs_diff=float(abs(np.mean(a) - np.mean(b))),
                                 wasserstein=float(wasserstein_distance(a, b))))
            sub = pd.DataFrame([x for x in rows if x["style"] == s and x["version"] == v])
            top = sub.sort_values("abs_diff", ascending=False).head(3)["dimension"].tolist()
            summary.append(dict(style=s, version=v, real_scope=scope,
                                mean_abs_diff=float(sub["abs_diff"].mean()),
                                max_abs_diff=float(sub["abs_diff"].max()),
                                top_dims="|".join(top)))
    return pd.DataFrame(rows), pd.DataFrame(profile), pd.DataFrame(summary)


def export(inp: dict, fidelity: pd.DataFrame, holdout: pd.DataFrame,
           clf: pd.DataFrame, cv: pd.DataFrame, scores: pd.DataFrame,
           smetrics: pd.DataFrame, svalid: pd.DataFrame,
           sprofile: pd.DataFrame, ssummary: pd.DataFrame) -> None:
    files = {
        "fidelity_metrics.csv": fidelity,
        "holdout_metrics.csv": holdout,
        "style_classifier_metrics.csv": clf,
        "classifier_cv.csv": cv,
        "sensory_scores_synthetic.csv": scores,
        "sensory_validation.csv": svalid,
        "sensory_profile.csv": sprofile,
        "sensory_summary.csv": ssummary,
        "scorer_metrics.csv": smetrics,
    }
    for name, df in files.items():
        df.to_csv(qc.Q3DAT / name, index=False, encoding="utf-8-sig")
    table_map = {
        "t11_fidelity_metrics.csv": fidelity,
        "t12_holdout_metrics.csv": holdout,
        "t13_style_classifier_metrics.csv": clf,
        "t14_sensory_validation.csv": svalid,
        "t15_sensory_scores_synthetic.csv": scores,
        "t16_sensory_profile.csv": sprofile,
        "t17_sensory_summary.csv": ssummary,
        "t18_scorer_metrics.csv": smetrics,
    }
    for name, df in table_map.items():
        df.to_csv(qc.TAB / name, index=False, encoding="utf-8-sig")

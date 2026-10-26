# -*- coding: utf-8 -*-
"""Q3 第四步：Pils/Lager → Tripel 跨风格迁移。

主方案：潜空间均值平移 + 保留源 PCA 残差 + 风险约束。
对照：白化-重着色仿射映射。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier

import q3_common as qc
import q3_generator as qg
import q3_metrics as qm

sys.path.insert(0, str(qc.ROOT / "src" / "q1"))
import q1_model as q1m

SOURCE = "Pils/Lager"
TARGET = "Tripel"
KEY_DIMS = ["alcohol", "body", "bitternes", "A_esters_all", "A_hops_all"]


def load_inputs() -> dict:
    inp = qg.load_inputs()
    inp["sens"] = pd.read_csv(qc.Q1DAT / "sensory_std.csv")
    inp["dims"] = pd.read_csv(qc.Q1DAT / "sensory_dimensions.csv")
    source = inp["chem"].loc[inp["chem"]["tasting_category_fine"] == SOURCE].copy()
    target_train = inp["chem"].merge(
        inp["split"][["beer", "split"]].rename(columns={"split": "part"}),
        on="beer", how="left")
    target_train = target_train.loc[
        (target_train["tasting_category_fine"] == TARGET) &
        (target_train["part"] == "train")]
    return dict(inp=inp, source=source, target_train=target_train,
                features=inp["features"], source_style=SOURCE, target_style=TARGET)


def _chol(cov: np.ndarray) -> np.ndarray:
    cov = (cov + cov.T) / 2
    return np.linalg.cholesky(cov + 1e-8 * np.eye(cov.shape[0]))


def transfer_scores(S_src: pd.DataFrame, mu_s, cov_s, mu_t, cov_t,
                    method: str) -> pd.DataFrame:
    """把源样本的 PCA 得分迁到目标风格；返回同索引得分。"""
    S = S_src.to_numpy(dtype=float)
    if method == "mean_shift":
        out = S + (mu_t - mu_s)
    elif method == "affine":
        Ls, Lt = _chol(cov_s), _chol(cov_t)
        # z = Ls^{-1}(s - mu_s); out = mu_t + Lt z
        z = np.linalg.solve(Ls, (S - mu_s).T)
        out = mu_t[:, None] + Lt @ z
        out = out.T
    else:
        raise ValueError(method)
    return pd.DataFrame(out, index=S_src.index, columns=S_src.columns)


def apply_constraints(raw: pd.DataFrame, source: pd.DataFrame,
                      target_train: pd.DataFrame, groups: pd.DataFrame,
                      cons: pd.DataFrame, risk_mode: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """逐样本迁移约束；返回合规谱与逐条审计。"""
    g = groups.set_index("feature")
    c = cons.set_index("feature")
    out = raw.copy()
    audits = []
    for beer in raw.index:
        src = source.loc[beer]
        row = raw.loc[beer]
        for f in raw.columns:
            is_def = bool(g.loc[f, "is_defect"])
            if is_def:
                thr = float(c.loc[f, "log10_threshold_median"])
                s = float(src[f])
                if np.isfinite(thr):
                    cap = max(thr, s) if risk_mode == "neutral" else min(thr, s)
                else:
                    cap = s
                lo = float(target_train[f].quantile(0.01))
                lo = min(lo, cap)
                value = float(np.clip(row[f], lo, cap))
                out.loc[beer, f] = value
                risk_before = (s > thr) if np.isfinite(thr) else np.nan
                risk_after = (value > thr) if np.isfinite(thr) else np.nan
                audits.append(dict(
                    source_beer=beer, feature=f, risk_mode=risk_mode,
                    source_value=s, threshold_log10=thr, cap=cap,
                    migrated_value=value,
                    risk_before=risk_before, risk_after=risk_after,
                    risk_increase=bool(risk_after and not risk_before)
                    if np.isfinite(thr) else np.nan,
                    concentration_increase=float(value - s),
                ))
            else:
                lo = float(target_train[f].quantile(0.01))
                hi = float(target_train[f].quantile(0.99))
                lo = min(lo, hi)
                out.loc[beer, f] = float(np.clip(row[f], lo, hi))
    return out, pd.DataFrame(audits)


def fit_classifier(inp: dict):
    """真实训练数据上的 16 风格分类器。"""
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


def _predict_target(raw: pd.DataFrame, clf, le, med, features: list) -> np.ndarray:
    X = raw[features].astype(float).fillna(med)
    p = clf.predict_proba(X)
    idx = int(np.where(le.classes_ == TARGET)[0][0])
    return p[:, idx]


def _mahalanobis(S: pd.DataFrame, mu: np.ndarray, cov: np.ndarray) -> np.ndarray:
    inv = np.linalg.pinv(cov)
    d = S.to_numpy() - mu
    return np.sqrt(np.einsum("ij,jk,ik->i", d, inv, d))


def _score_raw(df: pd.DataFrame, scorer, style_label: str) -> pd.DataFrame:
    d = df.copy()
    d["beer"] = np.arange(len(d))
    d["beer_id"] = np.arange(len(d))
    d["tasting_category_fine"] = style_label
    X = q1m.build_features(d)[0]
    pred = scorer["model"].predict(scorer["pre"].transform(X[scorer["columns"]]))
    return pd.DataFrame(pred, index=df.index, columns=scorer["dims"])


def build_migration(inp: dict) -> dict:
    base = inp["inp"]
    chem, split = base["chem"], base["split"]
    styles, features = base["styles"], inp["features"]
    groups, cons = base["groups"], base["cons"]
    source, target_train = inp["source"], inp["target_train"]

    copula = qg.fit_copula(chem, features, split, k=int(base["setup"]["pca_k_main"]))
    _, params = qg.style_parameters(copula, split, styles)
    p_s, p_t = params[SOURCE], params[TARGET]

    S_src, R_src = qg.encode_samples(source.set_index("beer"), copula)
    S_src.index = source["beer"].to_numpy()
    R_src.index = source["beer"].to_numpy()

    clf, le, med = fit_classifier(base)
    scorer = qm.fit_sensory_scorer(base)
    source_raw = source.set_index("beer")[features].astype(float).fillna(copula["median"])
    sensory_before = _score_raw(source_raw, scorer, SOURCE)
    target_hist = target_train[features].astype(float).fillna(copula["median"])

    pair_rows, def_rows, clf_rows, sen_rows, metric_rows = [], [], [], [], []
    for method in ["mean_shift", "affine"]:
        S_mig = transfer_scores(S_src, p_s["mean"], p_s["cov"],
                                p_t["mean"], p_t["cov"], method)
        raw_mig = qg.inverse_with_residual(S_mig, R_src, copula)
        prob_before = _predict_target(source_raw, clf, le, med, features)
        for risk in ["neutral", "strict"]:
            final, audit = apply_constraints(raw_mig, source_raw, target_hist,
                                             groups, cons, risk)
            prob_after = _predict_target(final, clf, le, med, features)
            sensory_after = _score_raw(final, scorer, TARGET)
            db = _mahalanobis(S_src, p_t["mean"], p_t["cov"])
            da = _mahalanobis(S_mig, p_t["mean"], p_t["cov"])

            for beer in final.index:
                row = dict(source_beer=int(beer), method=method, risk_mode=risk)
                row.update(final.loc[beer].to_dict())
                pair_rows.append(row)
                def_rows.extend(
                    {**x, "method": method}
                    for x in audit.loc[audit.source_beer == beer].to_dict("records"))
                clf_rows.append(dict(
                    source_beer=int(beer), method=method, risk_mode=risk,
                    target_prob_before=float(prob_before[source_raw.index.get_loc(beer)]),
                    target_prob_after=float(prob_after[source_raw.index.get_loc(beer)]),
                ))
                for d in scorer["dims"]:
                    sen_rows.append(dict(
                        source_beer=int(beer), method=method, risk_mode=risk,
                        dimension=d,
                        before_z=float(sensory_before.loc[beer, d]),
                        after_z=float(sensory_after.loc[beer, d]),
                    ))

            df = pd.DataFrame([x for x in def_rows
                               if x["method"] == method and x["risk_mode"] == risk])
            risk_inc = int(df["risk_increase"].fillna(False).sum())
            conc_inc = int((df["concentration_increase"] > 1e-9).sum())
            se = pd.DataFrame([x for x in sen_rows
                               if x["method"] == method and x["risk_mode"] == risk])
            key = {f"d_{d}": float((se.loc[se.dimension == d, "after_z"] -
                                    se.loc[se.dimension == d, "before_z"]).mean())
                   for d in KEY_DIMS if d in se.dimension.unique()}
            metric_rows.append(dict(
                method=method, risk_mode=risk, n=len(final),
                target_prob_before=float(prob_before.mean()),
                target_prob_after=float(prob_after.mean()),
                target_prob_delta=float(prob_after.mean() - prob_before.mean()),
                mahalanobis_before=float(db.mean()),
                mahalanobis_after=float(da.mean()),
                risk_increase_count=risk_inc,
                concentration_increase_count=conc_inc,
                sensory_mean_abs_change=float(
                    np.mean(np.abs(se.after_z - se.before_z))),
                **key,
            ))
    return dict(copula=copula, params=params,
                pairs=pd.DataFrame(pair_rows),
                defect=pd.DataFrame(def_rows),
                classifier=pd.DataFrame(clf_rows),
                sensory=pd.DataFrame(sen_rows),
                metrics=pd.DataFrame(metric_rows),
                source=source, source_raw=source_raw)


def export(out: dict) -> None:
    files = {
        "migration_pairs.csv": out["pairs"],
        "migration_defect.csv": out["defect"],
        "migration_classifier.csv": out["classifier"],
        "migration_sensory.csv": out["sensory"],
        "migration_metrics.csv": out["metrics"],
    }
    for name, df in files.items():
        df.to_csv(qc.Q3DAT / name, index=False, encoding="utf-8-sig")
    table_map = {
        "t19_migration_pairs.csv": out["pairs"],
        "t20_migration_defect.csv": out["defect"],
        "t21_migration_classifier.csv": out["classifier"],
        "t22_migration_sensory.csv": out["sensory"],
        "t23_migration_metrics.csv": out["metrics"],
    }
    for name, df in table_map.items():
        df.to_csv(qc.TAB / name, index=False, encoding="utf-8-sig")

# -*- coding: utf-8 -*-
"""Q3 第二步：风格条件 Copula + PCA 生成与约束投影。

模型
----
- 训练折内中位数插补；
- 每个特征做经验 CDF → 正态分数；
- 对正态分数做标准化 + PCA(k=20)；
- 每个风格在 PCA 空间估计条件均值/协方差：
  - 均值向全局均值收缩；
  - 协方差用 Ledoit-Wolf；小风格退化为全局协方差；
- 独立残差正态补回；
- 逆映射回 231 维 log10；
- `fidelity` / `compliant` 两版约束。
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.covariance import LedoitWolf
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

import q3_common as qc


def load_inputs() -> dict:
    """读取第一步产物与 Q1 化学矩阵。"""
    setup = json.loads((qc.Q3DAT / "q3_setup.json").read_text(encoding="utf-8"))
    chem = pd.read_csv(qc.Q1DAT / "chemistry_log10.csv")
    styles = pd.read_csv(qc.Q3DAT / "style_summary.csv")
    split = pd.read_csv(qc.Q3DAT / "style_split.csv")
    groups = pd.read_csv(qc.Q3DAT / "feature_groups.csv")
    cons = pd.read_csv(qc.Q3DAT / "defect_constraints.csv")
    base = pd.read_csv(qc.Q3DAT / "defect_style_baseline.csv")
    return dict(setup=setup, chem=chem, styles=styles, split=split,
                groups=groups, cons=cons, base=base,
                features=groups["feature"].tolist())


def _normal_scores(x: np.ndarray) -> np.ndarray:
    """经验 CDF → 正态分数，ties 用平均秩。"""
    s = pd.Series(x)
    r = s.rank(method="average").to_numpy()
    u = (r - 0.5) / len(s)
    return norm.ppf(np.clip(u, 1e-8, 1 - 1e-8))


def fit_copula(chem: pd.DataFrame, features: list, split: pd.DataFrame,
               k: int = 20, seed: int = 42) -> dict:
    """在训练样本上拟合边缘、标准化、PCA 和残差方差。"""
    tr = chem.merge(split[["beer", "split"]].rename(columns={"split": "part"}),
                    on="beer", how="left", validate="one_to_one")
    tr = tr.loc[tr["part"] == "train"].reset_index(drop=True)
    X = tr[features].astype(float)
    median = X.median()
    X = X.fillna(median)

    n = len(X)
    Z = np.zeros_like(X.to_numpy(dtype=float))
    marginals = {}
    for j, f in enumerate(features):
        vals = np.sort(X[f].to_numpy(dtype=float))
        probs = (np.arange(n) + 0.5) / n
        marginals[f] = (vals, probs)
        Z[:, j] = _normal_scores(X[f].to_numpy(dtype=float))

    scaler = StandardScaler().fit(Z)
    Zs = scaler.transform(Z)
    pca = PCA(n_components=k, random_state=seed).fit(Zs)
    S = pca.transform(Zs)
    S_df = pd.DataFrame(S, index=tr["beer"].to_numpy(),
                        columns=[f"PC{i}" for i in range(1, k + 1)])
    resid = Zs - pca.inverse_transform(S)
    psi = np.clip(np.var(resid, axis=0, ddof=1), 1e-6, None)

    return dict(median=median, marginals=marginals, scaler=scaler, pca=pca,
                S=S_df, psi=psi, train=tr, X=X, n_train=n)


def style_parameters(copula: dict, split: pd.DataFrame, styles: pd.DataFrame,
                     kappa: float = 10.0, min_lw_n: int = 10) -> tuple[pd.DataFrame, dict]:
    """每个风格的条件均值/协方差；返回参数汇总与采样参数字典。"""
    S = copula["S"]
    beer2style = split.set_index("beer")["style"]
    global_mean = S.mean(axis=0).to_numpy()
    global_cov = np.cov(S.to_numpy(), rowvar=False, ddof=1)
    global_cov = (global_cov + global_cov.T) / 2 + 1e-8 * np.eye(S.shape[1])

    rows, params = [], {}
    for _, r in styles.iterrows():
        style = r["style"]
        beers = split.loc[(split["style"] == style) & (split["split"] == "train"), "beer"]
        n = len(beers)
        s = S.loc[beers].to_numpy()
        mean_hat = s.mean(axis=0)
        lam = n / (n + kappa)
        mean = lam * mean_hat + (1 - lam) * global_mean
        if n >= min_lw_n:
            cov = LedoitWolf().fit(s).covariance_
            method = "ledoit_wolf"
        else:
            cov = global_cov.copy()
            method = "global"
        cov = (cov + cov.T) / 2 + 1e-8 * np.eye(cov.shape[0])
        params[style] = dict(mean=mean, cov=cov, n=n, method=method,
                             lambda_=lam, style=style)
        rows.append(dict(
            style=style, role=r["role"], n_fit=n,
            n_samples_total=int(r["n"]), n_holdout=int(r["n_holdout"]),
            mean_lambda=lam, cov_method=method, k=S.shape[1],
            mean_shift_norm=float(np.linalg.norm(mean - global_mean)),
            cov_trace=float(np.trace(cov)),
            global_cov_trace=float(np.trace(global_cov)),
            global_mean_norm=float(np.linalg.norm(global_mean)),
        ))
    return pd.DataFrame(rows), params


def _constraint_spec(train_style: pd.DataFrame, groups: pd.DataFrame,
                     cons: pd.DataFrame, mode: str) -> pd.DataFrame:
    """构造每个特征的 [lo, cap]；compliant 对缺陷额外压阈值。"""
    g = groups.set_index("feature")
    c = cons.set_index("feature")
    rows = []
    for f in groups["feature"]:
        x = train_style[f].astype(float)
        lo = float(x.quantile(0.01))
        hi = float(x.quantile(0.99))
        p95 = float(x.quantile(0.95))
        is_def = bool(g.loc[f, "is_defect"])
        thr = np.nan
        if is_def:
            row = c.loc[f]
            thr = float(row["log10_threshold_median"])
            if mode == "compliant":
                cap = float(min(p95, thr)) if np.isfinite(thr) else p95
            else:
                cap = hi
        else:
            cap = hi
        # 阈值可能低于 1% 分位；保证上下界不交叉
        lo = min(lo, cap)
        rows.append(dict(feature=f, group=g.loc[f, "group"], is_defect=is_def,
                         lo=lo, hi=hi, p95=p95, threshold=thr, cap=cap, mode=mode))
    return pd.DataFrame(rows)


def encode_samples(X_new: pd.DataFrame, copula: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """把真实样本编码到 PCA 得分空间，并保留源残差。

    X_new: 行=样本，列=231 个特征；索引保留 beer。
    """
    feats = list(copula["median"].index)
    X = X_new[feats].astype(float).fillna(copula["median"])
    n = len(X)
    U = np.zeros((n, len(feats)))
    for j, f in enumerate(feats):
        vals, probs = copula["marginals"][f]
        U[:, j] = np.interp(X[f].to_numpy(dtype=float), vals, probs)
    Z = norm.ppf(np.clip(U, 1e-8, 1 - 1e-8))
    Zs = copula["scaler"].transform(Z)
    S = copula["pca"].transform(Zs)
    R = Zs - copula["pca"].inverse_transform(S)
    cols = [f"PC{i}" for i in range(1, S.shape[1] + 1)]
    return (pd.DataFrame(S, index=X.index, columns=cols),
            pd.DataFrame(R, index=X.index, columns=feats))


def inverse_with_residual(scores: pd.DataFrame, residual: pd.DataFrame,
                          copula: dict) -> pd.DataFrame:
    """用给定的源残差回映射到 log10 原始空间。"""
    S = scores.to_numpy(dtype=float)
    Zs = copula["pca"].inverse_transform(S) + residual.to_numpy(dtype=float)
    Z = copula["scaler"].inverse_transform(Zs)
    U = norm.cdf(Z)
    feats = list(copula["median"].index)
    out = np.zeros_like(U)
    for j, f in enumerate(feats):
        vals, probs = copula["marginals"][f]
        out[:, j] = np.interp(np.clip(U[:, j], probs[0], probs[-1]), probs, vals)
    return pd.DataFrame(out, index=scores.index, columns=feats)


def _inverse(scores: np.ndarray, copula: dict, rng: np.random.Generator) -> pd.DataFrame:
    """PCA 得分 → 独立残差 → 正态分数 → 经验逆 CDF → log10。"""
    k = scores.shape[1]
    Zs = copula["pca"].inverse_transform(scores)
    Zs = Zs + rng.normal(0, np.sqrt(copula["psi"]), size=Zs.shape)
    Z = copula["scaler"].inverse_transform(Zs)
    U = norm.cdf(Z)
    out = np.zeros_like(U)
    for j, f in enumerate(copula["median"].index):
        vals, probs = copula["marginals"][f]
        out[:, j] = np.interp(np.clip(U[:, j], probs[0], probs[-1]), probs, vals)
    return pd.DataFrame(out, columns=list(copula["median"].index))


def _apply(df: pd.DataFrame, spec: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for r in spec.itertuples():
        out[r.feature] = out[r.feature].clip(r.lo, r.cap)
    return out


def _audit(raw: pd.DataFrame, final: pd.DataFrame, spec: pd.DataFrame,
           style: str, version: str) -> list[dict]:
    rows = []
    for r in spec.itertuples():
        if not r.is_defect:
            continue
        thr = r.threshold
        rows.append(dict(
            style=style, version=version, feature=r.feature,
            cap=r.cap, p95=r.p95, lo=r.lo, threshold=thr,
            raw_max=float(raw[r.feature].max()),
            final_max=float(final[r.feature].max()),
            n_raw_over=int((raw[r.feature] > r.cap).sum()),
            n_final_over=int((final[r.feature] > r.cap).sum()),
            raw_over_threshold=int((raw[r.feature] > thr).sum()) if np.isfinite(thr) else np.nan,
            final_over_threshold=int((final[r.feature] > thr).sum()) if np.isfinite(thr) else np.nan,
            mean_shift=float(final[r.feature].mean() - raw[r.feature].mean()),
        ))
    return rows


def _aggregate_audit(raw: pd.DataFrame, final: pd.DataFrame,
                     train_style: pd.DataFrame, style: str, version: str) -> list[dict]:
    rows = []
    for f in ["esters_sum", "aroma_hops_sum", "acids_sum", "sulfur_sum"]:
        if f not in raw.columns:
            continue
        rows.append(dict(
            style=style, version=version, aggregate=f,
            real_mean=float(train_style[f].mean()),
            real_p95=float(train_style[f].quantile(0.95)),
            raw_mean=float(raw[f].mean()),
            final_mean=float(final[f].mean()),
            final_p95=float(final[f].quantile(0.95)),
            mean_diff=float(final[f].mean() - train_style[f].mean()),
        ))
    return rows


def generate_all(inputs: dict, n_per_style: int = 200, seed: int = 42,
                 versions=("compliant", "fidelity")) -> dict:
    """生成所有风格；返回合成谱、参数、约束审计、汇总列审计。"""
    setup = inputs["setup"]
    chem, styles, split = inputs["chem"], inputs["styles"], inputs["split"]
    groups, cons = inputs["groups"], inputs["cons"]
    features = inputs["features"]
    k = int(setup["pca_k_main"])
    rng = np.random.default_rng(seed)

    copula = fit_copula(chem, features, split, k=k, seed=seed)
    gp, params = style_parameters(copula, split, styles)

    profiles, audits, aggs = [], [], []
    for _, r in styles.iterrows():
        style = r["style"]
        beers = split.loc[(split["style"] == style) & (split["split"] == "train"), "beer"]
        train_style = chem.loc[chem["beer"].isin(beers), features]
        p = params[style]
        for version in versions:
            spec = _constraint_spec(train_style, groups, cons, version)
            scores = rng.multivariate_normal(p["mean"], p["cov"], size=n_per_style,
                                             check_valid="ignore")
            raw = _inverse(scores, copula, rng)
            final = _apply(raw, spec)
            sid = [f"{style.replace(' ', '_')}_{version[:3]}_{i:03d}"
                   for i in range(n_per_style)]
            block = final.copy()
            block.insert(0, "sample_id", sid)
            block.insert(1, "style", style)
            block.insert(2, "version", version)
            profiles.append(block)
            audits.extend(_audit(raw, final, spec, style, version))
            aggs.extend(_aggregate_audit(raw, final, train_style, style, version))

    synth = pd.concat(profiles, ignore_index=True)
    audit_df = pd.DataFrame(audits)
    agg_df = pd.DataFrame(aggs)
    gp["n_synthetic"] = n_per_style
    gp["versions"] = "|".join(versions)
    return dict(synthetic=synth, generator_params=gp, constraint_audit=audit_df,
                aggregate_audit=agg_df, copula=copula, params=params)


def export(inputs: dict, out: dict, n_per_style: int = 200) -> None:
    """写 data/processed/q3 与 output/q3/table。"""
    synth = out["synthetic"]
    gp = out["generator_params"]
    audit = out["constraint_audit"]
    agg = out["aggregate_audit"]
    cop = out["copula"]

    synth.to_csv(qc.Q3DAT / "synthetic_profiles.csv", index=False, encoding="utf-8-sig")
    gp.to_csv(qc.Q3DAT / "generator_params.csv", index=False, encoding="utf-8-sig")
    audit.to_csv(qc.Q3DAT / "constraint_audit.csv", index=False, encoding="utf-8-sig")
    agg.to_csv(qc.Q3DAT / "aggregate_audit.csv", index=False, encoding="utf-8-sig")

    imp = pd.DataFrame({
        "feature": list(cop["median"].index),
        "median_train": cop["median"].to_numpy(),
        "p01_train": [float(np.quantile(cop["marginals"][f][0], 0.01))
                      for f in cop["median"].index],
        "p99_train": [float(np.quantile(cop["marginals"][f][0], 0.99))
                      for f in cop["median"].index],
    })
    imp.to_csv(qc.Q3DAT / "train_imputation.csv", index=False, encoding="utf-8-sig")

    means = pd.DataFrame([p["mean"] for p in out["params"].values()],
                         index=list(out["params"].keys()),
                         columns=[f"PC{i}" for i in range(1, out["params"][list(out["params"])[0]]["mean"].size + 1)])
    means.index.name = "style"
    means.reset_index().to_csv(qc.Q3DAT / "style_means_pca.csv", index=False,
                               encoding="utf-8-sig")

    table_map = {
        "t07_generator_params.csv": gp,
        "t08_synthetic_profiles.csv": synth,
        "t09_constraint_audit.csv": audit,
        "t10_aggregate_audit.csv": agg,
    }
    for name, df in table_map.items():
        df.to_csv(qc.TAB / name, index=False, encoding="utf-8-sig")


def summarize(out: dict) -> str:
    gp = out["generator_params"]
    audit = out["constraint_audit"]
    synth = out["synthetic"]
    return f"""# Q3 第二步：风格条件生成与约束投影

生成脚本：`src/q3/02_generate.ipynb`

## 文件

| 文件 | 行×列 | 说明 |
|---|---|---|
| `synthetic_profiles.csv` | {synth.shape[0]}×{synth.shape[1]} | 22 风格 × 200 条 × 2 版本；231 列 log10 谱 |
| `generator_params.csv` | {gp.shape[0]}×{gp.shape[1]} | 每风格训练样本数、均值收缩、协方差方法、PCA 维度 |
| `constraint_audit.csv` | {audit.shape[0]}×{audit.shape[1]} | 逐风格/版本/缺陷的 cap、超阈数、位移 |
| `aggregate_audit.csv` | {out['aggregate_audit'].shape[0]}×{out['aggregate_audit'].shape[1]} | 4 个汇总列的生成均值/95% 与真实风格对比 |
| `train_imputation.csv` | 231×4 | 训练折中位数与 1/99% 分位 |
| `style_means_pca.csv` | 22×21 | 每风格在 PCA 空间的收缩均值 |

## 关键数字

- 合成谱：{synth['style'].nunique()} 风格 × {synth['version'].nunique()} 版本 × 200 条 = {len(synth)} 行。
- 主方案 `compliant`：缺陷 `n_final_over=0`；`fidelity` 为对照。
- 协方差方法：Ledoit-Wolf 用于 n≥10 的风格，其余退化为全局协方差。
- 均值收缩：κ=10，`λ=n/(n+κ)`。
- PCA k={out['copula']['pca'].n_components_}，训练样本 {out['copula']['n_train']}。
- 残差：逐特征方差补回；独立残差是小样本近似。

## 口径

- 训练折：主风格 70% train；小风格全部 `train`，后续留一评价。
- 约束：`compliant` 缺陷 ≤ min(风格 p95, log10 阈值)；`fidelity` 只截断风格 1%–99%。
- t2n 无阈值，`compliant` 用风格 p95 作上限。
- 4 个汇总列不做硬加总；只输出与真实风格均值的差异。
"""

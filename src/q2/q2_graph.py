# -*- coding: utf-8 -*-
"""Q2 共表达图核心函数。

输入
----
- ``data/raw/1.csv``：250×231，化合物/理化特征；
- ``data/raw/2.csv``：231×231 相关矩阵（实测为 Spearman，题面写 Pearson）；
- ``data/raw/4.csv``：50 个感官维度；
- ``data/raw/8.xlsx``：Sensory thresholds，提供化学名、来源、阈值；
- ``data/processed/q1/chemistry_log10.csv``、``sensory_std.csv``：
  Q1 预处理产物，用于模块特征值（eigengene）。

约定
----
- 2.csv 中的 4 个 ``Total ...`` 节点是汇总指标，不是化合物；建图和
  Top-3 提名都排除，只在节点表里保留并标记。
- 主分析用 kNN 共表达图（k=8）：每个节点连到正相关最强的 8 个邻居，
  再对称化。固定阈值图（平均度≈6）会产生大量孤立节点，只作为审计对照。
- 模块检测只用正相关边；中心性用同一张 kNN 加权图。
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.decomposition import PCA

ID = ["beer", "beer_id", "tasting_category_fine"]

AGGREGATES = {
    "Total ester compounds": "esters_sum",
    "Total hop aroma compounds": "aroma_hops_sum",
    "Total acids": "acids_sum",
    "Total sulfur compounds": "sulfur_sum",
}

# 明确按“理化指标”处理的列；其余非汇总列按“化合物”处理
PHYSICO = {
    "color.EBC.", "pH", "bitterness", "GFS", "ethanol..v.v.", "CO2.PSI.",
    "unfermentables", "kcalperc", "protein.g.L.", "iron", "betaglucan.mg.L.",
}

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
Q1DAT = PROC / "q1"
Q2DAT = PROC / "q2"
Q2 = ROOT / "output" / "q2"
TAB = Q2 / "table"
FIG = Q2 / "figure"

for _d in (Q2DAT, TAB, FIG):
    _d.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------- 名称与分类
def norm_name(s: str) -> str:
    """把希腊字母、上下标、标点统一掉，便于 2.csv/6.csv 与 1.csv 对齐。"""
    s = str(s).strip()
    s = (s.replace("α", "alpha").replace("β", "beta")
           .replace("γ", "gamma").replace("δ", "delta")
           .replace("Î±", "alpha").replace("Î²", "beta")
           .replace("_x000D_", "").replace("_x000d_", ""))
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def chemical_class(name: str) -> str:
    """按名称做粗略化学分类；只用于模块注释，不参与统计。"""
    s = str(name).lower()
    if any(k in s for k in ["sulfur", "sulfide", "thiol", "mesh", "dms",
                            "cs2", "h2s", "so2"]):
        return "sulfur"
    if any(k in s for k in ["phenol", "guaiacol", "cresol", "eugenol",
                            "vanillin", "isoeugenol", "hydroxytoluene"]):
        return "phenol"
    if "pyrazine" in s:
        return "pyrazine"
    if "lactone" in s:
        return "lactone"
    if "acid" in s:
        return "acid"
    if any(k in s for k in [
            "acetate", "butyrate", "butanoate", "hexanoate", "octanoate",
            "decanoate", "propionate", "lactate", "formate", "benzoate",
            "cinnamate", "salicylate", "farnesoate", "pentanoate",
            "isobutyrate", "tiglate", "furoate", "succinate", "caprylate",
            "propanoate", "isovalerate", "decenoate", "tetradecanoate",
            "pentadecanoate", "hexadecanoate", "octadecanoate",
            "methylbutyrate", "enoate", "isobutanoate", "geranate",
            "nicotinate", "anisate", "laurate", "acrylate"]):
        return "ester"
    if any(k in s for k in [
            "pinene", "limonene", "terpinene", "terpinolene", "ocimene",
            "caryophyll", "humulene", "farnesene", "valencene", "germacrene",
            "myrcene", "phellandrene", "carene", "calacorene", "cadinene",
            "amorphene", "muurolene", "cubebene", "elemene", "bisabolene",
            "cymenene", "aromadendrene", "cadalene", "ambroxide", "geosmin"]):
        return "terpene"
    if s.endswith("ol") or any(k in s for k in [
            "linalool", "geraniol", "nerol", "terpineol", "nerolidol",
            "eudesmol", "muurolol", "cadinol", "alcohol", "butanol",
            "propanol", "pentanol", "isobutanol", "manool"]):
        return "alcohol"
    if s.endswith("al") or "aldehyde" in s or "furfural" in s or "nonanal" in s:
        return "aldehyde"
    if s.endswith("one") or any(k in s for k in [
            "ionone", "damascenone", "acetophenone", "diacetyl", "camphor"]):
        return "ketone"
    return "other"


def load_inputs() -> dict:
    """读取 Q2 图分析所需的全部输入。"""
    chem = pd.read_csv(RAW / "1.csv")
    c2 = pd.read_csv(RAW / "2.csv", index_col=0)
    sens = pd.read_csv(Q1DAT / "sensory_std.csv")
    dims = pd.read_csv(Q1DAT / "sensory_dimensions.csv")
    chem_log = pd.read_csv(Q1DAT / "chemistry_log10.csv")
    thr = pd.read_excel(RAW / "8.xlsx", sheet_name="Sensory thresholds")
    return dict(chem=chem, c2=c2, sens=sens, dims=dims,
                chem_log=chem_log, thr=thr)


def name_lookup(chem: pd.DataFrame, thr: pd.DataFrame):
    """返回 (名称→1.csv 特征, 归一化 1.csv 特征→特征) 两个映射。"""
    feat = [c for c in chem.columns if c not in ID]
    feat_by_norm = {norm_name(f): f for f in feat}
    name_map = {}
    for _, row in thr.iterrows():
        target = str(row["field_name_R"]).strip()
        if target not in feat:
            continue
        for col in ["chemical_name", "chemical_name_short",
                    "field_name_python", "field_name_R"]:
            v = row.get(col)
            if pd.notna(v):
                name_map.setdefault(norm_name(v), target)
    return name_map, feat_by_norm


def resolve_feature(name, name_map: dict, feat_by_norm: dict):
    """把任意化学名（2.csv/6.csv/8.xlsx）解析成 1.csv 特征名。"""
    return name_map.get(norm_name(name)) or feat_by_norm.get(norm_name(name))


def build_node_table(c2: pd.DataFrame, chem: pd.DataFrame,
                     thr: pd.DataFrame) -> pd.DataFrame:
    """把 2.csv 的 231 个节点映射到 1.csv 特征，并补上化学元数据。"""
    feat = [c for c in chem.columns if c not in ID]
    name_map, feat_by_norm = name_lookup(chem, thr)

    rows = []
    for node in c2.index:
        node = str(node)
        is_agg = node in AGGREGATES
        if is_agg:
            feature = AGGREGATES[node]
        else:
            feature = resolve_feature(node, name_map, feat_by_norm)
        if feature is None:
            raise ValueError(f"2.csv 节点无法映射到 1.csv：{node!r}")

        sub = thr[thr["field_name_R"].astype(str).str.strip() == feature]
        r = sub.iloc[0] if len(sub) else None
        origin = (str(r["origin_paper"]).strip()
                  if r is not None and pd.notna(r["origin_paper"]) else "Unknown")
        unit = (str(r["unit"]).strip()
                if r is not None and pd.notna(r["unit"]) else "")
        tmean = (float(r["threshold_mean"])
                 if r is not None and pd.notna(r["threshold_mean"]) else np.nan)
        tmed = (float(r["threshold_median"])
                if r is not None and pd.notna(r["threshold_median"]) else np.nan)
        off = (str(r["off_flavors"]).strip()
               if r is not None and pd.notna(r["off_flavors"]) else "")
        aging = (str(r["aging"]).strip()
                 if r is not None and pd.notna(r["aging"]) else "")

        rows.append(dict(
            node=node,
            feature=feature,
            is_aggregate=bool(is_agg),
            feature_type=("aggregate" if is_agg else
                          ("physicochemical" if feature in PHYSICO else "compound")),
            chemical_class=("aggregate" if is_agg else
                            ("physicochemical" if feature in PHYSICO
                             else chemical_class(node))),
            origin=origin,
            unit=unit,
            threshold_mean=tmean,
            threshold_median=tmed,
            off_flavors=off,
            aging=aging,
        ))
    out = pd.DataFrame(rows)
    if out["feature"].duplicated().any():
        dup = out.loc[out["feature"].duplicated(), "feature"].tolist()
        raise ValueError(f"多个 2.csv 节点映射到同一 1.csv 特征：{dup}")
    return out


# ---------------------------------------------------------------- 图
def tau_for_degree(R: np.ndarray, positive_only: bool = False,
                   target_deg: float = 6.0) -> float:
    """取使平均度≈target_deg 的相关系数阈值。"""
    n = R.shape[0]
    vals = R[np.triu_indices(n, 1)]
    if positive_only:
        vals = vals[vals > 0]
    e = int(round(target_deg * n / 2))
    if e <= 0:
        return float(np.max(vals)) if len(vals) else 0.0
    if e >= len(vals):
        return float(np.min(vals)) if len(vals) else 0.0
    return float(np.sort(vals)[::-1][e - 1])


def build_graphs(R: np.ndarray, names: list, tau_abs: float,
                 tau_pos: float):
    """构建 |rho| 图（中心性）与正相关图（模块）。"""
    import networkx as nx

    n = len(names)
    G_abs = nx.Graph()
    G_pos = nx.Graph()
    G_abs.add_nodes_from(names)
    G_pos.add_nodes_from(names)
    for i, j in zip(*np.triu_indices(n, 1)):
        r = float(R[i, j])
        a = abs(r)
        if a >= tau_abs:
            G_abs.add_edge(names[i], names[j], weight=a,
                           distance=1.0 / max(a, 1e-9), rho=r)
        if r >= tau_pos:
            G_pos.add_edge(names[i], names[j], weight=r, rho=r)
    return G_abs, G_pos


def build_knn_graph(R: np.ndarray, names: list, k: int = 8,
                    positive: bool = True):
    """kNN 共表达图：每个节点连到正相关最强的 k 个邻居，再对称化。

    相比固定阈值图，kNN 图不会产生大量孤立节点；适合模块检测和网络展示。
    """
    import networkx as nx

    n = len(names)
    G = nx.Graph()
    G.add_nodes_from(names)
    for i in range(n):
        order = np.argsort(-R[i])
        picked = []
        for j in order:
            if j == i:
                continue
            r = float(R[i, j])
            if positive and r <= 0:
                break
            picked.append(j)
            if len(picked) >= k:
                break
        for j in picked:
            r = float(R[i, j])
            G.add_edge(names[i], names[j], weight=r,
                       distance=1.0 / max(r, 1e-9), rho=r)
    return G


def detect_modules(G_pos, seed: int = 42, resolution: float = 1.0):
    """Louvain 模块检测；按模块大小降序命名 M01、M02……"""
    import networkx as nx

    comms = nx.community.louvain_communities(
        G_pos, weight="weight", resolution=resolution, seed=seed)
    comms = sorted(comms, key=len, reverse=True)
    labels = {}
    for k, c in enumerate(comms, 1):
        for node in c:
            labels[node] = f"M{k:02d}"
    q = nx.community.modularity(G_pos, comms, weight="weight")
    return comms, labels, float(q)


def null_modularity(G_pos, n_null: int = 100, seed: int = 42) -> np.ndarray:
    """度保持随机图零分布：double_edge_swap 后重跑 Louvain。"""
    import networkx as nx

    base = G_pos.copy()
    e = base.number_of_edges()
    if e == 0:
        return np.array([])
    qs = []
    for i in range(n_null):
        H = base.copy()
        try:
            nx.double_edge_swap(
                H, nswap=max(1, 5 * e), max_tries=max(100, 50 * e),
                seed=seed + i)
        except Exception:
            pass
        comms = nx.community.louvain_communities(
            H, weight="weight", resolution=1.0, seed=seed + i)
        qs.append(nx.community.modularity(H, comms, weight="weight"))
    return np.asarray(qs, dtype=float)


def centrality_table(G_abs, labels: dict, G_pos=None) -> pd.DataFrame:
    """加权度、介数、PageRank、模块内度 z 分数。"""
    import networkx as nx

    nodes = list(G_abs.nodes())
    wdeg = dict(G_abs.degree(weight="weight"))
    deg = dict(G_abs.degree())
    k = min(100, len(nodes))
    btw = nx.betweenness_centrality(
        G_abs, k=k, weight="distance", seed=42, normalized=True)
    pr = nx.pagerank(G_abs, weight="weight", alpha=0.85)

    rows = []
    for node in nodes:
        m = labels.get(node, "M00")
        within = sum(d["weight"] for nbr, _, d in G_abs.edges(node, data=True)
                     if labels.get(nbr) == m)
        rows.append(dict(
            node=node, module=m,
            weighted_degree=float(wdeg.get(node, 0.0)),
            degree=int(deg.get(node, 0)),
            betweenness=float(btw.get(node, 0.0)),
            pagerank=float(pr.get(node, 0.0)),
            within_module_weight=float(within),
        ))
    out = pd.DataFrame(rows)
    z = np.zeros(len(out), dtype=float)
    for m, sub in out.groupby("module"):
        mu = sub["within_module_weight"].mean()
        sd = sub["within_module_weight"].std(ddof=0)
        z[sub.index] = ((sub["within_module_weight"] - mu) / sd
                        if sd > 0 else 0.0)
    out["within_module_z"] = z
    return out


# ---------------------------------------------------------------- 统计
def bh_fdr(p) -> np.ndarray:
    """Benjamini-Hochberg FDR；保留 NaN。"""
    p = np.asarray(p, dtype=float)
    q = np.full_like(p, np.nan)
    ok = np.isfinite(p)
    pv = p[ok]
    n = len(pv)
    if n == 0:
        return q
    order = np.argsort(pv)
    ranked = pv[order]
    qv = ranked * n / np.arange(1, n + 1)
    qv = np.minimum.accumulate(qv[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.clip(qv, 0, 1)
    q[ok] = out
    return q


def module_eigengene(chem_log: pd.DataFrame, sens: pd.DataFrame,
                     node_df: pd.DataFrame, labels: dict):
    """模块第一主成分（eigengene）与 50 个感官维度的 Spearman 相关。"""
    dims = [c for c in sens.columns if c not in ID]
    Xall = chem_log.set_index("beer")
    Y = sens.set_index("beer").loc[Xall.index, dims]

    rows = []
    eig = {}
    for m in sorted(set(labels.values())):
        feats = node_df.loc[
            (~node_df["is_aggregate"]) &
            (node_df["node"].map(labels) == m), "feature"].tolist()
        if not feats:
            continue
        X = Xall[feats].astype(float)
        X = X.fillna(X.median())
        sd = X.std(ddof=0).replace(0, 1.0)
        X = (X - X.mean()) / sd
        pca = PCA(n_components=1, random_state=0).fit(X)
        score = pca.transform(X)[:, 0]
        if pca.components_[0].sum() < 0:
            score = -score
        eig[m] = score
        for d in dims:
            rho, p = stats.spearmanr(score, Y[d].to_numpy())
            rows.append(dict(module=m, dimension=d,
                             rho=float(rho) if np.isfinite(rho) else np.nan,
                             p=float(p) if np.isfinite(p) else np.nan,
                             n=int(len(score))))
    out = pd.DataFrame(rows)
    out["fdr"] = bh_fdr(out["p"])
    return out, eig


def module_enrichment(node_df: pd.DataFrame, labels: dict,
                      annotation: str = "origin") -> pd.DataFrame:
    """模块 × 注释类别的 Fisher 精确检验（单模块 vs 其余）。"""
    df = node_df[~node_df["is_aggregate"]].copy()
    df["module"] = df["node"].map(labels)
    df = df[df["module"].notna()]
    rows = []
    for m, sub in df.groupby("module"):
        for cat in sorted(df[annotation].dropna().astype(str).unique()):
            a = int((sub[annotation].astype(str) == cat).sum())
            b = int(len(sub) - a)
            c = int(((df[annotation].astype(str) == cat) &
                     (df["module"] != m)).sum())
            d = int(len(df) - a - b - c)
            if a + c < 2:
                continue
            odds, p = stats.fisher_exact([[a, b], [c, d]])
            rows.append(dict(module=m, annotation=annotation, category=cat,
                             n_module=a, module_size=len(sub),
                             n_global=a + c, global_size=len(df),
                             odds_ratio=float(odds),
                             p=float(p)))
    out = pd.DataFrame(rows)
    if len(out):
        out["fdr"] = bh_fdr(out["p"])
    return out


def module_summary(node_df: pd.DataFrame, labels: dict,
                   G_pos=None, cent: pd.DataFrame | None = None) -> pd.DataFrame:
    """模块规模、内部边数、来源/类别构成、枢纽节点。"""
    df = node_df[~node_df["is_aggregate"]].copy()
    df["module"] = df["node"].map(labels)
    df = df[df["module"].notna()]
    rows = []
    for m, sub in df.groupby("module"):
        nodes = set(sub["node"])
        n_edges = 0
        if G_pos is not None:
            n_edges = int(G_pos.subgraph(nodes).number_of_edges())
        top = (cent.loc[cent["node"].isin(nodes)]
               .nlargest(5, "weighted_degree")["node"].tolist()
               if cent is not None else [])
        origins = sub["origin"].value_counts().head(3)
        classes = sub["chemical_class"].value_counts().head(3)
        rows.append(dict(
            module=m, size=len(sub), n_edges=n_edges,
            mean_weighted_degree=(
                float(cent.loc[cent["node"].isin(nodes),
                               "weighted_degree"].mean())
                if cent is not None else np.nan),
            top_nodes="; ".join(top),
            top_origins="; ".join(f"{k}({v})" for k, v in origins.items()),
            top_classes="; ".join(f"{k}({v})" for k, v in classes.items()),
        ))
    return (pd.DataFrame(rows)
            .sort_values("size", ascending=False)
            .reset_index(drop=True))


def threshold_sensitivity(R: np.ndarray, names: list, base_labels: dict,
                          factors=(0.8, 0.9, 1.0, 1.1, 1.2),
                          target_deg: float = 6.0) -> pd.DataFrame:
    """τ×factor 下模块数、模块度、与基准划分的 ARI。"""
    from sklearn.metrics import adjusted_rand_score

    tau0 = tau_for_degree(R, positive_only=True, target_deg=target_deg)
    rows = []
    for f in factors:
        tau = tau0 * f
        _, G_pos = build_graphs(R, names, tau_abs=tau, tau_pos=tau)
        comms, labels, q = detect_modules(G_pos, seed=42)
        ari = adjusted_rand_score(
            [base_labels.get(n, "M00") for n in names],
            [labels.get(n, "M00") for n in names])
        rows.append(dict(factor=float(f), tau=float(tau),
                         n_edges=int(G_pos.number_of_edges()),
                         avg_degree=float(2 * G_pos.number_of_edges() / len(names)),
                         modularity=float(q), n_modules=int(len(comms)),
                         ari_vs_base=float(ari)))
    return pd.DataFrame(rows)


def knn_sensitivity(R: np.ndarray, names: list, base_labels: dict,
                    ks=(6, 8, 10, 12)) -> pd.DataFrame:
    """kNN 图的 k 敏感性：模块数、模块度、与基准划分的 ARI。"""
    from sklearn.metrics import adjusted_rand_score

    rows = []
    for k in ks:
        G = build_knn_graph(R, names, k=k, positive=True)
        comms, labels, q = detect_modules(G, seed=42)
        ari = adjusted_rand_score(
            [base_labels.get(n, "M00") for n in names],
            [labels.get(n, "M00") for n in names])
        rows.append(dict(k=int(k), n_edges=int(G.number_of_edges()),
                         avg_degree=float(2 * G.number_of_edges() / len(names)),
                         modularity=float(q), n_modules=int(len(comms)),
                         ari_vs_base=float(ari)))
    return pd.DataFrame(rows)

# -*- coding: utf-8 -*-
"""Q2 化学合理性与外部验证。

输入
----
- `data/processed/q2/final_top3.csv`
- `data/processed/q2/node_metadata.csv`
- `data/processed/q1/column_metadata.csv`、`chemistry_log10.csv`、`sensory_std.csv`
- `data/raw/8.xlsx`：阈值表、GBM MDI、GBM SHAP
- `data/raw/5.csv`、`6.csv`
- `output/q1/table/t12_consumer_vs_panel.csv`

输出
----
- 最终 Top-3 的化学注释、阈值核查、支持等级
- 6.csv 符号一致性、5.csv 感官一致性、8.xlsx 外部重要性、7.csv 消费者支持
"""
from __future__ import annotations

import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

try:
    import q2_graph as qg
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import q2_graph as qg

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
Q2DAT = PROC / "q2"
Q1_TAB = ROOT / "output" / "q1" / "table"

DEFECT_MARKERS = {
    "dms": "DMS",
    "diacetyl": "X2.3.butanedione",
    "X4vg": "X4VG",
    "t2n": "X.E..2.nonenal",
    "stale_hops": "alpha.humulene",
    "metallic": "iron",
    "lactic": "lactic_acid.mg.L.",
    "acetic": "acetic_acid.g.L.",
}

# 维度族 → 期望的化学类别/来源；用于“类别匹配/来源匹配”
DIM_RULES = {
    "malt": {"classes": {"pyrazine", "aldehyde", "ketone", "alcohol", "ester"},
             "origins": {"Malt", "Yeast"}},
    "hops": {"classes": {"terpene", "alcohol", "ester", "aldehyde"},
             "origins": {"Hops", "Spices"}},
    "esters": {"classes": {"ester", "alcohol"}, "origins": {"Yeast"}},
}
GENERAL_RULES = {
    "acidity": {"classes": {"acid"}, "origins": {"Yeast", "Wild flora"}},
    "lactic": {"classes": {"acid"}, "origins": {"Yeast", "Wild flora"}},
    "acetic": {"classes": {"acid"}, "origins": {"Yeast", "Wild flora"}},
    "bitternes": {"classes": {"terpene", "physicochemical"}, "origins": {"Hops"}},
    "body": {"classes": {"alcohol", "ester", "physicochemical"},
             "origins": {"Yeast", "Malt"}},
    "alcohol": {"classes": {"alcohol", "aldehyde", "ester"}, "origins": {"Yeast"}},
    "sweetness": {"classes": {"alcohol", "ester", "physicochemical"},
                  "origins": {"Malt", "Yeast"}},
    "co2": {"classes": {"physicochemical"}, "origins": set()},
    "dms": {"classes": {"sulfur"}, "origins": {"Malt", "Yeast"}},
    "diacetyl": {"classes": {"ketone"}, "origins": {"Yeast"}},
    "X4vg": {"classes": {"phenol"}, "origins": {"Yeast", "Spices"}},
    "t2n": {"classes": {"aldehyde"}, "origins": {"Malt", "Hops"}},
    "stale_hops": {"classes": {"terpene", "aldehyde", "ketone"},
                   "origins": {"Hops"}},
    "metallic": {"classes": {"physicochemical", "phenol"}, "origins": set()},
    "orange": {"classes": {"terpene", "alcohol"}, "origins": {"Hops", "Spices"}},
    "coriander": {"classes": {"terpene", "alcohol"}, "origins": {"Spices"}},
    "clove": {"classes": {"phenol", "terpene"}, "origins": {"Spices"}},
    "barnyard": {"classes": {"phenol", "acid", "sulfur"},
                 "origins": {"Wild flora"}},
    "overall": {"classes": set(), "origins": set()},
    "aftertaste": {"classes": set(), "origins": set()},
}


# 各维度的“典型标志物”；用于化学合理性，不是从数据里挑出来的
DIM_MARKERS = {
    "malt": {"methylpyrazine", "furfural", "X5.methylfurfural",
             "X2.acetylpyrrole", "X2.acetylfuran"},
    "hops": {"linalool", "geraniol", "citronellol", "nerol",
             "alpha.terpineol", "alpha.humulene", "E.caryophyllene",
             "beta.caryophyllene", "humulene.epoxide.II"},
    "esters": {"ethyl_acetate", "ethyl_hexanoate", "ethyl_octanoate",
               "ethyl_decanoate", "isoamyl_acetate", "isobutyl_acetate",
               "phenethyl_acetate", "ethyl.butyrate", "hexyl.acetate"},
}
GENERAL_MARKERS = {
    "acidity": {"acetic_acid.g.L.", "lactic_acid.mg.L."},
    "lactic": {"lactic_acid.mg.L."},
    "acetic": {"acetic_acid.g.L."},
    "bitternes": {"alpha.humulene", "bitterness"},
    "body": {"ethanol..v.v.", "glycerol", "ethyl_octanoate"},
    "alcohol": {"ethanol..v.v.", "acetaldehyde", "isoamyl_alcohol"},
    "sweetness": {"glycerol", "ethanol..v.v."},
    "dms": {"DMS"},
    "diacetyl": {"X2.3.butanedione"},
    "X4vg": {"X4VG"},
    "t2n": {"X.E..2.nonenal"},
    "stale_hops": {"alpha.humulene"},
    "metallic": {"iron"},
    "orange": {"limonene", "linalool"},
    "coriander": {"linalool"},
    "clove": {"eugenol", "X4VG"},
    "barnyard": {"X4.ethyl.phenol", "X4.ethyl.guaiacol"},
}


def dim_markers(dim: str) -> set:
    if dim.startswith("A_malt") or dim.startswith("F_malt"):
        return DIM_MARKERS["malt"]
    if dim.startswith("A_hops") or dim.startswith("F_hops"):
        return DIM_MARKERS["hops"]
    if dim.startswith("A_esters") or dim.startswith("F_esters"):
        return DIM_MARKERS["esters"]
    return GENERAL_MARKERS.get(dim, set())


def dim_rule(dim: str) -> dict:
    if dim.startswith("A_malt") or dim.startswith("F_malt"):
        return DIM_RULES["malt"]
    if dim.startswith("A_hops") or dim.startswith("F_hops"):
        return DIM_RULES["hops"]
    if dim.startswith("A_esters") or dim.startswith("F_esters"):
        return DIM_RULES["esters"]
    return GENERAL_RULES.get(dim, {"classes": set(), "origins": set()})


# ---------------------------------------------------------------- 阈值
_MASS = {"g/L": 1.0, "mg/L": 1e-3, "ug/L": 1e-6, "µg/L": 1e-6}


def _unit_factor(src: str, dst: str):
    src, dst = str(src).strip(), str(dst).strip()
    if src == dst:
        return 1.0
    if src in _MASS and dst in _MASS:
        return _MASS[src] / _MASS[dst]
    return None


def threshold_table(meta: pd.DataFrame, chem_log: pd.DataFrame) -> pd.DataFrame:
    """逐特征计算观测浓度与阈值的关系；单位不可比时标记。"""
    X = chem_log.set_index("beer")
    rows = []
    for r in meta.itertuples():
        f = r.feature
        if f not in X.columns:
            continue
        tmean = getattr(r, "threshold_mean", np.nan)
        tmed = getattr(r, "threshold_median", np.nan)
        if not np.isfinite(tmed):
            rows.append(dict(feature=f, threshold_mean=tmean,
                             threshold_median=tmed, threshold_unit="",
                             obs_unit="", obs_median=np.nan, obs_p95=np.nan,
                             obs_max=np.nan, exceed_rate=np.nan,
                             comparable=False, unit_note="无阈值"))
            continue

        col_unit = str(getattr(r, "column_unit", "")).strip()
        thr_unit = str(getattr(r, "threshold_unit", "")).strip()
        note = ""
        if col_unit in ("log10 (unit unknown)", ""):
            obs_unit, factor = thr_unit, 1.0
            note = "按阈值单位假设"
        elif col_unit == "ug/L (assumed)":
            obs_unit = "ug/L"
            factor = _unit_factor(thr_unit, obs_unit)
            note = "按 µg/L 假设"
        elif col_unit in ("log10(pH)", "A.U."):
            obs_unit, factor = col_unit, None
            note = "对数/pH/任意单位，不比较"
        else:
            obs_unit = col_unit
            factor = _unit_factor(thr_unit, obs_unit)

        if factor is None:
            rows.append(dict(feature=f, threshold_mean=tmean,
                             threshold_median=tmed, threshold_unit=thr_unit,
                             obs_unit=obs_unit, obs_median=np.nan,
                             obs_p95=np.nan, obs_max=np.nan,
                             exceed_rate=np.nan, comparable=False,
                             unit_note=note or "单位不可换算"))
            continue

        raw = np.power(10.0, X[f].to_numpy(dtype=float))
        thr = float(tmed) * factor
        rows.append(dict(
            feature=f, threshold_mean=float(tmean) if np.isfinite(tmean) else np.nan,
            threshold_median=float(tmed), threshold_unit=thr_unit,
            obs_unit=obs_unit,
            obs_median=float(np.nanmedian(raw)),
            obs_p95=float(np.nanquantile(raw, 0.95)),
            obs_max=float(np.nanmax(raw)),
            exceed_rate=float(np.nanmean(raw > thr)),
            comparable=True, unit_note=note,
        ))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 6.csv 符号
def build_c6_signed(chem: pd.DataFrame, thr: pd.DataFrame,
                    feat_model: list, dim_cols: list) -> pd.DataFrame:
    """6.csv 的有符号矩阵（重复行保留绝对值最大的符号）。"""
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
    out = pd.DataFrame(0.0, index=feat_model, columns=dim_cols)
    for row in c6.index:
        f = qg.resolve_feature(row, name_map, feat_by_norm)
        if f not in out.index:
            continue
        for col in c6.columns:
            d = col_map.get(qg.norm_name(col))
            if d not in out.columns:
                continue
            v = float(c6.loc[row, col])
            if np.isfinite(v) and abs(v) > abs(out.loc[f, d]):
                out.loc[f, d] = v
    return out


# ---------------------------------------------------------------- 注释
def _support_grade(dim: str, feature: str, chem_class: str, origin: str,
                   rho_label: float, thr_row: pd.Series) -> tuple[str, str]:
    """返回 (strong/moderate/weak/insufficient, 说明)。"""
    rule = dim_rule(dim)
    marker = feature in dim_markers(dim)
    class_match = chem_class in rule["classes"] if rule["classes"] else False
    origin_match = origin in rule["origins"] if rule["origins"] else False
    comparable = bool(thr_row.get("comparable", False))
    exceed = float(thr_row.get("exceed_rate", np.nan))
    thr_ok = comparable and np.isfinite(exceed) and exceed >= 0.5
    sign_ok = np.isfinite(rho_label) and rho_label > 0

    parts = []
    if marker:
        parts.append("已知标志物")
    if class_match:
        parts.append(f"类别匹配({chem_class})")
    if origin_match:
        parts.append(f"来源匹配({origin})")
    if not class_match and not origin_match:
        parts.append("类别/来源不匹配")
    if comparable:
        parts.append(f"超阈值 {exceed:.0%}")
    else:
        parts.append("无可用阈值/单位")
    if not sign_ok:
        parts.append("与维度负相关")

    if dim in DEFECT_MARKERS:
        known = DEFECT_MARKERS[dim]
        if feature == known and sign_ok and (not comparable or exceed > 0):
            return "strong", "；".join(parts)
        if feature == known:
            return "moderate", "；".join(["已知缺陷标志物，但方向/阈值证据不足"] + parts)
        return "insufficient", "；".join(["未命中已知缺陷标志物 " + known] + parts)

    if marker and sign_ok:
        return "strong", "；".join(parts)
    if class_match and origin_match and abs(rho_label) >= 0.2:
        return "moderate", "；".join(parts)
    if class_match or origin_match:
        return "weak", "；".join(parts)
    return "insufficient", "；".join(parts)


def annotate_top3(final: pd.DataFrame, nodes: pd.DataFrame,
                  chem_log: pd.DataFrame, sens: pd.DataFrame,
                  threshold: pd.DataFrame, c6_signed: pd.DataFrame) -> pd.DataFrame:
    """给最终 Top-3 逐行补化学、阈值、方向、支持等级。"""
    thr_idx = threshold.set_index("feature")
    X = chem_log.set_index("beer")
    Y = sens.set_index("beer")
    rows = []
    for r in final.itertuples():
        f, dim = r.feature, r.dimension
        trow = (thr_idx.loc[f] if f in thr_idx.index
                else pd.Series(dict(comparable=False, exceed_rate=np.nan,
                                    threshold_median=np.nan, threshold_unit="",
                                    obs_median=np.nan, obs_p95=np.nan,
                                    obs_max=np.nan, unit_note="无阈值")))
        rho = (float(X[f].corr(Y[dim], method="spearman"))
               if f in X.columns and dim in Y.columns else np.nan)
        rho6 = float(c6_signed.loc[f, dim]) if f in c6_signed.index else 0.0
        grade, note = _support_grade(dim, f, r.chemical_class, r.origin, rho, trow)
        rows.append(dict(
            dimension=dim, rank=r.rank, feature=f, node=r.node,
            module=r.module, chemical_class=r.chemical_class,
            origin=r.origin, feature_type=r.feature_type,
            final_score=r.final_score, boot_freq=r.boot_freq,
            stability=r.stability, gate=r.gate,
            rho_label=rho, rho6_csv=rho6,
            sign_agree_6csv=(bool(np.sign(rho) == np.sign(rho6))
                             if np.isfinite(rho) and rho6 != 0 else np.nan),
            threshold_median=trow.get("threshold_median", np.nan),
            threshold_unit=trow.get("threshold_unit", ""),
            obs_unit=trow.get("obs_unit", ""),
            obs_median=trow.get("obs_median", np.nan),
            obs_p95=trow.get("obs_p95", np.nan),
            obs_max=trow.get("obs_max", np.nan),
            exceed_rate=trow.get("exceed_rate", np.nan),
            comparable=bool(trow.get("comparable", False)),
            unit_note=trow.get("unit_note", ""),
            known_marker=(f == DEFECT_MARKERS.get(dim)),
            marker_match=(f in dim_markers(dim)),
            support=grade, rationale=note,
        ))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 外部验证
def external_importance(scores: pd.DataFrame, chem: pd.DataFrame):
    """8.xlsx 的 GBM MDI / SHAP 与我们的跨维平均重要性比较。"""
    mdi = pd.read_excel(RAW / "8.xlsx", sheet_name="GBM importance MDI")
    mdi.columns = ["importance", "compound"]
    mdi["importance"] = pd.to_numeric(mdi["importance"], errors="coerce")
    mdi = mdi.dropna(subset=["importance", "compound"])
    mdi["compound"] = mdi["compound"].astype(str).str.strip()

    shap = pd.read_excel(RAW / "8.xlsx", sheet_name="GBM SHAP Values")
    sh = shap.loc[shap["data"].astype(str) == "SHAP"]
    feat_cols = [c for c in shap.columns
                 if c in chem.columns and c not in qg.ID]
    shap_imp = sh[feat_cols].abs().mean()

    ours = scores.mean(axis=1)
    detail = pd.DataFrame({"feature": ours.index, "ours": ours.values})
    detail["mdi"] = detail["feature"].map(dict(zip(mdi["compound"], mdi["importance"])))
    detail["shap"] = detail["feature"].map(shap_imp)
    detail.to_csv(Q2DAT / "external_importance_detail.csv",
                  index=False, encoding="utf-8-sig")

    rows = []
    for col in ["mdi", "shap"]:
        sub = detail.dropna(subset=[col])
        rho = stats.spearmanr(sub["ours"], sub[col])
        top_o = set(sub.nlargest(20, "ours")["feature"])
        top_x = set(sub.nlargest(20, col)["feature"])
        rows.append(dict(reference=col, n=len(sub),
                         spearman=float(rho.statistic),
                         p=float(rho.pvalue),
                         top20_overlap=len(top_o & top_x) / len(top_o | top_x)))
    return pd.DataFrame(rows), detail


def sensory_consistency(final: pd.DataFrame, dims: list):
    """5.csv 中高度相关的感官维度对，其 Top-3 是否重叠。"""
    sn = pd.read_excel(RAW / "8.xlsx", sheet_name="Sensory names")
    mp = {}
    for _, r in sn.iterrows():
        rn = str(r["R_name"]).strip()
        for col in ["CleanName_PanelFeedback", "CleanName_PaperLong",
                    "CleanName_Paper"]:
            v = r.get(col)
            if pd.notna(v):
                mp.setdefault(qg.norm_name(v), rn)
    c5 = pd.read_csv(RAW / "5.csv", index_col=0)
    idx = [mp.get(qg.norm_name(x)) for x in c5.index]
    cols = [mp.get(qg.norm_name(x)) for x in c5.columns]
    c5.index, c5.columns = idx, cols
    c5 = c5.loc[[d for d in dims if d in c5.index],
                [d for d in dims if d in c5.columns]]

    top3 = (final.groupby("dimension")["feature"]
            .apply(lambda s: set(s)).to_dict())
    rows = []
    for a, b in combinations(c5.index, 2):
        if a not in c5.columns:
            continue
        rho = float(c5.loc[a, b])
        if not np.isfinite(rho) or abs(rho) < 0.7:
            continue
        ta, tb = top3.get(a, set()), top3.get(b, set())
        rows.append(dict(dimension_a=a, dimension_b=b, rho_sensory=rho,
                         jaccard_top3=(len(ta & tb) / len(ta | tb)
                                       if (ta | tb) else np.nan)))
    return pd.DataFrame(rows)


def consumer_support(dims: list) -> pd.DataFrame:
    """7.csv 外部一致性：每个维度最显著的消费者描述符。"""
    t12 = pd.read_csv(Q1_TAB / "t12_consumer_vs_panel.csv")
    rows = []
    for d in dims:
        sub = t12[(t12["dimension"] == d) & (t12["significant"])]
        if not len(sub):
            rows.append(dict(dimension=d, category="", rho=np.nan,
                             q_value=np.nan))
            continue
        r = sub.loc[sub["rho"].abs().idxmax()]
        rows.append(dict(dimension=d, category=r["category"],
                         rho=float(r["rho"]), q_value=float(r["q_value"])))
    return pd.DataFrame(rows)


def summary_table(ann: pd.DataFrame, consumer: pd.DataFrame) -> pd.DataFrame:
    """每维支持等级计数、阈值覆盖、已知标志物命中、消费者支持。"""
    g = (ann.groupby("dimension")
         .agg(n_strong=("support", lambda s: int((s == "strong").sum())),
              n_moderate=("support", lambda s: int((s == "moderate").sum())),
              n_weak=("support", lambda s: int((s == "weak").sum())),
              n_insufficient=("support", lambda s: int((s == "insufficient").sum())),
              n_threshold=("comparable", lambda s: int(s.sum())),
              n_known=("marker_match", lambda s: int(s.sum())))
         .reset_index())
    return g.merge(consumer, on="dimension", how="left")

# ---------------------------------------------------------------- 化学解释表
_CHEM_TEXT = {
    "hops": "酒花萜烯/萜醇（里那醇、香叶醇、香茅醇、葎草烯）是柑橘/花香/草本香气的经典来源",
    "malt": "麦芽/美拉德产物（甲基吡嗪、糠醛、5-甲基糠醛）贡献谷物/烘烤/焦糖香，酵母酯类补充甜香",
    "esters": "酵母代谢的乙酸酯/乙酯（乙酸异戊酯、辛酸乙酯、己酸乙酯）对应香蕉/果香/花香",
    "acidity": "乳酸/乙酸是酸味与酸感的直接来源",
    "lactic": "乳酸是酸感/酸味的直接来源",
    "acetic": "乙酸是酸味/醋味的直接来源",
    "bitternes": "酒花 α-酸/葎草烯是苦味的主要来源",
    "body": "乙醇、甘油与酯类共同影响醇厚感/酒体",
    "alcohol": "乙醇、高级醇、乙酯与乙醛共同驱动酒精感/溶剂感",
    "sweetness": "甘油、乙醇与麦芽糖类影响甜感",
    "co2": "CO₂ 是理化协变量，不是化合物",
    "dms": "DMS 是硫代谢/陈化标志物，对应蔬菜/硫味",
    "diacetyl": "2,3-丁二酮（双乙酰）是奶油/爆米花缺陷标志物",
    "X4vg": "4-乙烯基愈创木酚由酵母对阿魏酸脱羧生成，对应丁香/烟熏",
    "t2n": "反-2-壬烯醛是纸板/陈化缺陷标志物",
    "stale_hops": "α-葎草烯是陈酒花/陈化的参考标志物",
    "metallic": "铁等金属离子与金属味相关",
    "orange": "柠檬烯/里那醇等萜类对应柑橘/橙皮",
    "coriander": "里那醇等萜醇对应芫荽/草本",
    "clove": "丁香酚/4-乙烯基愈创木酚对应丁香/香料",
    "barnyard": "4-乙基苯酚/4-乙基愈创木酚等对应畜栏/野生发酵",
    "overall": "整体喜好是混合信号，单一化合物解释力有限",
    "aftertaste": "后味是混合信号，单一化合物解释力有限",
}

def _chem_key(dim: str) -> str:
    if dim.startswith("A_malt") or dim.startswith("F_malt"):
        return "malt"
    if dim.startswith("A_hops") or dim.startswith("F_hops"):
        return "hops"
    if dim.startswith("A_esters") or dim.startswith("F_esters"):
        return "esters"
    return dim

def chemical_interpretation(ann: pd.DataFrame,
                            aux: pd.DataFrame | None = None) -> pd.DataFrame:
    """每个维度一段化学解释 + 支持计数 + 主要警示。

    aux: 可选，`top_physicochemical.csv`；用于补充“理化辅助第一”。
    """
    aux1 = {}
    if aux is not None:
        a = aux.loc[aux["rank"] == 1]
        aux1 = {r.dimension: (r.node, float(r.score)) for r in a.itertuples()}
    rows = []
    for dim, sub in ann.groupby("dimension", sort=False):
        top3 = "; ".join(f"{r.node} ({r.feature})" for r in sub.itertuples())
        classes = "; ".join(pd.unique(sub["chemical_class"]))
        origins = "; ".join(pd.unique(sub["origin"]))
        markers = "; ".join(sub.loc[sub["marker_match"], "node"].tolist())
        supports = sub["support"].value_counts().to_dict()
        support_txt = " / ".join(f"{k} {supports.get(k, 0)}"
                                 for k in ["strong", "moderate", "weak", "insufficient"])
        base = _CHEM_TEXT.get(_chem_key(dim), "该维度缺少明确的单一化学类别解释")
        if markers:
            base = base + "；本轮命中典型标志物：" + markers
        else:
            base = (base + "；本轮 Top-3 未命中该维度的典型标志物（"
                    + classes + "），只能作为支持性/统计性证据")
            if dim in DEFECT_MARKERS:
                base += "，不能作为该缺陷的化学解释"
        if dim in aux1:
            base += f"；理化辅助第一：{aux1[dim][0]}（score={aux1[dim][1]:.3f}）"
        caveat = []
        if dim in DEFECT_MARKERS and not len(sub[sub["marker_match"]]):
            caveat.append(f"未命中已知标志物 {DEFECT_MARKERS[dim]}")
        if (sub["support"] == "insufficient").any():
            caveat.append("存在 insufficient 条目")
        if (sub["gate"] == "exploratory").any():
            caveat.append("Q1 预测能力弱，Top-3 仅探索性")
        rows.append(dict(
            dimension=dim, top3=top3, chemical_classes=classes,
            origins=origins, marker_hits=markers,
            support_counts=support_txt,
            auxiliary_top1=(aux1.get(dim, ("", np.nan))[0]),
            auxiliary_score=(aux1.get(dim, ("", np.nan))[1]),
            chemistry_note=base,
            caveat="；".join(caveat) if caveat else "—",
        ))
    return pd.DataFrame(rows)

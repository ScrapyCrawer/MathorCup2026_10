# 问题 2：化合物–风味分析

## 当前进度

已完成 **共表达图与模块分析**、**六通道逐维重要性**、**Top-3 融合与 bootstrap 稳定性**、**化学合理性与外部验证**。Q2 的五个主体步骤 + SHAP 可解释性补充全部完成。

| 步骤 | 文件 | 状态 |
|---|---|---|
| 数据预处理 + 共表达图构建 | `src/q2/01_preprocess.ipynb` | 已完成 |
| 模块、中心性、模块-感官、富集、k 敏感性 | `src/q2/02_graph.ipynb` | 已完成 |
| 逐维重要性（六通道） | `src/q2/03_importance.ipynb` | 已完成 |
| Top-3 融合、bootstrap、Jaccard | `src/q2/04_stability.ipynb` | 已完成 |
| 化学合理性、阈值核查、外部验证 | `src/q2/05_rationality.ipynb` | 已完成 |
| SHAP 可解释性（shap 包原生图） | `src/q2/06_shap_pkg.ipynb` | 已完成 |

## 数据流

```
1.csv ─┐
2.csv ─┼→ 01_preprocess.ipynb → node_metadata.csv / graph_edges.csv
4.csv ─┤                              │
8.xlsx ┘                              ↓
                          02_graph.ipynb → 模块 / 中心性 / 模块-感官 / 图
                                              │
                                              ↓
                          03_importance.ipynb → 逐维重要性六通道
                                              │
                                              ↓
                          04_stability.ipynb → 最终 Top-3 + bootstrap 频率 + Jaccard
                                              │
                                              ↓
                          05_rationality.ipynb → 化学解释 + 阈值核查 + 外部验证
                                              │
                                              ↓
                          06_shap_pkg.ipynb → shap 包原生 Beeswarm + Bar
```

## 关键结论（SHAP 可解释性）

- 图 16 `alcohol` 原生 SHAP 前几名：Ethanol、Caloric value、Carbon dioxide、Ethyl octanoate、Acetaldehyde；`Ethanol` 的 mean|SHAP| 约 0.21，远高于其他特征。
- 图 17 `A_hops_citrus` 原生 SHAP 前几名：Protein、Carbon dioxide、Citronellol、E-dihydro-apofarnesal、Linalool；Protein/CO₂ 是模型用的理化协变量，不是 Top-3 化合物候选。
- 图 18 `X4vg` 原生 SHAP 前几名：Terpinyl acetate、4-vinylguaiacol、Isoamyl lactate；4-vinylguaiacol 方向为正，和 05 的 `strong` 一致。
- 原生图使用全部 231 个特征，所以理化协变量会进入前几名；Top-3 化合物提名仍以 05 的 216 个单体化合物为准。

## 关键结论（稳定性 × 合理性联合）

- 150 条 Top-3：**A 52**（稳定且化学支持）、**B 78**（稳定但化学证据弱）、**C 4**（化学支持但不稳）、**D 16**（两者都弱）。
- 50 维联合等级：**高 16 / 中 14 / 低 20**。
- 高等级代表：`alcohol`、`orange`、`A_esters_isoaa`、`sweetness`、`A_malt_cara`。
- `X4vg` 的 Top-1 是 4-vinylguaiacol（A），但第 2/3 条是 B，所以整维只能算“中”，不能把三条都当强证据。
- `dms`、`diacetyl`、`t2n`、`stale_hops` 属于 B/D，联合报告里明确写“稳定性和化学证据都不足/机制不清”。
- 联合报告：[output/q2/stability_rationality_report.md](output/q2/stability_rationality_report.md)。

## 关键结论（化学合理性）

- **证据等级**（本文规则）：`strong 24`、`moderate 32`、`weak 41`、`insufficient 53`（150 条）。
- **缺陷维度**：`X4vg` 的 4-vinylguaiacol 为 `strong`（ρ=0.473，7.2% 样本超阈值）；`dms`、`diacetyl`、`t2n`、`stale_hops` 的最终 Top-3 未命中已知标志物，全部标 `insufficient`。这不是代码错误：这四个感官标签与对应化合物的 Spearman 只有 0.09、−0.10、−0.15、−0.03。
- **阈值核查**：DMS 有 62.4% 样本超阈值，但感官 `dms` 标签与 DMS 的相关性很弱；`diacetyl` 只有 0.8% 超阈值；`stale_hops` 的 alpha-humulene 0% 超阈值（且其 `ug/L (assumed)` 单位本身不确定）。`t2n` 在 8.xlsx 中没有阈值。
- **6.csv 符号一致性**：150 条中 124 条可映射，符号一致率 100%。但 6.csv 与 1.csv 同源，这更像“内部一致性”而不是独立验证，论文里要写清楚。
- **5.csv 感官一致性**：17 对 |ρ|≥0.7 的高相关维度，Top-3 Jaccard 平均 0.488，范围 0.2–1.0；`A_hops_all` 与 `F_hops_all` 为 1.0，`A_esters_all` 与 `F_esters_all` 只有 0.2。
- **8.xlsx 外部重要性**：本文跨维平均重要性与 GBM-MDI 的 Spearman 为 0.373、与 GBM-SHAP 为 0.385，Top-20 重合 Jaccard 均 0.25。全局重要性与逐维 Top-3 只有弱到中等一致（p≈1e-9），不能互相替代。
- **7.csv 消费者支持**：`A_hops_all`–Hoppy ρ=0.433、`A_hops_citrus`–Fruity ρ=0.411、`A_malt` 系列与 Sour/Alcoholic/Spices 等有显著关联；这是标签层面的外部支持，不是化合物层面的验证。

## 关键结论（Top-3 稳定性）

- **200 次 bootstrap**，每次有放回抽 250 个样本；重算 XGB-gain、PLS2、ElasticNet，SHAP/6.csv/单变量用全样本固定值。总耗时约 148 秒（8 进程）。
- **最终表**：50 维 × Top-3 = 150 条；稳定性 **高 72、 中 58、 低 20**（频率阈值 0.7/0.4）。
- **规则敏感性**：0.6/0.4 与“纯频率”的平均 Top-3 Jaccard 为 **0.950**，与“纯融合”为 **0.850**；“纯融合 vs 纯频率”为 **0.814**。0.6/0.4 与纯频率高度接近，说明主结果不是靠 0.6/0.4 这一个系数撑住的；换规则后 Top-3 仍然基本一致。
- **方法间 Top-3 Jaccard** 很低：六条通道两两均值 0.08–0.39；Top-3 比 Top-20 更不稳定，单通道不能直接下结论。
- **缺陷维度初查**：`X4vg` 的 Top-1 是 4-vinylguaiacol（ρ=0.473，频率 1.000）；但 `dms` 的 DMS 最终排名 25（ρ=0.088，频率 0.055）、`diacetyl` 的 2,3-butanedione 排名 75（ρ=−0.101，频率 0）、`t2n` 的 (E)-2-nonenal 排名 45（ρ=−0.151，频率 0）、`stale_hops` 的 alpha-humulene 排名 39（ρ=−0.031，频率 0）。这四个维度要在 05 标注“统计上不支撑/化学证据不足”，不能硬凑已知化合物。
- **去冗余**：本数据下 Top-3 没有出现 `|ρ|>0.9` 的重复对，`raw_rank == rank`，去冗余规则未触发。
- **示例**：`alcohol` 为 Ethyl octanoate、Acetaldehyde、Ethyl hexanoate；`A_hops_citrus` 为 Citronellol、Linalool、Geraniol；`A_malt_all` 为 Acetaldehyde、Methanethiol、Octyl acetate。

## 关键结论（重要性通道）

- **可信度门槛**：50 维中 **41 维为 `ok`，9 维为 `exploratory`**；探索性维度是 `A_malt_bread`、`A_hops_tropical`、`A_esters_flower`、`F_malt_grain`、`stale_hops`、`orange`、`coriander`、`clove`、`barnyard`。
- **候选池分层**：模型用 227 个化合物/理化指标 + 4 个缺失指示；**Top-10 只在 216 个单体化合物中提名**，11 个理化指标（pH、色度、苦度、CO₂ 等）单独放 `t16`。这样避免 pH/色度把 Top-3 占满。
- **六条通道**：XGB-gain、XGB-SHAP、PLS2、ElasticNet、6.csv 先验、单变量 Spearman。XGB-gain 与 SHAP 的平均 Spearman 为 0.70；其余通道两两只有 0.06–0.31，说明单模型不稳，必须融合 + 稳定性检验。
- **初步 Top-10 例子**：`A_malt_all` 为 Acetaldehyde、Octyl acetate、Furfural；`alcohol` 为 Acetaldehyde、Ethyl octanoate、Ethyl hexanoate；`A_hops_citrus` 为 Citronellol、Linalool、Geraniol；`A_hops_all` 为 Linalool、DMS、Ethyl octanoate。
- **ElasticNet 稀疏度**：每维非零系数中位数 39；`F_esters_flower` 在 CV 选出的 alpha 下全零，该维本身可信度也弱，后续按探索性处理。

## 关键结论（图分析）

- **227 个化合物/理化节点**，排除 4 个 `Total ...` 汇总节点。
- **2.csv 实际是 Spearman**：与 1.csv 逐对 Spearman 最大偏差 6.7e-16；与 Pearson 最大偏差 1.12。论文里要说明题面的“Pearson”与实际不符。
- **固定阈值图不适合做模块**：平均度 6 时 τ≈0.485，产生 49 个连通分量、44 个孤立点；改用 **k=8 的 kNN 共表达图**，得到 1 个连通分量、0 个孤立点、1336 条边。
- **9 个模块**，规模 37/36/28/25/24/22/20/19/16；模块度 Q=0.635，度保持零分布 Q=0.255±0.005，z=70.4，经验 p=0.0099（100 次零分布的最小可分辨值）。
- **k 敏感性**：k=6/8/10 都是 9 个模块，ARI 相对 k=8 为 0.74/1.00/0.72；k=12 降为 8 个模块，ARI 0.64。
- **模块-感官**：M03（酵母酯类/醇类）与 alcohol（ρ=0.746）、body（0.619）最强；M09（高级醇）与 alcohol（−0.531）、body（−0.486）负相关；M04（Wild flora 混合）与 lactic（0.469）、acidity（0.448）正相关；M02（酒花萜醇）与 bitterness（0.400）正相关。
- **模块来源**：M01/M02/M05 以 Hops 为主；M03/M07 以 Yeast 为主；M06 以 Malt 为主；M04 为 Yeast/Hops/Wild flora 混合。
- **枢纽化合物**：Isopentyl hexanoate（M07）、Epicubenol（M02）、Nerol oxide（M02）、Pentyl octanoate（M07）、Ethyl phenylacetate（M04）。

## 文件索引

- 图：`output/q2/figure/f01`–`f18`，逐图说明见 `output/q2/figure/README.md`
- 联合报告：`output/q2/stability_rationality_report.md`
- 表：`output/q2/table/t01`–`t35`，逐表说明见 `output/q2/table/README.md`
- 中间结果：`data/processed/q2/`
  - `node_metadata.csv`、`graph_edges.csv`、`graph_nodes.csv`、`graph_modules.csv`
  - `module_sensory.csv`、`module_enrichment_origin.csv`、`module_enrichment_class.csv`
  - `graph_null_modularity.csv`、`knn_sensitivity.csv`、`graph_summary.json`
  - `importance_*.csv`、`importance_scores.csv`、`importance_consensus.csv`、`top10_preliminary.csv`
  - `bootstrap_frequency.csv`、`final_top3.csv`、`method_jaccard*.csv`、`rule_sensitivity.csv`、`stability_summary.csv`、`defect_check.csv`
  - `threshold_check.csv`、`final_top3_rationality.csv`、`rationality_summary.csv`、`chemical_interpretation.csv`、`stability_rationality_joint.csv`、`stability_rationality_summary.csv`、`external_importance*.csv`、`six_csv_sign.csv`、`sensory_consistency.csv`、`consumer_support.csv`、`shap_pkg_top_features.csv`
- 核心代码：`src/q2/q2_graph.py`、`src/q2/q2_importance.py`、`src/q2/q2_stability.py`、`src/q2/q2_rationality.py`

## 口径与限制

- 题面说“约 40 维”，4.csv 实际是 50 列；本步骤按 50 维计算，论文主表可只列 30 个 A/F。
- 题面说 2.csv 是 Pearson，实测是 Spearman；按实测处理。
- 2.csv 是固定矩阵，样本 bootstrap 不会重采样它；图结构的稳定性用零分布 + k 敏感性论证，样本 bootstrap 留给下一步的模型通道。
- 模块的化学类别是按名称规则粗分，`other` 和 `Unknown` 不做强行解释。
- Top-3 提名时，4 个 `Total ...` 汇总节点、缺失指示变量和 11 个理化指标不进入主候选池；若同一模块内两个候选 `|ρ|>0.9`，才做去冗余。

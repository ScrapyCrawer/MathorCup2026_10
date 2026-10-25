# 问题 2：化合物–风味分析

## 当前进度

已完成 **共表达图与模块分析**、**六通道逐维重要性**；下一步做 Top-3 融合、bootstrap 稳定性与化学合理性。

| 步骤 | 文件 | 状态 |
|---|---|---|
| 数据预处理 + 共表达图构建 | `src/q2/01_preprocess.ipynb` | 已完成 |
| 模块、中心性、模块-感官、富集、k 敏感性 | `src/q2/02_graph.ipynb` | 已完成 |
| 逐维重要性（六通道） | `src/q2/03_importance.ipynb` | 已完成 |
| Top-3 融合、bootstrap、Jaccard | `src/q2/04_stability.ipynb` | 待做 |
| 化学合理性、阈值核查、外部验证 | `src/q2/05_rationality.ipynb` | 待做 |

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
                          04_stability.ipynb → Top-3 + bootstrap + Jaccard
                                              │
                                              ↓
                          05_rationality.ipynb → 化学解释 + 阈值核查
```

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

- 图：`output/q2/figure/f01`–`f09`，逐图说明见 `output/q2/figure/README.md`
- 表：`output/q2/table/t01`–`t17`，逐表说明见 `output/q2/table/README.md`
- 中间结果：`data/processed/q2/`
  - `node_metadata.csv`、`graph_edges.csv`、`graph_nodes.csv`、`graph_modules.csv`
  - `module_sensory.csv`、`module_enrichment_origin.csv`、`module_enrichment_class.csv`
  - `graph_null_modularity.csv`、`knn_sensitivity.csv`、`graph_summary.json`
  - `importance_*.csv`、`importance_scores.csv`、`importance_consensus.csv`、`top10_preliminary.csv`
- 核心代码：`src/q2/q2_graph.py`、`src/q2/q2_importance.py`

## 口径与限制

- 题面说“约 40 维”，4.csv 实际是 50 列；本步骤按 50 维计算，论文主表可只列 30 个 A/F。
- 题面说 2.csv 是 Pearson，实测是 Spearman；按实测处理。
- 2.csv 是固定矩阵，样本 bootstrap 不会重采样它；图结构的稳定性用零分布 + k 敏感性论证，样本 bootstrap 留给下一步的模型通道。
- 模块的化学类别是按名称规则粗分，`other` 和 `Unknown` 不做强行解释。
- 下一步 Top-3 提名时，4 个 `Total ...` 汇总节点、缺失指示变量和 11 个理化指标不进入主候选池；若同一模块内两个候选 `|ρ|>0.9`，才做去冗余。

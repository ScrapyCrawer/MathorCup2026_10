# Q2 中间数据说明

本目录是 `src/q2/01_preprocess.ipynb`、`02_graph.ipynb`、`03_importance.ipynb`、`04_stability.ipynb`、`05_rationality.ipynb`、`06_shap_pkg.ipynb` 的完整中间结果；论文/交付用的表在 `output/q2/table/`，两边的同名文件内容一致。

| 文件 | 行×列 | 说明 |
|---|---|---|
| `node_metadata.csv` | 231×11 | 2.csv 节点 → 1.csv 特征映射；含 `is_aggregate`、`feature_type`、`chemical_class`、`origin`、阈值、单位、异味/陈化方向 |
| `graph_construction_audit.csv` | 2×6 | 固定阈值图（τ=0.485，平均度 6）vs kNN 图（k=8）的边数、连通分量、孤立点 |
| `graph_basic.csv` | 7×2 | k、节点数、边数、平均度、连通分量、孤立点、审计用 τ |
| `graph_edges.csv` | 1336×4 | kNN 图边表：`source`、`target`、`rho`、`weight` |
| `graph_nodes.csv` | 231×18 | 节点级指标：模块、加权度、度、介数、PageRank、模块内度与 z 分数；4 个汇总节点指标为空 |
| `graph_modules.csv` | 9×7 | 模块规模、内部边数、平均加权度、枢纽节点、主要来源/类别 |
| `module_sensory.csv` | 450×6 | 9 个模块 × 50 个感官维度的 Spearman ρ、p、n、BH-FDR |
| `module_eigengene.csv` | 250×10 | 每个模块第一主成分（eigengene），索引为 `beer` |
| `module_enrichment_origin.csv` | 长表 | 模块 × `origin_paper` 的 Fisher 精确检验 |
| `module_enrichment_class.csv` | 长表 | 模块 × `chemical_class` 的 Fisher 精确检验 |
| `graph_null_modularity.csv` | 100×1 | 度保持随机图的零分布 Q |
| `knn_sensitivity.csv` | 4×6 | k=6/8/10/12 的边数、平均度、模块度、模块数、ARI |
| `graph_summary.json` | — | 图分析关键指标、Top 枢纽、Top 模块-感官对、k 敏感性 |
| `importance_xgb_gain.csv` | 231×50 | XGBoost gain 重要度 |
| `importance_xgb_shap.csv` | 231×50 | XGBoost TreeSHAP 平均绝对贡献 |
| `importance_pls2.csv` | 231×50 | PLS2（k=10）系数绝对值 |
| `importance_enet.csv` | 231×50 | ElasticNetCV 系数绝对值 |
| `importance_prior6.csv` | 231×50 | 6.csv 44×50 交叉相关映射后的先验矩阵 |
| `importance_univariate.csv` | 231×50 | 单变量 Spearman 绝对值（4 个缺失指示为 0） |
| `importance_scores.csv` | 227×50 | 六通道加权百分位融合分数 |
| `importance_consensus.csv` | 227×50 | 六通道加权百分位（与 scores 同口径，供热图） |
| `importance_top5_channels.csv` | 1500×11 | 每通道、每维 Top-5 |
| `top10_preliminary.csv` | 500×10 | 216 个单体化合物的初步 Top-10 |
| `top_physicochemical.csv` | 250×10 | 11 个理化指标的融合 Top-5（辅助表） |
| `dim_predictability.csv` | 50×7 | Q1 PLS2 分维指标 + ok/exploratory 门槛 |
| `channel_agreement.csv` | 15×4 | 六通道两两平均 Spearman / Jaccard |
| `enet_params.csv` | 50×4 | 每维 ElasticNet 的 alpha、l1_ratio、非零数 |
| `bootstrap_frequency.csv` | 216×51 | 200 次 bootstrap 的 Top-3 入选频率；行=化合物，列=50 维 |
| `bootstrap_top3.json` | — | 每次 bootstrap、每个维度的 Top-3 化合物 |
| `final_top3.csv` | 150×14 | 最终 Top-3；final_score=0.6×融合+0.4×频率 |
| `method_jaccard.csv` | 15×4 | 六通道两两 Top-3 Jaccard 汇总 |
| `method_jaccard_by_dim.csv` | 750×4 | 六通道两两 Top-3 Jaccard 逐维值 |
| `rule_sensitivity.csv` | 150×4 | 0.6/0.4、纯融合、纯频率三规则的逐维 Jaccard |
| `stability_summary.csv` | 50×6 | 每维 Top-3 平均频率与高/中/低计数 |
| `defect_check.csv` | 5×7 | DMS/Diacetyl/4VG/t2n/Stale hops 与对应化合物的核查 |
| `threshold_check.csv` | 231×11 | 逐特征阈值、观测中位数/95%/最大值、超阈值比例、单位是否可比 |
| `final_top3_rationality.csv` | 150×28 | 最终 Top-3 的化学类别、来源、方向、6.csv 符号、阈值、证据等级 |
| `rationality_summary.csv` | 50×10 | 每维 strong/moderate/weak/insufficient 计数与消费者支持 |
| `external_importance.csv` | 2×5 | 本文 vs 8.xlsx MDI/SHAP 的 Spearman、Top-20 重合 |
| `external_importance_detail.csv` | 227×4 | 每个化合物的本文/MDI/SHAP 重要性 |
| `six_csv_sign.csv` | 150×7 | 最终 Top-3 的 6.csv 符号一致性 |
| `sensory_consistency.csv` | 17×4 | 5.csv 高相关维度对的 Top-3 Jaccard |
| `consumer_support.csv` | 50×4 | 7.csv 消费者描述符支持 |
| `shap_pkg_top_features.csv` | 42×7 | shap 包原生图的 3 个维度 Top-14 特征 |

| `chemical_interpretation.csv` | 50×10 | 每维 Top-3、类别、来源、标志物、支持计数、化学解释、警示 |

| `stability_rationality_joint.csv` | 150×31 | 最终 Top-3 的稳定性×化学证据联合表 |
| `stability_rationality_summary.csv` | 50×18 | 每维联合等级与 A/B/C/D 计数 |

## 口径

- 主图是 kNN 图（k=8），不是固定阈值图；阈值图只用于说明“为什么不用阈值”。
- 4 个 `Total ...` 节点（`esters_sum`、`aroma_hops_sum`、`acids_sum`、`sulfur_sum`）保留在节点表，但不进入图和 Top-3。
- `module_sensory.csv` 的 `fdr` 是 450 次检验统一 BH；不要只看 p。

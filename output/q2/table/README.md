# Q2 表目录

本目录的表由 `src/q2/01_preprocess.ipynb`、`02_graph.ipynb`、`03_importance.ipynb`、`04_stability.ipynb`、`05_rationality.ipynb` 和 `06_shap_pkg.ipynb` 生成，统一 UTF-8 with BOM，便于 Excel 直接打开。

| 编号 | 文件 | 内容 | 关键列 | 结论/用途 | 来源 |
|---|---|---|---|---|---|
| 表 1 | `t01_graph_construction_audit.csv` | 固定阈值图与 kNN 图的连通性对照 | graph、param、n_edges、avg_degree、n_components、n_isolates | 阈值图（平均度 6）有 49 个连通分量、44 个孤立点；kNN 图（k=8）只有 1 个连通分量、0 个孤立点，因此主分析用 kNN | `01_preprocess.ipynb` |
| 表 2 | `t02_node_metadata.csv` | 2.csv 的 231 个节点映射到 1.csv 特征 | node、feature、is_aggregate、feature_type、chemical_class、origin、threshold_mean/median、unit、off_flavors、aging | 231/231 全部映射，无重复；4 个 `Total ...` 标记为 aggregate | `01_preprocess.ipynb` |
| 表 3 | `t03_graph_edges.csv` | kNN 共表达图边表 | source、target、rho、weight | 1336 条边；weight=ρ，供中心性和模块检测使用 | `01_preprocess.ipynb` |
| 表 4 | `t04_graph_nodes.csv` | 节点级图指标 | node、module、weighted_degree、degree、betweenness、pagerank、within_module_weight、within_module_z | 231 行；4 个汇总节点的图指标为空；用于找枢纽和模块核心 | `02_graph.ipynb` |
| 表 5 | `t05_graph_modules.csv` | 模块汇总 | module、size、n_edges、mean_weighted_degree、top_nodes、top_origins、top_classes | 9 个模块，规模 16–37；M02/M07 内部连接最密 | `02_graph.ipynb` |
| 表 6 | `t06_module_sensory.csv` | 模块 eigengene × 50 个感官维度 | module、dimension、rho、p、n、fdr | 9×50=450 行；M03–alcohol（0.746）、M03–body（0.619）、M09–alcohol（−0.531）最强 | `02_graph.ipynb` |
| 表 7 | `t07_module_enrichment_origin.csv` | 模块 × 来源 Fisher 富集 | module、category、n_module、module_size、n_global、global_size、odds_ratio、p、fdr | 判断模块是否显著偏向 Hops/Yeast/Malt/Spices/Wild flora | `02_graph.ipynb` |
| 表 8 | `t08_module_enrichment_class.csv` | 模块 × 化学类别 Fisher 富集 | 同表 7，annotation=chemical_class | 判断模块是否显著偏向酯/醇/萜烯/醛/酮/酚/硫化物等 | `02_graph.ipynb` |
| 表 9 | `t09_graph_null_modularity.csv` | 度保持随机图的零分布 | null_Q | 100 个零分布 Q；观测 Q=0.635，零分布 0.255±0.005，z=70.4，经验 p=0.0099 | `02_graph.ipynb` |
| 表 10 | `t10_knn_sensitivity.csv` | kNN 邻居数敏感性 | k、n_edges、avg_degree、modularity、n_modules、ari_vs_base | k=6/8/10/12；模块数 9/9/9/8，ARI 0.74/1.00/0.72/0.64 | `02_graph.ipynb` |
| 表 11 | `t11_graph_summary.csv` | 图分析关键指标单行汇总 | k、n_nodes、n_edges、avg_degree、n_components、n_isolates、modularity、n_modules、null_mean、null_sd、null_p | 写论文和汇报时直接引用 | `02_graph.ipynb` |
| 表 12 | `t12_dim_predictability.csv` | 50 维的 Q1 PLS2 可信度与门槛 | dimension、set、family、r2、spearman、qwk、gate | 41 维 ok、9 维 exploratory；exploratory 的 Top-3 要标注证据较弱 | `03_importance.ipynb` |
| 表 13 | `t13_channel_agreement.csv` | 六条重要性通道两两一致性 | channel_a、channel_b、mean_spearman、mean_jaccard | XGB-gain 与 SHAP 平均 Spearman 0.70；其余 0.06–0.31，说明需要融合 | `03_importance.ipynb` |
| 表 14 | `t14_importance_top5_channels.csv` | 每个通道、每个维度的 Top-5 | channel、dimension、rank、feature、value、node、module、chemical_class、origin、feature_type | 用于检查单通道是否只靠理化指标；含 11 个理化指标 | `03_importance.ipynb` |
| 表 15 | `t15_top10_preliminary.csv` | 六通道融合后的初步 Top-10 | dimension、rank、feature、node、score、module、chemical_class、origin、feature_type、gate | 只在 216 个单体化合物中提名；最终 Top-3 在 `04_stability.ipynb` 产生 | `03_importance.ipynb` |
| 表 16 | `t16_top_physicochemical.csv` | 理化指标的融合 Top-5 | dimension、rank、feature、node、score、module、chemical_class、origin、feature_type、gate | 辅助解释：pH、色度、苦度、CO₂、糖度等；不进入主 Top-3 | `03_importance.ipynb` |
| 表 17 | `t17_enet_params.csv` | ElasticNet 每维超参数 | dimension、alpha、l1_ratio、n_nonzero | 非零系数中位数 39；`F_esters_flower` 全零，该维按探索性处理 | `03_importance.ipynb` |
| 表 18 | `t18_final_top3.csv` | 最终 Top-3（50 维 × 3） | dimension、rank、feature、node、module、chemical_class、origin、feature_type、final_score、fused_score、boot_freq、stability、raw_rank、gate | 主结果；final_score=0.6×融合+0.4×bootstrap 频率；稳定性高 72/中 58/低 20 | `04_stability.ipynb` |
| 表 19 | `t19_bootstrap_frequency.csv` | 每个化合物、每个维度的 Top-3 入选频率 | 216 行 × 50 列（+feature 列） | 200 次 bootstrap 的频率；每维频率和为 3 | `04_stability.ipynb` |
| 表 20 | `t20_method_jaccard.csv` | 六通道两两 Top-3 Jaccard 汇总 | channel_a、channel_b、mean_jaccard、n_dim | 0.08–0.39；单通道 Top-3 不稳，必须融合 | `04_stability.ipynb` |
| 表 21 | `t21_method_jaccard_by_dim.csv` | 六通道两两 Top-3 Jaccard 逐维值 | channel_a、channel_b、dimension、jaccard | 750 行；用于看哪些维度方法分歧最大 | `04_stability.ipynb` |
| 表 22 | `t22_rule_sensitivity.csv` | 三种 Top-3 规则的逐维 Jaccard | dimension、rule_a、rule_b、jaccard | 0.6/0.4 vs 纯频率 0.950；vs 纯融合 0.850；纯融合 vs 纯频率 0.814 | `04_stability.ipynb` |
| 表 23 | `t23_stability_summary.csv` | 每维 Top-3 的平均频率与高/中/低计数 | dimension、mean_freq、n_high、n_medium、n_low、gate | `F_esters_ethac` 0.933、`alcohol` 0.875 最稳；`F_esters_flower` 0.430、`dms` 0.458 最弱 | `04_stability.ipynb` |
| 表 24 | `t24_defect_check.csv` | 已知“化合物—缺陷维度”对应关系核查 | dimension、compound、rho_label、in_top3、top3_rank、final_rank、boot_freq | 只有 `X4vg` 命中 4-vinylguaiacol；`dms`/`diacetyl`/`t2n`/`stale_hops` 未命中，05 要标注化学证据不足 | `04_stability.ipynb` |
| 表 25 | `t25_final_top3_rationality.csv` | 最终 Top-3 的化学注释与证据等级 | dimension、rank、feature、node、module、chemical_class、origin、final_score、boot_freq、stability、gate、rho_label、rho6_csv、sign_agree_6csv、threshold_median、threshold_unit、obs_unit、obs_median、obs_p95、obs_max、exceed_rate、comparable、unit_note、known_marker、marker_match、support、rationale | 150 条；strong 24/ moderate 32/ weak 41/ insufficient 53 | `05_rationality.ipynb` |
| 表 26 | `t26_rationality_summary.csv` | 每维证据等级计数与消费者支持 | dimension、n_strong、n_moderate、n_weak、n_insufficient、n_threshold、n_known、category、rho、q_value | 用于看哪些维度化学证据强/弱 | `05_rationality.ipynb` |
| 表 27 | `t27_external_importance.csv` | 8.xlsx MDI/SHAP 外部重要性一致性 | reference、n、spearman、p、top20_overlap | MDI 0.373、SHAP 0.385；Top-20 重合均 0.25 | `05_rationality.ipynb` |
| 表 28 | `t28_external_importance_detail.csv` | 227 个化合物的本文/ MDI/ SHAP 重要性 | feature、ours、mdi、shap | 用于画图 14 和复核 | `05_rationality.ipynb` |
| 表 29 | `t29_six_csv_sign.csv` | 最终 Top-3 的 6.csv 符号一致性 | dimension、rank、feature、node、rho_label、rho6_csv、sign_agree_6csv | 124 条可映射，符号一致率 100%；但 6.csv 与 1.csv 同源，不算独立验证 | `05_rationality.ipynb` |
| 表 30 | `t30_sensory_consistency.csv` | 5.csv 高相关维度对的 Top-3 Jaccard | dimension_a、dimension_b、rho_sensory、jaccard_top3 | 17 对，平均 0.488，范围 0.2–1.0 | `05_rationality.ipynb` |
| 表 31 | `t31_consumer_support.csv` | 7.csv 消费者描述符支持 | dimension、category、rho、q_value | 标签层外部支持，不是化合物验证 | `05_rationality.ipynb` |
| 表 32 | `t32_shap_pkg_top_features.csv` | shap 包原生图的 3 维 Top-14 特征 | dimension、rank、feature、node、mean_abs_shap、shap_value_corr、direction | alcohol 前三是 Ethanol/Caloric value/CO₂；A_hops_citrus 前三是 Protein/CO₂/Citronellol；X4vg 前三是 Terpinyl acetate/4VG/Isoamyl lactate | `06_shap_pkg.ipynb` |

| 表 33 | `t33_chemical_interpretation.csv` | 50 维的化学解释表 | dimension、top3、chemical_classes、origins、marker_hits、support_counts、auxiliary_top1、auxiliary_score、chemistry_note、caveat | 每维一段“为什么是这些 + 证据强弱/哪里不成立”；缺陷维度明确写“不能作为化学解释” | `05_rationality.ipynb` |

| 表 34 | `t34_stability_rationality_joint.csv` | 150 条 Top-3 的稳定性×化学证据联合表 | dimension、rank、feature、node、final_score、boot_freq、stability、support、joint_verdict、marker_match、rho_label、exceed_rate | A 52 / B 78 / C 4 / D 16；每条都有联合判定 | `05_rationality.ipynb` |
| 表 35 | `t35_stability_rationality_summary.csv` | 50 维的联合汇总 | dimension、mean_freq、n_high/n_medium/n_low、n_strong/n_moderate/n_weak/n_insufficient、n_A/n_B/n_C/n_D、joint_level、gate | 联合等级 高 16 / 中 14 / 低 20 | `05_rationality.ipynb` |

## 口径提醒

- `t02` 中 4 个 `is_aggregate=True` 的节点是 `esters_sum`、`aroma_hops_sum`、`acids_sum`、`sulfur_sum`，不参与建图和 Top-3。
- `t06` 的 `fdr` 是 9 个模块 × 50 个维度共 450 次检验的 BH-FDR；不要只看 p。
- `t04` 的 `betweenness` 用 `distance=1/|ρ|` 和 k=100 近似采样；数值用于排序，不用于精确比较。

# Q2 表目录

本目录的表由 `src/q2/01_preprocess.ipynb`、`02_graph.ipynb` 和 `03_importance.ipynb` 生成，统一 UTF-8 with BOM，便于 Excel 直接打开。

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

## 口径提醒

- `t02` 中 4 个 `is_aggregate=True` 的节点是 `esters_sum`、`aroma_hops_sum`、`acids_sum`、`sulfur_sum`，不参与建图和 Top-3。
- `t06` 的 `fdr` 是 9 个模块 × 50 个维度共 450 次检验的 BH-FDR；不要只看 p。
- `t04` 的 `betweenness` 用 `distance=1/|ρ|` 和 k=100 近似采样；数值用于排序，不用于精确比较。

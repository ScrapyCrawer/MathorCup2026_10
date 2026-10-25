# Q2 图目录

本目录的图由 `src/q2/02_graph.ipynb`、`03_importance.ipynb` 和 `04_stability.ipynb` 生成，300 dpi PNG + SVG；标题统一放在图下方，使用名词短语。

| 编号 | 文件 | 图题 | 内容 | 结论 | 来源 |
|---|---|---|---|---|---|
| 图 1 | `f01_coexpression_network.png` | 化合物共表达网络结构（颜色=模块，大小=加权度） | 227 个化合物/理化节点，k=8 kNN 图，1336 条边；颜色为 Louvain 模块，节点大小为加权度；标注 M01–M09 模块编号 | 网络呈明显模块化；M02/M05（酒花萜烯/萜醇）、M03/M07（酵母酯类/醇类）、M09（高级醇）在空间上分开 | `02_graph.ipynb` 第 6 节 |
| 图 2 | `f02_correlation_heatmap.png` | 按模块排序的化合物相关矩阵 | 227×227 Spearman 相关矩阵，按模块、模块内加权度排序；红正蓝负 | 模块内部相关高、模块之间相关低，块状结构与 Louvain 划分一致 | `02_graph.ipynb` 第 6 节 |
| 图 3 | `f03_module_sensory_heatmap.png` | 模块特征值与感官维度相关性 | 9 个模块 × 50 个感官维度的 Spearman ρ；显著性见 `t06_module_sensory.csv` 的 BH-FDR | M03 与 alcohol（ρ=0.746）、body（0.619）最强正相关；M09 与 alcohol（−0.531）、body（−0.486）负相关；M04 与 lactic（0.469）、acidity（0.448）正相关；M02 与 bitterness（0.400）正相关 | `02_graph.ipynb` 第 3 节 |
| 图 4 | `f04_module_origin.png` | 模块的化合物来源构成 | 每个模块的节点按 8.xlsx `origin_paper` 来源堆叠 | M01/M02/M05 以 Hops 为主；M03/M07 以 Yeast 为主；M06 以 Malt 为主；M04 为 Yeast/Hops/Wild flora 混合 | `02_graph.ipynb` 第 4 节 |
| 图 5 | `f05_knn_sensitivity.png` | 共表达图邻居数敏感性 | k=6/8/10/12 下的模块度 Q 与模块数；左图 Q，右图模块数 | k=6/8/10 都得到 9 个模块，相对 k=8 的 ARI 为 0.74/1.00/0.72；k=12 降为 8 个模块，ARI 0.64；模块结构对 k 不敏感 | `02_graph.ipynb` 第 5 节 |
| 图 6 | `f06_hub_nodes.png` | 共表达网络枢纽化合物 | 加权度前 15 的节点，括号内为模块编号 | 枢纽以酯类（Isopentyl hexanoate、Pentyl octanoate）、酒花萜醇（Epicubenol、Nerol oxide）和 Ethyl phenylacetate 为主，集中在 M07/M02/M04 | `02_graph.ipynb` 第 6 节 |
| 图 7 | `f07_global_importance_heatmap.png` | 跨维度共识最高的 20 个化合物 | 50 个感官维度 × 跨通道共识最高的 20 个化合物；值为六通道加权百分位 | 乙醇、乙酸乙酯、乙酸异戊酯、里那醇、香叶醇等在多维上靠前；用于看“通用”关键化合物，不替代逐维 Top-3 | `03_importance.ipynb` 第 6 节 |
| 图 8 | `f08_channel_agreement.png` | 六条重要性通道的一致性 | 6×6 平均 Spearman 热图；对角为 1 | XGB-gain 与 XGB-SHAP 为 0.70；线性/稀疏/先验/单变量之间 0.06–0.31，说明单通道不稳，融合是必要的 | `03_importance.ipynb` 第 6 节 |
| 图 9 | `f09_predictability.png` | 50 个感官维度的可信度 | Q1 PLS2 的逐维 Spearman；蓝色 `ok`，红色 `exploratory`；虚线 0.2 | alcohol、bitternes、body 最高；coriander、clove、A_esters_flower 等 9 维证据较弱 | `03_importance.ipynb` 第 6 节 |

| 图 10 | `f10_method_jaccard_top3.png` | 六条通道 Top-3 集合一致性 | 6×6 平均 Top-3 Jaccard 热图 | 两两 0.08–0.39；单通道 Top-3 分歧大，融合+稳定性是必要的 | `04_stability.ipynb` 第 6 节 |
| 图 11 | `f11_rule_sensitivity.png` | 三种 Top-3 规则的敏感性 | 0.6/0.4、纯融合、纯频率三套规则的 Top-3 Jaccard | 0.6/0.4 vs 纯频率 0.95、vs 纯融合 0.85、纯融合 vs 纯频率 0.81；主结果接近频率优先 | `04_stability.ipynb` 第 6 节 |
| 图 12 | `f12_stability_summary.png` | 50 个感官维度的 Top-3 稳定性 | 每维最终 Top-3 的平均 bootstrap 频率；蓝≥0.7、橙 0.4–0.7、红<0.4 | `F_esters_ethac`、`alcohol`、`bitternes` 最稳；`dms`、`F_esters_flower` 最弱 | `04_stability.ipynb` 第 6 节 |

## 读图提醒

- 图 1 的颜色只表示模块，不表示化学类别；化学类别见图 4 和 `t05_graph_modules.csv`。
- 图 3 的相关是“模块 eigengene 与感官维度”的相关，不是单个化合物与感官维度的相关；单化合物证据见 `03_importance.ipynb` 的 `t14`/`t15`。
- 图 5 的 ARI 是相对 k=8 基准划分的调整兰德指数；k=8 时 ARI=1 是定义使然。
- 图 7 的共识百分位是“通道内排名”的平均，不是原始系数；不同通道的绝对尺度不可直接比较。
- 图 9 的 `exploratory` 不是“没有结果”，而是“Q1 预测能力弱，Top-3 只能作探索性结论”。

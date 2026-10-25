# Q2 图目录

本目录的图由 `src/q2/02_graph.ipynb` 生成，300 dpi PNG + SVG；标题统一放在图下方，使用名词短语。

| 编号 | 文件 | 图题 | 内容 | 结论 | 来源 |
|---|---|---|---|---|---|
| 图 1 | `f01_coexpression_network.png` | 化合物共表达网络结构（颜色=模块，大小=加权度） | 227 个化合物/理化节点，k=8 kNN 图，1336 条边；颜色为 Louvain 模块，节点大小为加权度；标注 M01–M09 模块编号 | 网络呈明显模块化；M02/M05（酒花萜烯/萜醇）、M03/M07（酵母酯类/醇类）、M09（高级醇）在空间上分开 | `02_graph.ipynb` 第 6 节 |
| 图 2 | `f02_correlation_heatmap.png` | 按模块排序的化合物相关矩阵 | 227×227 Spearman 相关矩阵，按模块、模块内加权度排序；红正蓝负 | 模块内部相关高、模块之间相关低，块状结构与 Louvain 划分一致 | `02_graph.ipynb` 第 6 节 |
| 图 3 | `f03_module_sensory_heatmap.png` | 模块特征值与感官维度相关性 | 9 个模块 × 50 个感官维度的 Spearman ρ；显著性见 `t06_module_sensory.csv` 的 BH-FDR | M03 与 alcohol（ρ=0.746）、body（0.619）最强正相关；M09 与 alcohol（−0.531）、body（−0.486）负相关；M04 与 lactic（0.469）、acidity（0.448）正相关；M02 与 bitterness（0.400）正相关 | `02_graph.ipynb` 第 3 节 |
| 图 4 | `f04_module_origin.png` | 模块的化合物来源构成 | 每个模块的节点按 8.xlsx `origin_paper` 来源堆叠 | M01/M02/M05 以 Hops 为主；M03/M07 以 Yeast 为主；M06 以 Malt 为主；M04 为 Yeast/Hops/Wild flora 混合 | `02_graph.ipynb` 第 4 节 |
| 图 5 | `f05_knn_sensitivity.png` | 共表达图邻居数敏感性 | k=6/8/10/12 下的模块度 Q 与模块数；左图 Q，右图模块数 | k=6/8/10 都得到 9 个模块，相对 k=8 的 ARI 为 0.74/1.00/0.72；k=12 降为 8 个模块，ARI 0.64；模块结构对 k 不敏感 | `02_graph.ipynb` 第 5 节 |
| 图 6 | `f06_hub_nodes.png` | 共表达网络枢纽化合物 | 加权度前 15 的节点，括号内为模块编号 | 枢纽以酯类（Isopentyl hexanoate、Pentyl octanoate）、酒花萜醇（Epicubenol、Nerol oxide）和 Ethyl phenylacetate 为主，集中在 M07/M02/M04 | `02_graph.ipynb` 第 6 节 |

## 读图提醒

- 图 1 的颜色只表示模块，不表示化学类别；化学类别见图 4 和 `t05_graph_modules.csv`。
- 图 3 的相关是“模块 eigengene 与感官维度”的相关，不是单个化合物与感官维度的相关；单化合物证据在下一步 `03_importance.ipynb`。
- 图 5 的 ARI 是相对 k=8 基准划分的调整兰德指数；k=8 时 ARI=1 是定义使然。

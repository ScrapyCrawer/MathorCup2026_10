# Q2 中间数据说明

本目录是 `src/q2/01_preprocess.ipynb` 和 `src/q2/02_graph.ipynb` 的完整中间结果；论文/交付用的表在 `output/q2/table/`，两边的同名文件内容一致。

| 文件 | 行×列 | 说明 |
|---|---|---|
| `node_metadata.csv` | 231×11 | 2.csv 节点 → 1.csv 特征映射；含 `is_aggregate`、`feature_type`、`chemical_class`、`origin`、阈值、单位、异味/陈化方向 |
| `graph_construction_audit.csv` | 2×6 | 固定阈值图（τ=0.485，平均度 6）vs kNN 图（k=8）的边数、连通分量、孤立点 |
| `graph_basic.csv` | 7×2 | k、节点数、边数、平均度、连通分量、孤立点、审计用 τ |
| `graph_edges.csv` | 1336×4 | kNN 图边表：`source`、`target`、`rho`、`weight` |
| `graph_nodes.csv` | 231×12 | 节点级指标：模块、加权度、度、介数、PageRank、模块内度与 z 分数；4 个汇总节点指标为空 |
| `graph_modules.csv` | 9×7 | 模块规模、内部边数、平均加权度、枢纽节点、主要来源/类别 |
| `module_sensory.csv` | 450×6 | 9 个模块 × 50 个感官维度的 Spearman ρ、p、n、BH-FDR |
| `module_eigengene.csv` | 250×9 | 每个模块第一主成分（eigengene），索引为 `beer` |
| `module_enrichment_origin.csv` | 长表 | 模块 × `origin_paper` 的 Fisher 精确检验 |
| `module_enrichment_class.csv` | 长表 | 模块 × `chemical_class` 的 Fisher 精确检验 |
| `graph_null_modularity.csv` | 100×1 | 度保持随机图的零分布 Q |
| `knn_sensitivity.csv` | 4×6 | k=6/8/10/12 的边数、平均度、模块度、模块数、ARI |
| `graph_summary.json` | — | 图分析关键指标、Top 枢纽、Top 模块-感官对、k 敏感性 |

## 口径

- 主图是 kNN 图（k=8），不是固定阈值图；阈值图只用于说明“为什么不用阈值”。
- 4 个 `Total ...` 节点（`esters_sum`、`aroma_hops_sum`、`acids_sum`、`sulfur_sum`）保留在节点表，但不进入图和 Top-3。
- `module_sensory.csv` 的 `fdr` 是 450 次检验统一 BH；不要只看 p。

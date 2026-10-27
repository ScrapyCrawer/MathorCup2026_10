# Q3 图目录

本目录的图由 `src/q3/01_preprocess.ipynb` 与 `src/q3/02_generate.ipynb` 生成，300 dpi PNG + SVG；图题放在图下方。

| 编号 | 文件 | 图题 | 内容 | 结论 |
|---|---|---|---|---|
| 图 1 | `f01_style_counts.png` | 22 个风格的样本量 | 横向条形图；深色主风格、浅色探索性；虚线 n=8 | Blond 31、Tripel 28；6 个小风格 3–7 条 |
| 图 2 | `f02_pca_scree.png` | PCA 碎石图与累计解释方差 | 前 70 个主成分的单/累计方差；标 k=20 与 k=61 | k=20 累计 62.7%；85% 需要 k=61 |
| 图 3 | `f03_defect_exceedance.png` | 主缺陷的超阈率 | 真实、compliant、fidelity 三组横向条形图 | compliant 全部压到 0；fidelity 保留真实风格缺陷水平 |
| 图 4 | `f04_key_distributions.png` | 关键化合物的真实与保真生成分布 | 4 风格 × 4 化合物的 boxplot（log10，fidelity） | 用于看分布形状；compliant 的 DMS/H2S 截断见图 3；Kriek 4VG 真实值在检测下限，箱体会退化成线 |

## 阅读提示

- 图 2 的 k=20 是主方案候选，不是 85% 方差对应的 k；85% 对应 k=61，放敏感性。
- 图 3 的 compliant 是阈值干预版，不是“真实风格完全复现”；fidelity 才是保真对照。
- 图 4 用 fidelity 看分布形状；Kriek 4VG 真实只有 1 个唯一值 -2.013，Pils/Lager 4VG 只有 3 个唯一值，箱线图呈线/薄箱是数据本身，不是 bug。

## 第三步：生成质量

| 编号 | 文件 | 图题 | 内容 | 结论 |
|---|---|---|---|---|
| 图 5 | `f05_fidelity_holdout.png` | 留出集分布保真 | 16 个主风格的归一化 Wasserstein 与 MMD，compliant/fidelity 对比 | 逐风格看约束对分布的影响 |
| 图 6 | `f06_style_classifier.png` | 风格分类目标概率 | 16 风格 × 2 版本的目标风格平均概率 | CV 宏 F1 0.484；值越高越像目标风格 |
| 图 7 | `f07_sensory_diff.png` | 感官画像绝对差 | 16 主风格 × 50 维的合成-真实均值差 | 找出画像偏差最大的维度 |

## 第四步：迁移

| 编号 | 文件 | 图题 | 内容 | 结论 |
|---|---|---|---|---|
| 图 8 | `f08_migration_probability.png` | 逐样本目标风格概率 | 每个点是一条 Pils/Lager 样本，橙色=迁移前、蓝色=迁移后，灰色线连接同一样本 | 迁移前全部接近 0；均值平移约 0.36、仿射约 0.55 |
| 图 9 | `f09_migration_defects.png` | 逐样本缺陷浓度前后对比 | 每个点是一条源样本；横轴源/neutral/strict，虚线为阈值 | strict 被压到阈值或保持源值；neutral 可升到阈值 |
| 图 10 | `f10_migration_sensory.png` | 迁移前后感官变化 | 5 个关键维度 × 4 方法/风险 | alcohol/body 明显向 Tripel 移动 |

## 第五步：风味指纹

| 编号 | 文件 | 图题 | 内容 | 结论 |
|---|---|---|---|---|
| 图 11 | `f11_fingerprint_heatmap.png` | 风格指纹热图 | 22 风格 × Top-10 高频化合物的 log2FC | 风格间方向/强度差异明显 |
| 图 12 | `f12_style_dims.png` | 风格相关感官维度 | 22 风格 × 25 个高区分度的 Cohen's d | 给 Q2 Top-3 映射提供依据 |
| 图 13 | `f13_fingerprint_stability.png` | 指纹稳定性 | 敏感性场景 + bootstrap Jaccard | 主风格大多在 0.5–0.8 |

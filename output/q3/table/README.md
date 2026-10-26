# Q3 表目录

本目录的表由 `src/q3/01_preprocess.ipynb` 生成，统一 UTF-8 with BOM。

| 编号 | 文件 | 内容 | 关键结论 |
|---|---|---|---|
| 表 1 | `t01_style_summary.csv` | 22 风格样本量、主/探索性、训练/留出数 | 主风格 16 个；Blond 31、Tripel 28、Strong ale 18 最多；小风格 3–7 条 |
| 表 2 | `t02_feature_groups.csv` | 231 特征的分组、类别、来源、阈值、缺陷标记 | 216 化合物 + 11 理化 + 4 汇总；4 个汇总不做硬加总 |
| 表 3 | `t03_defect_constraints.csv` | 主/辅缺陷阈值、单位、log10 上界、真实超阈率 | DMS 62.4%、H2S 92.0%；t2n 无阈值 |
| 表 4 | `t04_pca_variance.csv` | 每个 k 的单个/累计解释方差 | k=20 累计 62.7%；k=61 为 85.2% |
| 表 5 | `t05_style_split.csv` | 每款酒的风格、train/holdout、cv_scheme | 主风格 30% 留出；小风格 `loo` 池 |
| 表 6 | `t06_defect_style_baseline.csv` | 缺陷 × 风格的观测中位数/95%/超阈率 | 用于第二步按风格设缺陷上限 |

## 口径提醒

- `t03` 的 `log10_threshold_median` 已换算到 `10**chemistry_log10` 的尺度。
- `t03` 的 `real_exceed_rate` 是全样本超阈率，不是某个风格。
- `t02` 的 `is_defect` 只标主/辅缺陷；其他化合物仍参与生成。

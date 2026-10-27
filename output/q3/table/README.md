# Q3 表目录

本目录的表由 `src/q3/01_preprocess.ipynb` 与 `src/q3/02_generate.ipynb` 生成，统一 UTF-8 with BOM。

| 编号 | 文件 | 内容 | 关键结论 |
|---|---|---|---|
| 表 1 | `t01_style_summary.csv` | 22 风格样本量、主/探索性、训练/留出数 | 主风格 16 个；小风格 3–7 条 |
| 表 2 | `t02_feature_groups.csv` | 231 特征分组、类别、来源、阈值、缺陷标记 | 216 化合物 + 11 理化 + 4 汇总 |
| 表 3 | `t03_defect_constraints.csv` | 主/辅缺陷阈值、log10 上界、真实超阈率 | DMS 62.4%、H2S 92.0%；t2n 无阈值 |
| 表 4 | `t04_pca_variance.csv` | 每个 k 的单个/累计解释方差 | k=20 累计 62.7%；k=61 为 85.2% |
| 表 5 | `t05_style_split.csv` | 每款酒的风格、train/holdout、cv_scheme | 主风格 30% 留出；小风格 `loo` 池 |
| 表 6 | `t06_defect_style_baseline.csv` | 缺陷 × 风格的观测中位数/95%/超阈率 | 用于第二步按风格设缺陷上限 |
| 表 7 | `t07_generator_params.csv` | 每风格训练数、收缩参数、协方差方法 | 4 个风格用 Ledoit-Wolf，其余全局协方差 |
| 表 8 | `t08_synthetic_profiles.csv` | 22 风格 × 200 条 × 2 版本合成谱 | 231 列，无 NaN |
| 表 9 | `t09_constraint_audit.csv` | 逐风格/版本/缺陷的 cap、超阈数、位移 | `compliant` 最终超阈 0 |
| 表 10 | `t10_aggregate_audit.csv` | 4 个汇总列生成 vs 真实风格 | 不做硬加总，只报均值/95% 差异 |

## 口径提醒

- `t03` 的 `log10_threshold_median` 已换算到 `10**chemistry_log10` 的尺度。
- `t08` 的 `version` 为 `compliant` / `fidelity`；主结果用 `compliant`。
- `t09` 的 `n_final_over` 是相对 cap，`final_over_threshold` 是相对真实阈值。

## 第三步：生成质量与感官

| 编号 | 文件 | 内容 | 关键结论 |
|---|---|---|---|
| 表 11 | `t11_fidelity_metrics.csv` | 全真实样本 vs 合成谱：Wasserstein/MMD/energy | 逐风格、逐版本 |
| 表 12 | `t12_holdout_metrics.csv` | 主风格 30% 留出 vs 合成谱 | 留出集是主评价 |
| 表 13 | `t13_style_classifier_metrics.csv` | 目标风格概率、熵、CV | CV 宏 F1 0.484 |
| 表 14 | `t14_sensory_validation.csv` | 逐风格/版本/维度的真实 vs 合成 | 50 维连续 z |
| 表 15 | `t15_sensory_scores_synthetic.csv` | 8800 条合成谱的 50 维预测 | 供迁移/指纹复用 |
| 表 16 | `t16_sensory_profile.csv` | 真实/合成均值画像 | 每风格/版本 |
| 表 17 | `t17_sensory_summary.csv` | 每风格/版本的平均绝对差 | compliant 0.218 |
| 表 18 | `t18_scorer_metrics.csv` | 打分器留出 R²/Spearman | 模型预测，不是实测 |

## 第四步：跨风格迁移

| 编号 | 文件 | 内容 | 关键结论 |
|---|---|---|---|
| 表 19 | `t19_migration_pairs.csv` | 44 条迁移谱（11 源 × 2 方法 × 2 风险） | 231 列 log10 |
| 表 20 | `t20_migration_defect.csv` | 逐样本/缺陷的风险与浓度变化 | 风险增加 0 |
| 表 21 | `t21_migration_classifier.csv` | 迁移前后 P(Tripel) | 均值平移 0.361 |
| 表 22 | `t22_migration_sensory.csv` | 迁移前后 50 维连续 z | 供画像变化分析 |
| 表 23 | `t23_migration_metrics.csv` | 方法/风险汇总 | 见上 |

## 第五步：风味指纹

| 编号 | 文件 | 内容 | 关键结论 |
|---|---|---|---|
| 表 24 | `t24_fingerprint_full.csv` | 22 风格 × 216 化合物的三路证据 | 全量指纹 |
| 表 25 | `t25_fingerprint_top10.csv` | 每风格 Top-10 | 主风格平均 Jaccard 0.666 |
| 表 26 | `t26_fingerprint_dims.csv` | 每风格正向 top 5 感官维度 | 用于 Q2 Top-3 映射 |
| 表 27 | `t27_fingerprint_stability.csv` | bootstrap top-10 Jaccard / rank ρ | 逐风格稳定性 |
| 表 28 | `t28_fingerprint_sensitivity.csv` | 权重/Q2/维度/合成 FC | 见敏感性结论 |

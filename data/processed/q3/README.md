# Q3 中间数据说明（完整五步）

生成脚本：`src/q3/01_preprocess.ipynb`、`src/q3/02_generate.ipynb`、`src/q3/03_validate.ipynb`、`src/q3/04_migration.ipynb`、`src/q3/05_fingerprint.ipynb`

## 文件

| 文件 | 行×列 | 说明 |
|---|---|---|
| `style_summary.csv` | 22×7 | 22 风格样本量、主/探索性、训练/留出数 |
| `style_split.csv` | 250×5 | 每款酒的风格、角色、split、cv_scheme |
| `feature_groups.csv` | 231×23 | 231 特征分组、化学类别、来源、缺陷标记、阈值 |
| `defect_constraints.csv` | 11×15 | 主/辅缺陷阈值、log10 上界、真实超阈率 |
| `defect_style_baseline.csv` | 242×7 | 缺陷 × 风格的观测中位数/95%/超阈率 |
| `marginal_params.csv` | 231×15 | 逐特征缺失、分位、偏度、峰度、重复值 |
| `pca_variance.csv` | 231×4 | 每个 k 的解释方差比例与累计 |
| `pca_loadings.csv` | 231×21 | 主 k=20 的描述性载荷 |
| `pca_scores.csv` | 250×21 | 主 k=20 的描述性得分 |
| `synthetic_profiles.csv` | 8800×234 | 22 风格 × 200 条 × 2 版本 |
| `generator_params.csv` | 22×14 | 每风格训练数、收缩、协方差方法 |
| `constraint_audit.csv` | 484×14 | 逐风格/版本/缺陷的 cap、超阈数、位移 |
| `aggregate_audit.csv` | 176×9 | 4 个汇总列生成 vs 真实风格 |
| `train_imputation.csv` | 231×4 | 训练折中位数与 1/99% 分位 |
| `style_means_pca.csv` | 22×21 | 每风格 PCA 空间收缩均值 |
| `q3_setup.json` | — | Q3 主配置 |

## 关键数字

- 231 个特征：216 化合物 + 11 理化 + 4 汇总。
- 主风格 16 类，小风格 6 类；主风格 30% 留出。
- 生成：22 风格 × 200 条 × 2 版本 = 8800 行，231 列，无 NaN。
- PCA k=20；训练样本 185 条。
- `compliant` 缺陷最终超阈总数：0。
- `fidelity` 缺陷最终超阈总数：7225。

## 口径

- 训练折内中位数插补；主风格只用 70% train，小风格全部 train。
- 风格均值收缩 `κ=10`；协方差 n≥10 用 Ledoit-Wolf，否则全局协方差。
- 独立残差正态补回；这是小样本近似。
- `compliant` 缺陷 ≤ min(风格 p95, log10 阈值)；`fidelity` 只截断 1%–99%。
- 4 个汇总列不做硬加总，只做均值/方向审计。

## 第三步新增

| 文件 | 行×列 | 说明 |
|---|---|---|
| `fidelity_metrics.csv` | 44×12 | 全真实样本 vs 合成谱：Wasserstein/MMD/energy |
| `holdout_metrics.csv` | 32×12 | 主风格 30% 留出 vs 合成谱 |
| `style_classifier_metrics.csv` | 32×10 | 目标风格概率、熵、预测命中率、CV |
| `classifier_cv.csv` | 5×3 | 真实数据 5 折 CV |
| `sensory_scores_synthetic.csv` | 8800×53 | 合成谱的 50 维连续 z |
| `sensory_validation.csv` | 2200×10 | 逐风格/版本/维度的真实 vs 合成 |
| `sensory_profile.csv` | 2200×8 | 真实/合成均值画像 |
| `sensory_summary.csv` | 44×6 | 每风格/版本的平均绝对差 |
| `scorer_metrics.csv` | 50×4 | 打分器在留出真实样本上的 R²/Spearman |

## 第三步关键数字

- 留出集归一化 Wasserstein 中位数：compliant 0.962，fidelity 0.966。
- 留出集 MMD：compliant 0.315，fidelity 0.310。
- 风格分类 CV 宏 F1：0.484；合成谱目标风格概率均值：compliant 0.451，fidelity 0.454。
- 感官打分器留出宏平均 R²：0.161，Spearman：0.383。
- 感官画像平均绝对差：compliant 0.218，fidelity 0.219。

## 第四步新增

| 文件 | 行×列 | 说明 |
|---|---|---|
| `migration_pairs.csv` | 44×234 | 11 条源样本 × 2 方法 × 2 风险模式 |
| `migration_defect.csv` | 484×12 | 逐样本/缺陷的源值、cap、迁移值、风险 |
| `migration_classifier.csv` | 44×5 | 迁移前后目标风格概率 |
| `migration_sensory.csv` | 2200×6 | 迁移前后 50 维连续 z |
| `migration_metrics.csv` | 4×16 | 方法/风险汇总 |

## 第四步关键数字

- 源样本：11 条 Pils/Lager；目标：Tripel。
- 均值平移：P(Tripel) 0.006 → 0.361。
- 仿射：P(Tripel) 0.006 → 0.545。
- 风险增加条数：全部方法/风险模式均为 0。
- strict 版浓度上升条数：0；neutral 版允许升到阈值，见 `migration_defect.csv`。

## 第五步新增

| 文件 | 行×列 | 说明 |
|---|---|---|
| `fingerprint_full.csv` | 4752×12 | 22 风格 × 216 化合物的三路证据 |
| `fingerprint_top10.csv` | 220×12 | 每风格 Top-10 |
| `fingerprint_dims.csv` | 110×4 | 每风格正向 top 5 感官维度 |
| `fingerprint_stability.csv` | 22×6 | 风格内 bootstrap top-10 Jaccard |
| `fingerprint_sensitivity.csv` | 7×5 | 权重/Q2/维度/真实-合成 FC |

## 第五步关键数字

- 主风格指纹：0.40 log2FC + 0.35 SHAP + 0.25 Q2；小风格：0.60 log2FC + 0.40 Q2。
- 主风格 Top-10 平均 bootstrap Jaccard：0.666。
- 敏感性最低场景：synthetic_fc，Jaccard 0.508。
- 合成 FC vs 真实 FC：top-10 Jaccard 0.508。

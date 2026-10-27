# 问题 3：风格条件化合物谱生成、迁移与风味指纹

## 当前进度

已完成 Q3 五步：**数据预审 → 风格条件生成 → 生成质量验证 → 跨风格迁移 → 风味指纹与敏感性**。

| 步骤 | 文件 | 状态 |
|---|---|---|
| 数据预审、风格划分、缺陷约束、PCA | `src/q3/01_preprocess.ipynb` | 已完成 |
| 风格条件生成与约束投影 | `src/q3/02_generate.ipynb` | 已完成 |
| 感官画像与生成质量验证 | `src/q3/03_validate.ipynb` | 已完成 |
| Pils/Lager→Tripel 迁移 | `src/q3/04_migration.ipynb` | 已完成 |
| 风味指纹与敏感性 | `src/q3/05_fingerprint.ipynb` | 已完成 |

## 数据流

```
1.csv / 8.xlsx ─┐
Q1 化学矩阵 ─────┼→ 01_preprocess → style_split / feature_groups / defect_constraints / PCA
Q2 节点/阈值/Top-3 ┘                              │
                                                 ↓
                          02_generate → synthetic_profiles / constraint_audit
                                                 │
                                                 ↓
                          03_validate → fidelity / holdout / classifier / sensory
                                                 │
                                                 ↓
                          04_migration → Pils/Lager→Tripel
                                                 │
                                                 ↓
                          05_fingerprint → 三路证据 + bootstrap + 敏感性
```

## 关键结论（数据与口径）

- 250 款酒、22 个风格；主风格 16 个（n≥8），小风格 6 个（n=3–7）。
- 主风格按风格内 30% 留出：185 条训练、65 条留出；小风格全部标 `loo` 池。
- 231 个特征 = 216 化合物 + 11 理化 + 4 汇总。
- 4 个汇总列不做硬加总：`esters_sum` 与 67 个酯类分项的 log 相关只有 0.358，不是同尺度直接求和。
- 缺陷主项：DMS、H2S、双乙酰、4VG、t2n、α-葎草烯；t2n 在 8.xlsx 中没有阈值。
- 真实超阈率：DMS 62.4%、H2S 92.0%、X4VG 7.2%、双乙酰 0.8%、α-葎草烯 0%。

## 关键结论（生成与约束）

- 生成 22 风格 × 200 条 × 2 版本 = **8800 条** 231 维 log10 谱，无 NaN。
- 主方案 `compliant`：缺陷最终超阈总数 **0**；`fidelity` 为保真对照（7225）。
- 生成模型：经验 Copula + PCA(k=20) + 风格均值/协方差收缩 + 独立残差。
- PCA 主 k=20，累计解释方差 62.7%；85% 方差需要 k=61，只作敏感性。
- 协方差：n≥10 的风格用 Ledoit-Wolf，小风格退化为全局协方差。
- 4 个汇总列只做均值/方向审计，不做硬加总约束。

## 关键结论（生成质量）

- 全真实样本对比：归一化 Wasserstein 中位数 0.340，RBF MMD 0.137。
- 主风格 30% 留出对比：Wasserstein 0.962，MMD 0.315。
- 留出集只有 2–9 条，Wasserstein/MMD 方差很大；`Low/No alcohol`、`Fruitbeer` 等不宜单独下结论。
- 风格分类器只用真实数据训练，5 折 CV 宏 F1 **0.484**、准确率 **0.574**。
- 合成谱目标风格概率均值：compliant **0.451**、fidelity **0.454**；随机猜 16 类是 0.0625，说明有风格信号但不是“完全以假乱真”。
- 感官打分器在留出真实样本上：宏平均 R² **0.161**、Spearman **0.383**。
- 合成 vs 留出真实感官画像：平均绝对差 **0.218**。

## 关键结论（Pils/Lager→Tripel）

- 源样本 11 条 Pils/Lager；目标 Tripel 训练样本 20 条。
- P(Tripel)：迁移前 0.006。
  - 均值平移：0.006 → **0.361**；
  - 仿射：0.006 → **0.545**。
- Mahalanobis 到 Tripel：5.879 → 均值平移 3.901 / 仿射 3.241。
- 缺陷“超阈风险增加”条数：所有方法/风险模式均为 **0**。
- `strict` 版浓度上升条数：**0**；`neutral` 版允许升到阈值，浓度上升 74/64 条。
- 感官画像向 Tripel 移动：alcohol、body、bitterness、酯类、酒花均为正变化。

## 关键结论（风味指纹）

- 三路证据：log2FC、XGBoost TreeSHAP、Q2 Top-3。
- 主风格权重：0.40 log2FC + 0.35 SHAP + 0.25 Q2；小风格无可靠 SHAP，退化为 0.60 log2FC + 0.40 Q2。
- Q2 只纳入联合判定 A/B：A=1.0、B=0.5；C/D 放附录。
- 主风格 Top-10 平均 bootstrap Jaccard：**0.666**。
- 敏感性：
  - fc-heavy 0.831；
  - SHAP-heavy 0.824；
  - Q2 只用 A 0.861；
  - Q2 top 3 维度 0.913；
  - Q2 top 8 维度 0.944；
  - 合成 FC vs 真实 FC **0.508**。
- 结论：换权重/换 Q2 口径指纹中等稳定；合成谱指纹只能作辅助证据，主结论以真实数据指纹为准。

## 文件索引

- 中间数据：`data/processed/q3/`，说明见 `data/processed/q3/README.md`
  - 风格与划分：`style_summary.csv`、`style_split.csv`
  - 特征与缺陷：`feature_groups.csv`、`defect_constraints.csv`、`defect_style_baseline.csv`
  - PCA：`pca_variance.csv`、`pca_loadings.csv`、`pca_scores.csv`
  - 生成：`synthetic_profiles.csv`、`generator_params.csv`、`constraint_audit.csv`、`aggregate_audit.csv`
  - 验证：`fidelity_metrics.csv`、`holdout_metrics.csv`、`style_classifier_metrics.csv`、`sensory_validation.csv`
  - 迁移：`migration_pairs.csv`、`migration_defect.csv`、`migration_metrics.csv`
  - 指纹：`fingerprint_full.csv`、`fingerprint_top10.csv`、`fingerprint_stability.csv`、`fingerprint_sensitivity.csv`
- 表：`output/q3/table/t01`–`t28`，逐表说明见 `output/q3/table/README.md`
- 图：`output/q3/figure/f01`–`f13`，逐图说明见 `output/q3/figure/README.md`
- 核心代码：
  - `src/q3/q3_common.py`
  - `src/q3/q3_generator.py`
  - `src/q3/q3_metrics.py`
  - `src/q3/q3_migration.py`
  - `src/q3/q3_fingerprint.py`

## 口径与限制

- 题面说“约 40 维感官”，4.csv 实际是 50 列；Q3 沿用 Q1 的 50 维连续 z，不强行还原 0–6。
- 感官是 **Q1 口径的 PLS2 打分器预测**，不是实测；留出 R² 只有 0.161，不能写成真实酿造结果。
- `compliant` 是阈值干预版，不是真实风格复刻；`fidelity` 才是保真对照。
- “风险不增加”指二值超阈风险，不等于所有缺陷浓度都下降；`neutral` 允许浓度升到阈值。
- `t2n` 没有 8.xlsx 阈值，只能用源浓度/风格分位上限。
- 小风格（Brut、Faro、Scotch 等）样本 3–7 条，只作探索性。
- 4 个汇总列不是简单加总，Q3 没有硬做线性一致性约束。
- 合成谱指纹与真实指纹 Jaccard 只有 0.508，生成结果只能作候选/辅助证据，不是已验证配方。
- OT 迁移未纳入本轮主方案，保留为扩展。

# 问题 3：风格条件化合物谱生成、迁移与风味指纹

## 当前进度

| 步骤 | 文件 | 状态 |
|---|---|---|
| 数据预审、风格划分、缺陷约束、PCA | `src/q3/01_preprocess.ipynb` | 已完成 |
| 风格条件生成与约束投影 | `src/q3/02_generate.ipynb` | 已完成 |
| 感官画像与生成质量验证 | `src/q3/03_validate.ipynb` | 已完成 |
| Pils/Lager→Tripel 迁移 | `src/q3/04_migration.ipynb` | 已完成 |
| 风味指纹与敏感性 | `src/q3/05_fingerprint.ipynb` | 待做 |

## 关键结论

- 22 风格，主风格 16 个；主风格 30% 留出（185 train / 65 holdout）。
- 生成 22 × 200 × 2 = 8800 条 231 维谱，无 NaN；`compliant` 缺陷超阈 0。
- 留出集归一化 Wasserstein：compliant 0.962，fidelity 0.966（留出 n=2–9，方差大）。
- 风格分类 CV 宏 F1 0.484；合成目标风格概率均值 compliant 0.451。
- 感官打分器留出 R² 0.161、Spearman 0.383；画像平均绝对差 0.218。
- Pils/Lager→Tripel：均值平移使 P(Tripel) 0.006 → 0.361；仿射 0.006 → 0.545。
- 迁移风险增加条数全部为 0；strict 版浓度上升条数为 0。

## 文件索引

- 中间数据：`data/processed/q3/`，见 `data/processed/q3/README.md`
- 表：`output/q3/table/t01`–`t23`
- 图：`output/q3/figure/f01`–`f10`

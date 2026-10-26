# 问题 3：风格条件化合物谱生成、迁移与风味指纹

## 当前进度

第一步 **数据预审、风格划分与潜空间** 已完成。后续：生成 → 约束 → 感官验证 → 迁移 → 指纹。

| 步骤 | 文件 | 状态 |
|---|---|---|
| 数据预审、风格划分、缺陷约束、PCA | `src/q3/01_preprocess.ipynb` | 已完成 |
| 风格条件生成与约束投影 | `src/q3/02_generate.ipynb` | 待做 |
| 感官画像与生成质量验证 | `src/q3/03_validate.ipynb` | 待做 |
| Pils/Lager→Tripel 迁移 | `src/q3/04_migration.ipynb` | 待做 |
| 风味指纹与敏感性 | `src/q3/05_fingerprint.ipynb` | 待做 |

## 关键结论

- 22 个风格，主风格 16 个（n≥8），小风格 6 个；主风格按 30% 留出。
- 231 个特征 = 216 化合物 + 11 理化 + 4 汇总；4 个汇总列不做硬加总。
- 缺陷主项 6 个：DMS、H2S、双乙酰、4VG、t2n、α-葎草烯；t2n 无阈值。
- DMS 真实超阈 62.4%、H2S 92.0%、X4VG 7.2%、双乙酰 0.8%、α-葎草烯 0%。
- PCA 主 k=20（累计 62.7%）；85% 方差需要 k=61。
- 第一步的 PCA 仅作描述性 k 选择，正式训练在折内重估中位数。

## 文件索引

- 中间数据：`data/processed/q3/`，说明见 `data/processed/q3/README.md`
- 表：`output/q3/table/t01`–`t06`，说明见 `output/q3/table/README.md`
- 图：`output/q3/figure/f01`–`f02`，说明见 `output/q3/figure/README.md`

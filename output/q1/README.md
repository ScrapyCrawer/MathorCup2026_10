# 问题一：数据缺失条件下的感官评分

> 代码：`src/q1/01_preprocess.ipynb`、`src/q1/q1_model.py`、`src/q1/02_q1_model.ipynb`、`src/q1/03_external_consistency.ipynb`
> 图表索引：`output/q1/figure/README.md`（图 1–11）、`output/q1/table/README.md`（表 1–15）

## 1. 任务与口径

- 输入：`1.csv` 的 231 个化学特征；`4.csv` 的 50 维标准化感官值；`3.xlsx` 给出维度体系与 0/6 锚点。
- 输出：250×50 的 0–6 等级预测表。
- 标签：`4.csv` 不是原始 0–6，用 `s = a·z + b` 重建；默认 1%/99% **稳健锚定**，端点锚定只做敏感性。
- 对齐：用 `beer`，不用 `beer_id`（4.csv 的 `beer_id` 只有 96 个唯一值）。
- 维度：保留 **50 维**（15 Aroma + 15 Flavour + 20 通用），不擅自合并 A/F。

## 2. 预处理结论

- `1.csv` 是 **log10 与原始浓度混合**：70 个可对照列中 37 列 log10、33 列原始浓度；145 列含负值→log10；16 列无对照无负值→按 log10 峰面积处理。
- `pH / color / betaglucan / lactic_acid / unfermentables / kcalperc` 已经是 log10，题面“保留原始量纲”不成立。
- 缺失只有 73 格（63 行），集中在 9 列；4 列缺失率 >3%，加二值指示变量；风格内中位数插补、1%/99% 缩尾。
- `2/5/6.csv` 是 **Spearman**，不是 Pearson；`6.csv` 是 44×50；`7.csv` 有 3 列全空。
- 产物：`chemistry_clean.csv`（250×238，含 4 个缺失指示）、`chemistry_log10.csv`（250×234，保留缺失）、`column_metadata.csv`、`sensory_grades.csv` 等。

## 3. 模型与结果

- 主模型：**PLS2（k=10）**，按 5 折 CV 宏平均 **QWK** 选；对照组 Ridge、XGBoost 回归（3 组配置）。
- 划分：175 训练 / 75 测试；插补、缩尾、标准化全部在训练折内拟合。
- 测试集结果（表 7）：

| 模型                   | QWK             | R²             | MAE             | RMSE            |
| ---------------------- | --------------- | --------------- | --------------- | --------------- |
| **PLS2（k=10）** | **0.410** | **0.210** | 0.334           | **0.447** |
| XGBoost 回归           | 0.388           | 0.206           | **0.332** | 0.449           |
| Ridge                  | 0.400           | 0.124           | 0.352           | 0.465           |

- 全 250 条（175 OOF + 75 test，表 15）：**R²=0.207、QWK=0.370、MAE=0.359、RMSE=0.489、±1=0.837、acc=0.379**。
- 结论：PLS2 与 XGBoost 统计上难以区分；PLS2 在 QWK/解释性上略优，XGBoost 在 MAE/RMSE 上略优；差距在 75 条测试集的噪声范围内。

## 4. 逐维 / 分族结论

- 强维：lactic（R²=0.744）、alcohol（0.720）、acidity（0.656）、bitterness（0.638）、body（0.568）。
- 弱维：orange（-0.954）、clove（-0.269）、stale_hops（-0.118）、A_hops_tropical（-0.055）。
- 分族：Taste / Mouthfeel 最好；**Spices 整族 R² 为负**，Q1 中要单独报低可信度。
- 缺失鲁棒性：整列缺失 30% 时 R² 仍约 0.21、QWK 0.331；50% 时 R² 0.176、QWK 0.250。
- 风格消融：主模型不带风格；加风格 CV QWK 0.352→0.372，但 R² 0.190→0.169，收益不明确。
- 端点锚定：测试 QWK 0.358 < 稳健 0.410，稳健版保留。

## 5. 外部一致性（7.csv + 啤酒评论词典）

- 词典 11 类，10 类可用；500 个检验，211 个 FDR<0.05。
- 强对应：Alcoholic–alcohol **0.65**、Bitter–bitterness **0.62**、Sour–acidity **0.48**、Hoppy–hops **0.43**。
- 弱对应：Fruity–esters **0.02**、Body–body **0.06**、Astringent–metallic **0.06**。
- 结论：消费端语言验证了基本味觉、酒花、酒精；**不支持“果香 = 酯类”的直觉**；Body/Astringency 的词典覆盖不足。

## 6. 最终交付

| 文件                                           | 内容                                       |
| ---------------------------------------------- | ------------------------------------------ |
| `data/processed/q1/q1_predictions_250.csv`   | 250×52，50 维连续预测（train_oof / test） |
| `data/processed/q1/q1_grades_250.csv`        | 250×52，50 维 0–6 等级                   |
| `output/q1/table/t14_all250_predictions.csv` | 12,500 行长表，含 true/pred z/grade        |
| `output/q1/table/t15_all250_metrics.csv`     | 全 250 条宏平均指标                        |

175 条训练集是 5 折 OOF，75 条测试集是独立预测，**每一条都不含自身信息**；Q3 可直接用 `q1_grades_250.csv` 当感官画像输入。

## 7. 已排除的方案（避免重复踩坑）

- **LightGBM**：代码已删，不进入最终对比。
- **7 类 softprob**：试过，CV QWK 0.323、测试 0.376（argmax），低于 PLS2 的 0.352 / 0.410；175 条上 7 个等级样本太少，分类器丢掉了连续强度信息。代码与产物已删。
- **端点锚定**：QWK 0.358 < 稳健 0.410，只做敏感性。
- **风格 one-hot 主模型**：QWK 略升、R² 下降，收益不明确，只做消融。

## 8. 假设与限制（写论文时必须说）

1. `4.csv` 是标准化连续值，不是原始 0–6；等级是重建出来的伪标签。
2. `1.csv` 是 log10 / raw 混合；`8.xlsx` 的 “Calibrated chemical dataset” 本身也是混合表，不能整表 `10^x`。
3. 原始浓度单位未在附件中完整给出，33 列按 µg/L 假设；阈值比较前必须换算。
4. 16 列按 log10 峰面积处理，是当前最不确定的部分。
5. `7.csv` 与评论词典只用于外部一致性，不参与训练。
6. 全 250 指标（QWK 0.370）低于测试集（0.410）；论文里优先报全 250，避免只挑测试集。

## 9. 文件索引

- 预处理：`src/q1/01_preprocess.ipynb`
- 建模核心：`src/q1/q1_model.py`
- 建模展示：`src/q1/02_q1_model.ipynb`
- 外部一致性：`src/q1/03_external_consistency.ipynb`
- 图：`output/q1/figure/README.md`
- 表：`output/q1/table/README.md`

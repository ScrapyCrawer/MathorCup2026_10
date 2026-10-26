# Q1 预处理输出说明

生成时间：2026-10-26 10:18
生成脚本：`src/q1/01_preprocess.ipynb`

## 文件

| 文件 | 内容 |
|---|---|
| chemistry_audit.csv | 231 个化学列的缺失、零值、负值占比、min/median/max |
| sensory_audit.csv | 50 个感官维度的均值、sd、范围、偏度 |
| column_metadata.csv | 每列的变换方式、column_unit、threshold_unit、阈值、缺失率 |
| chemistry_log10.csv | 统一到 log10 尺度、未插补（250 x 231） |
| chemistry_clean.csv | 插补 + 1%/99% 缩尾 + 缺失指示变量（建模用） |
| winsor_bounds.csv | 每列缩尾边界与被裁剪个数 |
| sensory_dimensions.csv | 50 维的名称、Aroma/Flavour/General、family、是否缺陷 |
| sensory_std.csv | 4.csv 原样的标准化感官值（250 x 50） |
| sensory_grades.csv | 默认（1%/99% 稳健锚定）0-6 整数标签（250 x 50） |
| sensory_grades_endpoint.csv | 端点锚定（min->0, max->6）对照标签 |
| calibration_params.csv | 每维的 a/b、p01/p99、等级分布统计 |
| check_defect_vs_compound.csv | 缺陷维度 vs 化合物浓度的 Spearman |
| check_grades_vs_forum.csv | 重建等级 vs 7.csv 同名描述符的 Spearman |
| sample_index.csv | beer / beer_id / style |
| split_train_test.csv | 分层 7:3 的 beer / style / strat_group / split |
| cv_folds.csv | 5 折索引 |

## 关键数字

- 化学矩阵：250 行 x 231 列；缺失 73 格，63 行有缺失，187 行全非空。
- 列变换：raw -> log10 33 列；已是 log10 182 列；假设 log10 16 列。
- 感官标签：50 维；默认每维 0-6 整数。
- 风格：22 类；分层时 <5 样本的稀有风格合并为 Other。

## 必须写进论文的假设

1. 4.csv 是标准化连续值，不是原始 0-6；本流程用 1%/99% 分位锚定重建等级，端点锚定仅作敏感性对照。
2. 8.xlsx 可对照的 70 列中，37 列是 log10、33 列是原始浓度；其余列按负值/量级判别。8.xlsx 的 "Calibrated chemical dataset" 本身也是混合表，不能整表 10^x。
3. 原始浓度列单位未在附件中完整给出，统一按 ug/L 记录；阈值比较前必须按 column_metadata.csv 换算。
4. 单位未统一到同一浓度基准；建模时逐列标准化，常数偏移会被消掉。
5. 插补用风格内中位数；缺失指示变量只对缺失率 >3% 的 4 列生成。
6. 缺陷维度与单一化合物的 Spearman：X4vg 与 4VG 浓度约 0.44（明显正），dms 约 0.09、diacetyl 约 -0.10、t2n 约 -0.15（弱或方向不稳）。这几维在 Q1 中要单独报告可信度，不要当成强证据。

## 图表索引

- 图：`output/q1/figure/README.md`
- 表：`output/q1/table/README.md`

## 外部一致性

- `consumer_categories_7.csv`：250 × 10 消费端类别画像
- `consumer_category_map.csv`：7.csv 列到词典类别的映射

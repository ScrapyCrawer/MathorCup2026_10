# 表目录说明

> 由 `src/q1/01_preprocess.ipynb`、`02_q1_model.ipynb`、`03_external_consistency.ipynb` 共同维护。表内只放数据，解读写在这里。

| 表号 | 文件 | 标题 | 内容 | 一句话结论 |
|---|---|---|---|---|
| 表 1 | t1_column_transform_summary.csv | 化学列变换方式汇总 | 231 列的 transform 与判定来源 | 33 列原始浓度、182 列已是 log10、16 列按 log10 峰面积处理 |
| 表 2 | t2_sensory_grade_summary.csv | 感官等级分布（稳健锚定） | 50 维的均值、0 分占比、6 分占比、等级数 | 0 分占比最高约 83.2%（acetic），多数风味维度偏弱 |
| 表 3 | t3_defect_check.csv | 缺陷维度与化合物浓度的一致性 | 4 个缺陷维度的 Spearman | X4vg 约 0.44 明显正；dms/diacetyl/t2n 弱或方向不稳，Q1 中要单独报告可信度 |
| 表 4 | t4_split_summary.csv | 训练/测试划分 | 训练 175 / 测试 75 | 按风格分层，样本数 <5 的稀有风格合并为 Other |
| 表 5 | t5_missing_top10.csv | 缺失率前 10 列 | 缺失数与缺失率 | 只有 4 列超过 3%，插补影响有限 |

## 阅读提示

- 表 1 的 `transform` 取值：`log10`、`raw`、`log10_assumed`。
- 表 2 的 `*_rb` 是默认 1%/99% 稳健锚定，`*_ep` 是端点锚定对照。
- 表 3 的负相关不代表算错，可能是单一化合物与感官维度的关系被风格/其他化合物混杂。

## 建模阶段

| 表号 | 文件 | 标题 | 内容 | 一句话结论 |
|---|---|---|---|---|
| 表 6 | t6_cv_model_comparison.csv | 5 折 CV 模型对比 | 各模型/超参数的宏平均 R²、MAE、RMSE、Spearman、QWK、±1、acc | CV 最优：PLS2（k=10），QWK=0.352，R²=0.190 |
| 表 7 | t7_test_model_comparison.csv | 测试集模型对比 | 75 条测试集上的同一组指标 | 测试最优：PLS2（k=10），QWK=0.410，R²=0.210，MAE=0.334，RMSE=0.447 |
| 表 8 | t8_per_dim_metrics.csv | 逐维测试指标 | 50 维 × 模型 | 强维与弱维差距很大，不能只看宏平均 |
| 表 9 | t9_ablation.csv | 消融：风格 / 标签口径 | chem vs chem+style；robust vs endpoint | 加风格后 CV QWK 0.352→0.372，但 R² 0.190→0.169；端点映射 QWK 0.358，低于稳健版 0.410 |
| 表 10 | t10_missing_robustness.csv | 缺失鲁棒性 | 0/10/30/50% 列缺失 × 3 次 | 缺失率越高性能越低，30% 内相对平稳 |
| 表 11 | t11_test_predictions.csv | 测试集预测长表 | beer / dimension / true_z / pred_z / true_grade / pred_grade | 供画图、核对和后续 Q3 使用 |
| 表 14 | t14_all250_predictions.csv | 250×50 最终预测长表 | 训练 OOF + 测试，true/pred z/grade | Q1 最终交付；全部 out-of-sample |
| 表 15 | t15_all250_metrics.csv | 全 250 条宏平均指标 | R²/MAE/RMSE/Spearman/QWK/±1/acc | R²=0.207，QWK=0.370 |

## 阅读提示

- 表 6/7 的 `r2/mae/rmse/qwk` 是 50 维的宏平均；逐维看表 8。
- 模型排序随指标变化：QWK/R² 与 MAE/RMSE 不总是一致，差距在 75 条测试集的噪声内。
- 表 9 的 `protocol` 列区分 CV 与 test；`label_version` 区分稳健/端点锚定。
- 表 14/15 是收尾表：175 条训练 OOF + 75 条测试，全部 out-of-sample；论文里可按章节重新编号。
- 本次：XGBoost。

## 外部一致性

| 表号 | 文件 | 标题 | 内容 | 一句话结论 |
|---|---|---|---|---|
| 表 12 | t12_consumer_vs_panel.csv | 消费端类别 vs 面板维度 | 10 × 50 的 Spearman、p、BH-FDR q | 强对应：Alcoholic↔alcohol, Bitter↔bitternes, Sour↔acidity；弱对应：Fruity↔A_esters_fruity, Astringent↔metallic |
| 表 13 | t13_consumer_key_pairs.csv | 关键对应：面板 vs 预测 | 10 组对应的 panel_rho 与 pred_rho | 预测端多数同向，部分高于面板端；但 n_pred=75，置信区间更宽，不能直接比较 |

## 阅读提示

- `t12` 的 `q_value` 是 BH-FDR 校正后的值，`significant` 以 q<0.05 为准。
- `t13` 的 `n_pred` 是 75 条测试集；不要和 250 条面板相关直接比大小。
- 7.csv 与词典只用于外部检验，不参与训练。

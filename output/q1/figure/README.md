# 图目录说明

> 由 `src/q1/01_preprocess.ipynb`、`02_q1_model.ipynb`、`03_external_consistency.ipynb` 共同维护。图题统一放在图片下方，图内只保留面板标签。

| 图号 | 文件 | 标题 | 展示什么 | 一句话结论 |
|---|---|---|---|---|
| 图 1 | q1_preprocess_raw_dist.png | 化学特征分布（变换前） | 上排 3 个原始浓度列（双乙酰、芳樟醇、γ-壬内酯），下排 3 个已 log10 的列（pH、苦度、色度） | 原始浓度列强烈右偏，必须取 log10；已 log10 的列分布更接近对称 |
| 图 2 | q1_preprocess_log_dist.png | 原始浓度列 log10 变换后的分布 | 图 1 上排 3 列取 log10 后的直方图 | 变换后长尾被压回，分布接近对称，适合线性/距离类模型 |
| 图 3 | q1_preprocess_missing.png | 化学特征缺失率（前 15 列） | 缺失率最高的 15 列 | 只有 4 列超过 3%：amyl.acetate 10.8%、aroma_hops_sum 5.2%、methylpyrazine 4.8%、X2.3.butanedione 3.6%；整体缺失很轻 |

## 阅读提示

- 图 1 上排/下排的区别看面板标题括号里的“原始浓度 / 已 log10”。
- 所有图的主标题都在图片下方；图内不写解释性长句。
- 数据来源：`data/processed/q1/chemistry_audit.csv`、`chemistry_log10.csv`。
## 建模阶段

| 图号 | 文件 | 标题 | 展示什么 | 一句话结论 |
|---|---|---|---|---|
| 图 4 | q1_model_cv_r2.png | 5 折 CV 的逐维 R² 分布 | PLS2 / Ridge / XGBoost 的 50 维 out-of-fold R² 箱线图 | PLS2 的 CV 宏平均 QWK 最高（0.352），R²=0.190 |
| 图 5 | q1_model_pred_vs_true.png | 测试集预测 vs 实测 | 6 个代表维度的散点与 y=x 参考线 | 连续趋势存在，但高值段压缩明显，说明模型偏向回归均值 |
| 图 6 | q1_model_family_r2.png | 各感官族平均 R² | 按 Malt/Hops/Esters/Faults/… 分组 | 不同族差异大；Taste/Mouthfeel 最好，Spices 的 R² 为负 |
| 图 7 | q1_model_missing.png | 整列化合物缺失下的性能 | 10%/30%/50% 特征列随机置缺 | 性能随缺失率下降；PLS2 在 30% 缺失内仍可用 |
| 图 8 | q1_model_confusion.png | 等级混淆矩阵 | 测试集 overall 维的 0–6 混淆矩阵 | 误差主要集中在相邻等级，±1 命中率高于严格准确率 |
| 图 9 | q1_model_error_metrics.png | 各模型的 MAE / RMSE | CV 与测试集的 MAE、RMSE 分组柱状图 | MAE/RMSE 与 QWK 的排序不完全一致，差距在测试集噪声内 |

## 阅读提示

- 图题都在图片下方；图 4 的箱线图每点是一个感官维度。
- 图 5 的横轴是 4.csv 的标准化实测值，不是原始 0–6。
- 数据来源：`data/processed/q1/`；生成脚本：`src/q1/q1_model.py` + 本 notebook。
## 外部一致性

| 图号 | 文件 | 标题 | 展示什么 | 一句话结论 |
|---|---|---|---|---|
| 图 10 | q1_external_consumer_heatmap.png | 消费端类别 vs 训练面板维度 | 10 类消费端画像 × 50 维面板的 Spearman 热图 | 基本味觉/酒花/酒精对应较好；Fruity 与酯类果香几乎不相关 |
| 图 11 | q1_external_key_pairs.png | 关键对应关系：面板 vs 模型预测 | 10 组“应该同向”的对应，面板与 PLS2 预测并列 | 预测端多数同向，部分（Hoppy、Malty、Fruity↔酯类）甚至高于面板端；但只有 75 条，不能直接比大小 |

## 阅读提示

- 7.csv 与词典只用于外部检验，不参与训练。
- 图 10 的红/蓝是 ρ，不是 p 值；显著性看表 12 的 q_value。
- 图 11 的橙色 bar 是 PLS2 在 75 条测试集上的预测，不是 250 条；样本量不同，不能直接比大小。

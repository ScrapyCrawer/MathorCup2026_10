# 图目录说明

> 由 `src/q1/01_preprocess.ipynb` 自动维护。图题统一放在图片下方，图内只保留面板标签。

| 图号 | 文件 | 标题 | 展示什么 | 一句话结论 |
|---|---|---|---|---|
| 图 1 | q1_preprocess_raw_dist.png | 化学特征分布（变换前） | 上排 3 个原始浓度列（双乙酰、芳樟醇、γ-壬内酯），下排 3 个已 log10 的列（pH、苦度、色度） | 原始浓度列强烈右偏，必须取 log10；已 log10 的列分布更接近对称 |
| 图 2 | q1_preprocess_log_dist.png | 原始浓度列 log10 变换后的分布 | 图 1 上排 3 列取 log10 后的直方图 | 变换后长尾被压回，分布接近对称，适合线性/距离类模型 |
| 图 3 | q1_preprocess_missing.png | 化学特征缺失率（前 15 列） | 缺失率最高的 15 列 | 只有 4 列超过 3%：amyl.acetate 10.8%、aroma_hops_sum 5.2%、methylpyrazine 4.8%、X2.3.butanedione 3.6%；整体缺失很轻 |

## 阅读提示

- 图 1 上排/下排的区别看面板标题括号里的“原始浓度 / 已 log10”。
- 所有图的主标题都在图片下方；图内不写解释性长句。
- 数据来源：`data/processed/chemistry_audit.csv`、`chemistry_log10.csv`。

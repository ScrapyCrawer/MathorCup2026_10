# Q2 稳定性与合理性联合报告

## 方法

- 最终 Top-3：`t18_final_top3.csv`，200 次 bootstrap，final_score = 0.6×融合 + 0.4×入选频率。
- 化学证据：`t25_final_top3_rationality.csv`，按标志物/类别/来源/阈值/方向分为 strong/moderate/weak/insufficient。
- 联合判定：A=稳定且化学支持；B=稳定但化学证据弱；C=化学支持但稳定性弱；D=两者都弱。

## 总体

- 150 条 Top-3：A 52、B 78、C 4、D 16。
- 50 维联合等级：高 16、中 14、低 20。
- 证据等级：strong 24、moderate 32、weak 41、insufficient 53。

## 联合等级最高的维度

| 维度 | 平均频率 | A | B | C | D |
|---|---:|---:|---:|---:|---:|
| alcohol | 0.875 | 3 | 0 | 0 | 0 |
| orange | 0.817 | 3 | 0 | 0 | 0 |
| A_esters_isoaa | 0.773 | 3 | 0 | 0 | 0 |
| sweetness | 0.687 | 3 | 0 | 0 | 0 |
| A_malt_cara | 0.620 | 3 | 0 | 0 | 0 |
| F_esters_ethac | 0.933 | 2 | 1 | 0 | 0 |
| F_malt_bread | 0.793 | 2 | 1 | 0 | 0 |
| acidity | 0.750 | 2 | 0 | 0 | 1 |
| F_malt_burn | 0.735 | 2 | 1 | 0 | 0 |
| F_malt_all | 0.733 | 2 | 1 | 0 | 0 |

## 稳定但化学证据弱（A=0, B≥2）

| 维度 | 平均频率 | A | B | 主要问题 |
|---|---:|---:|---:|---|
| bitternes | 0.853 | 0 | 3 | 三条都稳定，但没有一条达到 strong/moderate |
| A_hops_noble | 0.772 | 0 | 3 | 三条都稳定，但没有一条达到 strong/moderate |
| clove | 0.760 | 0 | 3 | 三条都稳定，但没有一条达到 strong/moderate |
| aftertaste | 0.728 | 0 | 3 | 三条都稳定，但没有一条达到 strong/moderate |
| co2 | 0.722 | 0 | 2 | 三条都稳定，但没有一条达到 strong/moderate |
| F_hops_noble | 0.690 | 0 | 3 | 三条都稳定，但没有一条达到 strong/moderate |
| overall | 0.652 | 0 | 3 | 三条都稳定，但没有一条达到 strong/moderate |
| diacetyl | 0.633 | 0 | 3 | 三条都稳定，但没有一条达到 strong/moderate |
| F_hops_woody | 0.625 | 0 | 2 | 三条都稳定，但没有一条达到 strong/moderate |
| F_esters_fruity | 0.617 | 0 | 3 | 三条都稳定，但没有一条达到 strong/moderate |
| metallic | 0.597 | 0 | 3 | 三条都稳定，但没有一条达到 strong/moderate |
| A_malt_grain | 0.530 | 0 | 3 | 三条都稳定，但没有一条达到 strong/moderate |
| stale_hops | 0.522 | 0 | 3 | 三条都稳定，但没有一条达到 strong/moderate |
| t2n | 0.517 | 0 | 2 | 三条都稳定，但没有一条达到 strong/moderate |
| A_esters_flower | 0.505 | 0 | 2 | 三条都稳定，但没有一条达到 strong/moderate |
| barnyard | 0.497 | 0 | 3 | 三条都稳定，但没有一条达到 strong/moderate |

## 化学支持但稳定性弱（C≥1）

| 维度 | 平均频率 | C | 说明 |
|---|---:|---:|---|
| A_esters_ethac | 0.710 | 1 | 化学上说得通，但重采样下名次不稳 |
| A_hops_citrus | 0.685 | 1 | 化学上说得通，但重采样下名次不稳 |
| A_malt_bread | 0.528 | 1 | 化学上说得通，但重采样下名次不稳 |
| F_hops_citrus | 0.528 | 1 | 化学上说得通，但重采样下名次不稳 |

## 两者都弱（D≥2）

| 维度 | 平均频率 | D | 说明 |
|---|---:|---:|---|
| A_esters_fruity | 0.537 | 2 | 稳定性和化学证据都不足，Top-3 只能作探索性结论 |
| A_hops_woody | 0.522 | 2 | 稳定性和化学证据都不足，Top-3 只能作探索性结论 |
| F_esters_flower | 0.430 | 2 | 稳定性和化学证据都不足，Top-3 只能作探索性结论 |
| dms | 0.458 | 2 | 稳定性和化学证据都不足，Top-3 只能作探索性结论 |

## 结论

- 联合等级高的维度可以写进正文；B/C 维度要分别说明“稳定但机制不清”或“机制合理但不稳”；D 维度只放附录。
- `dms`、`diacetyl`、`t2n`、`stale_hops` 的已知标志物未进入 Top-3，属于 D 类，不应硬解释成对应缺陷的化学证据。
- 6.csv 与 1.csv 同源，符号一致性只能算内部一致性；8.xlsx 全局重要性只能算弱参照。
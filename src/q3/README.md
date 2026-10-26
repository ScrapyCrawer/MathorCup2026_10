# Q3 方案

> 原则：主线严格按 `大佬思路.md` 的 8 步走；只有在“实测数据与大佬假设冲突”的地方做微调，不额外堆方法。
> v1 中的 Sinkhorn OT、双版本主结果、227+RF、六轴敏感性，降为附录或删除。
> **实现状态**：`01_preprocess.ipynb`、`02_generate.ipynb`、`03_validate.ipynb`、`04_migration.ipynb` 已完成；`05_fingerprint` 待做。

---

## 0. 与大佬思路的对应

| 大佬步骤                               | 本方案                   |
| -------------------------------------- | ------------------------ |
| 1. 风格样本审查                        | `01_preprocess.ipynb`  |
| 2. 缺陷约束表                          | `01_preprocess.ipynb`  |
| 3. 潜空间构建（PCA）                   | `01_preprocess.ipynb`  |
| 4. 风格条件生成（Copula + PCA + 收缩） | `02_generate.ipynb`    |
| 5. 约束投影与缺陷不恶化                | `02_generate.ipynb`    |
| 6. 感官画像与验证                      | `03_validate.ipynb`    |
| 7. Pils/Lager→Tripel 迁移             | `04_migration.ipynb`   |
| 8. 风味指纹与敏感性                    | `05_fingerprint.ipynb` |

### 只做 6 处数据微调

| 大佬假设                    | 我们的微调                                                                   | 依据                                                                     |
| --------------------------- | ---------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| 生成 231 维，汇总列一致性   | 仍生成 231 维；**不硬做加总约束**，只检查汇总列与分项的均值/方向一致性 | 4 个汇总列不是简单加总：`esters_sum` 与 67 个酯类分项 log 相关仅 0.358 |
| PCA 85% 方差，预期 k=15–25 | 主方案 **k=20**；k=61（85%）做敏感性                                   | 实测 85% 需要 61 维；k=20 在 15–25 内，且 16 风格分类最好（54.1%）      |
| 40 维感官等级               | 用 Q1 的 **50 维连续 z**，等级只作辅助                                 | 4.csv 实际 50 维；Q1 主模型是 PLS2，连续 z 更稳                          |
| 缺陷表列 DMS/双乙酰/4VG/t2n | 补 **H2S**，保留 α-葎草烯；t2n 无阈值时只用源浓度上限                 | H2S 真实超阈率 92%；t2n 在 8.xlsx 无阈值                                 |
| 缺陷统一压到阈值以下        | 主结果用 `compliant`；`fidelity` 只做一组对照                            | DMS 真实超阈 62.4%、H2S 92%，硬压会显著改变风格分布                      |
| 迁移用潜空间均值差          | 主方案仍用均值平移；仿射/OT 只放附录                                         | 保持主线简单，源风格只有 11 条                                           |

---

## 1. 风格样本审查

实测：

- 250 款、22 风格；
- 主风格（n≥8）16 类；
- 小风格：West Flanders ale 7、Brett 6、Flanders old brown 5、Scotch 5、Brut 4、Faro 3。

处理：

- 22 类都生成；
- 正文评价 16 个主风格；
- 小风格强收缩，标 `exploratory`。

输出：`style_summary.csv`。

---

## 2. 缺陷约束表

### 2.1 数据事实

| 化合物    |                阈值 | 真实超阈率 |
| --------- | ------------------: | ---------: |
| DMS       |  19 µg/L（median） |      62.4% |
| H2S       |           3.5 µg/L |      92.0% |
| X4VG      |            0.2 mg/L |       7.2% |
| 双乙酰    | 0.09 mg/L（median） |       0.8% |
| α-葎草烯 |          0.625 mg/L |         0% |
| t2n       |              无阈值 |         — |

### 2.2 约束表内容

- 化合物、单位、阈值 mean/median；
- 与 1.csv 建模尺度的换算；
- log10 阈值上界；
- 各风格真实超阈率；
- 是否可比、是否使用代理。

主阈值用 median；mean 作敏感性。t2n 无阈值，只做“不超过源浓度/风格 95% 分位”。

输出：`defect_constraints.csv`。

---

## 3. 潜空间构建

### 3.1 边缘变换

对 231 列：

1. 训练折内中位数补缺失；
2. 经验 CDF \(F_j\)；
3. 正态分数：

\[
z_{ij} = \Phi^{-1}\left(\frac{\operatorname{rank}_{ij}-0.5}{n}\right)
\]

### 3.2 PCA

在正态分数上做 PCA：

\[
Z \approx \mu_z + S W^\top
\]

- 主方案 k=20；
- 敏感性 k=12/30/61；
- 保存载荷、得分、解释方差、碎石图。

### 3.3 残差

PCA 只保留 k 维，剩余方差用逐特征残差方差 \(\psi_j\) 补回：

\[
z_{ij} = \hat{z}_{ij} + \varepsilon_{ij},
\qquad
\varepsilon_{ij} \sim \mathcal{N}(0,\psi_j)
\]

主方案残差独立；论文里明确这是小样本稳定性的近似。

输出：`pca_variance.csv`、`pca_loadings.csv`、`pca_scores.csv`、`marginal_params.csv`。

---

## 4. 风格条件生成

### 4.1 条件参数

对每个风格 c：

\[
\mu_c = \lambda_c \hat{\mu}_c + (1-\lambda_c)\mu_{\text{global}},
\qquad
\lambda_c = \frac{n_c}{n_c+\kappa}
\]

\[
\Sigma_c = (1-\alpha_c)\hat{\Sigma}_c + \alpha_c \Sigma_{\text{global}}
\]

- \(\hat{\Sigma}_c\) 用 Ledoit-Wolf；
- 小风格（n<8）直接用全局协方差，只估均值；
- κ 默认 10。

### 4.2 采样与回映射

- 每风格采样 200 条；
- 敏感性用 100/500；
- 回映射：PCA 逆变换 → 正态分数 → 经验 CDF 逆变换 → log10；
- 输出 231 维。

### 4.3 汇总列

- 不排除 4 个汇总列，仍生成 231 维；
- 由于不是简单加总，不做硬线性约束；
- 只报告：`esters_sum` 与酯类分项、`acids_sum` 与酸类分项等的均值/方向一致性。

### 4.4 基线

主文只需要两个对照：

- 真实同风格 bootstrap；
- 风格均值 + 全局协方差（无风格协方差）。

不引入 CVAE；样本量不支持，且大佬也只把它当对照。

输出：`generator_params.csv`、`synthetic_profiles.csv`。

---

## 5. 约束投影与缺陷不恶化

### 5.1 主结果：`compliant`

缺陷化合物：

\[
x'_j \le \min\left(Q_{0.95}(x_j \mid c),\; \log_{10}\tau_j\right)
\]

非缺陷化合物：

- 截断到该风格真实样本 1%–99% 分位；
- 保持 log10 尺度上的合理范围。

要求：

- 缺陷超阈率 = 0；
- 逐条记录违规、投影位移；
- 汇总列一致性只做检查，不做硬投影。

### 5.2 对照：`fidelity`

- 所有变量只截断到风格 1%–99% 分位；
- 不强制缺陷阈值；
- 用来解释“保真 vs 合规”的取舍，放附录。

### 5.3 迁移中的风险约束

`compliant` 之外，迁移单独定义：

- 风险中性：\(x'_j \le \max(\log_{10}\tau_j, x_{s,j})\)；
- 严格版：\(x'_j \le \min(\log_{10}\tau_j, x_{s,j})\)。

t2n 无阈值：\(x'_j \le x_{s,j}\)。
逐条汇报，不只报均值。

输出：`constraint_audit.csv`。

---

## 6. 感官画像与验证

### 6.1 感官打分器

- 复用 Q1 的 235 维特征口径（231 + 4 个缺失指示，合成样缺失指示=0）；
- 全部 250 条拟合 PLS2 k=10；
- 输出 50 维连续 z；
- 0–6 等级只作辅助展示；
- 用 Q1 的 OOF/test 预测校验重拟合打分器。

### 6.2 生成质量三项指标（按大佬）

1. **分布保真度**：
   - 逐化合物 Wasserstein 距离；
   - 汇总 MMD / energy distance。
2. **风格可辨识度**：
   - 只用真实数据训练 XGBoost 风格分类器；
   - 对合成谱预测目标风格概率；
   - 报告分类熵，防止全部塌缩。
3. **留出验证**：
   - 主风格每类留 30% 真实样本；
   - 生成器只用 70% 拟合；
   - 比较合成分布与留出样本的 Wasserstein/MMD；
   - 小风格用留一法，标探索性。

### 6.3 缺陷合规

- `compliant` 缺陷超阈率必须为 0；
- `fidelity` 报告与真实风格基线的差值；
- 逐条列出违规，不只报均值。

输出：`fidelity_metrics.csv`、`style_classifier_metrics.csv`、`sensory_validation.csv`。

---

## 7. 跨风格迁移：Pils/Lager→Tripel

### 7.1 主方案

潜空间均值平移：

\[
s' = s + (\mu_{\text{Tripel}} - \mu_{\text{Pils}})
\]

保留源样本 PCA 残差，回映射后做第 5 节约束。

### 7.2 对照（附录）

- 白化-重着色仿射；
- Sinkhorn OT（熵正则、对数域）。

主文只放均值平移；另外两个放附录/敏感性。

### 7.3 评价

- Tripel 分类概率提升；
- 缺陷逐条比较，违规数 = 0；
- 非缺陷化合物的 Mahalanobis 距离、MMD；
- 感官画像差异：alcohol、body、bitterness、酯类、酒花。

输出：`migration_pairs.csv`、`migration_metrics.csv`。

---

## 8. 风味指纹与敏感性

### 8.1 三路证据（按大佬）

1. **风格均值差异**

\[
\text{log2FC}_{c,j}
= \left(\bar{x}_{c,j} - \bar{x}_{\text{global},j}\right)\log_2 10
\]

2. **XGBoost 风格分类器 SHAP**

- 16 个主风格；
- TreeSHAP；
- 取目标风格类 mean|SHAP| 前列。

3. **Q2 Top-3**

- 对每个风格，先算 50 维连续 z 的 Cohen's d；
- 取正向 top 5 感官维度；
- 取这些维度的 Q2 Top-3；
- 主表只用联合判定 A/B，A 权重 1.0、B 权重 0.5；
- C/D 放附录。

### 8.2 融合

- 三路排名转百分位；
- 权重 0.40 / 0.35 / 0.25；
- 每风格 Top-10；
- 输出方向、强度、化学类别、来源、Q2 证据等级。

### 8.3 敏感性（按大佬）

只做四轴：

- PCA k：12 / 20 / 30 / 61；
- 协方差收缩：Ledoit-Wolf / OAS / 全局；
- 约束分位：90% / 95% / 99%，threshold mean vs median；
- 采样数：100 / 200 / 500。

报告 MMD、风格分类概率、感官画像距离、缺陷合规率、指纹 Top-10 Jaccard。

输出：`fingerprint.csv`、`sensitivity.csv`。

---

## 9. 代码与交付

```
src/q3/
├── q3_common.py        # 路径、数据、风格、阈值、Q1 打分器
├── q3_generator.py     # 边缘/Copula/PCA/收缩/残差/约束
├── q3_metrics.py       # Wasserstein/MMD/分类器/迁移/指纹
├── 01_preprocess.ipynb
├── 02_generate.ipynb
├── 03_validate.ipynb
├── 04_migration.ipynb
└── 05_fingerprint.ipynb
```

输出：

```
data/processed/q3/
├── style_summary.csv
├── defect_constraints.csv
├── pca_variance.csv
├── pca_loadings.csv
├── pca_scores.csv
├── marginal_params.csv
├── generator_params.csv
├── synthetic_profiles.csv
├── constraint_audit.csv
├── fidelity_metrics.csv
├── style_classifier_metrics.csv
├── sensory_validation.csv
├── migration_pairs.csv
├── migration_metrics.csv
├── fingerprint.csv
└── sensitivity.csv

output/q3/
├── table/t01–t12
├── figure/f01–f08
├── README.md
├── table/README.md
└── figure/README.md
```

---

## 10. 验收标准

1. 22 风格 × 200 条 = 4400 条合成谱，231 列，无 NaN；
2. `compliant` 缺陷超阈率 = 0，逐条违规可查；
3. 主风格留出验证、Wasserstein/MMD、风格分类概率有数值；
4. Pils/Lager→Tripel 11 条迁移，风险约束违规 = 0；
5. 22 个风格指纹表，每风格 Top-10；
6. 四轴敏感性完整；
7. 所有 notebook 0 error；
8. README、表号、图号一致。

---

## 11. 论文表述与限制

必须写：

- 这是**风格条件分布生成**，不是单样本生成；
- 感官是**模型预测**，不是实测；
- 缺陷约束是**风险不增加**，不是所有缺陷都下降；
- `compliant` 是阈值干预版，`fidelity` 是保真对照；
- t2n 无阈值，只能做源浓度上限；
- 小风格（Brut/Faro/Scotch 等）只作探索性；
- 生成结果不是已验证配方，不能写成酿造成功率。

主要限制：

| 限制                   | 处理                                    |
| ---------------------- | --------------------------------------- |
| 小风格 n=3–7          | 强收缩，标探索性                        |
| 经验 Copula 尾部不确定 | 报告分位、敏感性                        |
| 独立残差假设           | 报告残差相关，做一组分块对照            |
| Q1 感官误差            | 用连续 z，报告 R²                      |
| DMS/H2S 真实超阈率高   | `compliant` 主结果，`fidelity` 附录 |
| 汇总列不可加总         | 只做一致性检查，不做硬约束              |
| Q2 Top-3 可靠性        | 主表只用 A/B                            |

---

## 12. 默认决策

1. **生成 231 维**，不排除汇总列；汇总列只做一致性检查。
2. **PCA 主 k=20**，k=12/30/61 敏感性。
3. **主结果 `compliant`**，`fidelity` 附录对照。
4. **感官用 Q1 PLS2 连续 z**，等级辅助。
5. **迁移主方案均值平移**，仿射/OT 附录。
6. **22 风格全生成，正文评价 16 个主风格**。
7. **敏感性只做 k、协方差收缩、约束分位、采样数**。

下一步按 `01_preprocess → 02_generate → 03_validate → 04_migration → 05_fingerprint` 实现。

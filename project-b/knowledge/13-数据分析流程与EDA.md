# 数据分析流程与 EDA

## 概念
- 标准分析流程：**明确问题 → 获取数据 → 理解与清洗 → 探索性分析(EDA) → 建模/统计 → 可视化 → 结论与建议**。
- EDA（探索性数据分析）的目标是快速了解数据结构、分布、缺失与异常，发现线索。
- 常用手段：`info()` 与 `describe()` 概览、缺失/重复统计、单变量分布、类别频数 `value_counts()`、相关性 `corr()`、分组对比。
- 先看分布再决定清洗策略，避免盲目删除或填充。
- 相关不等于因果，结论要结合业务场景说明。

## 代码示例
```python
import pandas as pd

df = pd.read_csv("sales.csv")

# 1. 数据概览
print(df.info())
print(df.describe())
print(df.head())

# 2. 缺失与重复
print(df.isnull().mean().round(3))     # 每列缺失比例
print("重复行：", df.duplicated().sum())

# 3. 单变量分布与类别频数
print(df["amount"].describe())
print(df["category"].value_counts())

# 4. 相关性
print(df[["price", "qty", "amount"]].corr().round(2))

# 5. 分组对比
print(df.groupby("category")["amount"].agg(["mean", "sum", "count"]))

# 6. 异常值概览（分位数法）
q1, q3 = df["amount"].quantile([0.25, 0.75])
iqr = q3 - q1
outliers = df[(df["amount"] < q1 - 1.5 * iqr) | (df["amount"] > q3 + 1.5 * iqr)]
print("异常值数量：", len(outliers))
```

## 易错点
- 不做数据概览就直接建模，忽略缺失、重复和字段类型错误。
- 用均值代替整体认知，忽略数据强烈偏态时的中位数与分布。
- 看到相关性就下因果结论，例如"销量高是因为客单价高"缺乏依据。
- 缺失比例很小就删除、比例很大仍删除，未按实际情况权衡。
- 清洗顺序混乱，未保留原始数据副本导致无法回溯。

## 自测题
1. EDA 阶段查看每列缺失比例应使用哪个表达式？
2. 判断：两组数据相关系数为 0.9，说明其中一个是另一个的原因。
3. 描述一套完整的数据分析流程。

> 答案：1 `df.isnull().mean()`；2 错（相关不等于因果）；3 明确问题→获取数据→理解与清洗→EDA→建模/统计→可视化→结论与建议。

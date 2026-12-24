# Pandas 分组与聚合

## 概念
- `groupby` 按一个或多个键把数据分组，再对每组应用聚合函数，是"拆分-应用-合并"的核心操作。
- 常用聚合：`sum()`、`mean()`、`count()`、`max()`、`min()`、`median()`、`nunique()`。
- `agg()` 可对不同列指定不同聚合函数，并可自定义函数。
- `transform()` 返回与原表同长度的结果，常用于组内标准化或填充组内均值。
- `sort_values()` 对结果排序；`reset_index()` 把分组键还原成普通列。

## 代码示例
```python
import pandas as pd

df = pd.read_csv("orders.csv")

# 单列分组聚合
g = df.groupby("category")["amount"].sum().sort_values(ascending=False)
print(g)

# 多列分组 + 多种聚合
summary = (df.groupby(["category", "region"])
             .agg(total=("amount", "sum"),
                  avg=("amount", "mean"),
                  cnt=("amount", "count"))
             .reset_index())
print(summary.head())

# 返回同长度结果：组内均值填充
df["category_mean"] = df.groupby("category")["amount"].transform("mean")

# 保留分组键为普通列
cnt = df.groupby("category", as_index=False)["amount"].count()
print(cnt)
```

## 易错点
- 分组后分组键变成索引，忘记 `reset_index()` 会导致列名缺失。
- `agg` 中误用列名索引，应写 `新列名=("原列名", "聚合函数")` 的命名聚合形式。
- 对高基数键（如订单 id）大量 `apply` 自定义函数会明显变慢，优先用内置聚合。
- 分组键中存在 `NaN` 时默认会被丢弃，需要时可先填充或用 `dropna=False`。
- 聚合结果与原始数据行数不同时，直接赋值给原表列会报错，应改用 `transform`。

## 自测题
1. 统计每个城市每个品类的销售额总和，应该怎样分组？
2. 判断：`groupby().sum()` 的结果中，分组键默认会保留为普通列。
3. `transform("mean")` 返回的结果长度与原表相同吗？

> 答案：1 按 `["城市", "品类"]` 分组后对销售额 `sum()`；2 错（默认成为索引）；3 相同。

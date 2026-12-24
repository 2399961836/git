# Pandas 数据清洗

## 概念
- **缺失值处理**：`isnull()` 判断，`dropna()` 删除，`fillna()` 填充（均值/中位数/众数/前向填充）。
- **重复值处理**：`duplicated()` 判断重复，`drop_duplicates()` 去重。
- **类型转换**：`astype()`、`pd.to_numeric(errors="coerce")`、`pd.to_datetime()`。
- **异常值处理**：描述统计、箱线图 IQR 法识别，可截断或替换。
- 清洗后通常执行 `reset_index(drop=True)` 重置索引。

## 代码示例
```python
import pandas as pd

df = pd.read_csv("sales.csv")

# 缺失值
print(df.isnull().sum())
df["amount"] = df["amount"].fillna(df["amount"].median())
df = df.dropna(subset=["order_id"])

# 重复值
df = df.drop_duplicates()

# 类型转换
df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
df["date"] = pd.to_datetime(df["date"])

# 异常值：用 IQR 上限截断
q1, q3 = df["amount"].quantile([0.25, 0.75])
iqr = q3 - q1
df["amount"] = df["amount"].clip(upper=q3 + 1.5 * iqr)

df = df.reset_index(drop=True)
print(df.shape, df.isnull().sum().sum())
```

## 易错点
- `fillna` 填充时没注意列的数据类型，整数列含缺失值会变成浮点。
- 对含缺失值的列直接 `astype(int)` 会报 `TypeError`，需先填充或转换。
- 删除行后忘记 `reset_index(drop=True)`，索引不连续影响后续合并与切片。
- `errors="coerce"` 会把非法值变成 `NaN`，需检查转换后缺失数量是否异常增加。
- 只删除缺失行不看比例，可能丢失大量有效数据，应先统计缺失比例再决定策略。

## 自测题
1. 判断：`drop_duplicates()` 会删除重复的列。
2. 某数值列含 5% 缺失值，一般优先用哪种方法处理比较合适？
3. `"abc"` 用 `pd.to_numeric(..., errors="coerce")` 转换后得到什么？

> 答案：1 错（删除重复行）；2 中位数或均值填充（比例小也可删除）；3 `NaN`。

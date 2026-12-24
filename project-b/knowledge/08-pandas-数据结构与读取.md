# Pandas 数据结构与数据读取

## 概念
- Pandas 核心结构：`Series`（一维带索引）与 `DataFrame`（二维表格，有行索引和列名）。
- 常用读取：`pd.read_csv()`、`pd.read_excel()`；`encoding` 处理中文编码，`index_col` 指定索引列。
- 查看数据：`head()`、`tail()`、`shape`、`columns`、`dtypes`、`info()`、`describe()`。
- 选择数据：`df["列名"]` 取列，`df.loc[行, 列]` 按标签，`df.iloc[行, 列]` 按位置。
- 缺失概览：`df.isnull().sum()` 统计每列缺失数。

## 代码示例
```python
import pandas as pd

df = pd.read_csv("sales.csv", encoding="utf-8")
print(df.shape)              # (行数, 列数)
print(df.head(3))
print(df.info())             # 列名、非空数量、类型
print(df.describe())         # 数值列统计摘要

# 选取数据
print(df["amount"].head())           # 取一列
print(df.loc[0, "amount"])           # 标签索引
print(df.iloc[0, 1])                 # 位置索引

# 缺失值统计
print(df.isnull().sum())

# 新增列
df["total"] = df["price"] * df["qty"]
```

## 易错点
- 混淆 `loc`（按标签）与 `iloc`（按位置），索引类型错误会报 `KeyError`。
- 读取含中文的 CSV 未指定 `encoding`（如 `utf-8` 或 `gbk`）导致乱码。
- 对筛选后的子集直接赋值可能触发 `SettingWithCopyWarning`，应使用 `.copy()`。
- `df.列名` 与 `df["列名"]` 在列名含空格或与属性同名时行为不同，优先用方括号。
- 忘记 `head()` 查看大表导致打印过量；描述统计前先确认列的类型。

## 自测题
1. `df.shape` 返回的 `(100, 5)` 表示什么？
2. 判断：`df.iloc[0, 1]` 是按列名和索引标签取数。
3. 如何快速查看每列有多少个缺失值？

> 答案：1 100 行 5 列；2 错（`iloc` 按位置）；3 `df.isnull().sum()`。

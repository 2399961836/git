# Pandas 合并与透视

## 概念
- `pd.concat()`：沿方向拼接多个表，`axis=0` 按行拼接，`axis=1` 按列拼接。
- `pd.merge()`：按关联键连接两张表，类似 SQL join，`how` 支持 `inner`、`left`、`right`、`outer`。
- `pivot_table()`：把长表转换为透视表，常用参数 `index`、`columns`、`values`、`aggfunc`。
- `melt()`：把宽表变回长表，`id_vars` 保留标识列，`value_vars` 指定要融化的列。
- 合并后用 `shape` 和缺失值检查结果是否符合预期。

## 代码示例
```python
import pandas as pd

orders = pd.DataFrame({"order_id": [1, 2], "customer_id": [10, 11], "amount": [100, 200]})
customers = pd.DataFrame({"customer_id": [10, 11, 12], "city": ["北京", "上海", "广州"]})

# 左连接：以订单表为主
m = orders.merge(customers, on="customer_id", how="left")
print(m)

# 按行拼接
other = pd.DataFrame({"order_id": [3], "customer_id": [13], "amount": [50]})
all_orders = pd.concat([orders, other], ignore_index=True)

# 透视表
df = pd.DataFrame({
    "region": ["北", "北", "南", "南"],
    "month": ["1月", "2月", "1月", "2月"],
    "amount": [10, 20, 30, 40],
})
pt = df.pivot_table(index="region", columns="month",
                    values="amount", aggfunc="sum")
print(pt)

# 宽表转长表
long = pt.reset_index().melt(id_vars="region",
                             var_name="month", value_name="amount")
```

## 易错点
- 关联键类型不一致（如一个 `int` 一个 `str`）会导致合并结果大量缺失。
- 右表键有重复时，合并后行数会膨胀，应先用 `drop_duplicates` 或检查键唯一性。
- `pivot_table` 遇到同一索引+列组合有多条记录时要用 `aggfunc` 指定聚合方式。
- `concat` 时列名不一致会自动取并集并填 `NaN`，需确认列对齐。
- 忘记 `ignore_index=True`，拼接后索引重复影响后续 `loc` 取值。

## 自测题
1. 需要保留左表全部记录，`merge` 的 `how` 应取什么？
2. 判断：`pd.concat` 只能按行拼接。
3. 想按地区为行、月份为列汇总销售额，应该使用哪个函数？

> 答案：1 `left`；2 错（`axis=1` 可按列拼接）；3 `pivot_table`（`index=地区, columns=月份, values=销售额, aggfunc="sum"`）。

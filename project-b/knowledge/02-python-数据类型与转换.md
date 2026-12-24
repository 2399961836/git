# Python 数据类型与转换

## 概念
- 基本数据类型：`int`（整数）、`float`（浮点数）、`str`（字符串）、`bool`（布尔值）、`NoneType`（空值）。
- `type(x)` 查看类型，`isinstance(x, int)` 判断类型。
- 类型转换函数：`int()`、`float()`、`str()`、`bool()`。
- 字符串格式化推荐 f-string：`f"得分 {score:.1f}"`。
- 浮点数存在二进制精度误差，比较时常用 `round()` 或 `math.isclose()`。

## 代码示例
```python
num_str = "123"
num = int(num_str)        # 字符串转整数
price = float("19.9")     # 转浮点数
text = str(100)           # 转字符串

print(type(num), num + 1)          # <class 'int'> 124
print(f"价格：{price:.2f}")         # 价格：19.90
print(0.1 + 0.2)                   # 0.30000000000000004
print(round(0.1 + 0.2, 2))         # 0.3
print(bool(""))                    # False
```

## 易错点
- 字符串与数字直接相加会报 `TypeError`，如 `"1" + 1`，需先转换类型。
- `int("3.14")` 会报 `ValueError`，应先 `float("3.14")` 再取整。
- `bool("False")` 结果为 `True`，因为非空字符串都为真。
- `0.1 + 0.2 == 0.3` 为 `False`，浮点数不宜直接用 `==` 比较。
- 用 `None` 表示缺失，不要与 `0`、空字符串混用。

## 自测题
1. `int("3.14")` 的执行结果是什么？
2. 表达式 `bool("False")` 的值是？A. `False` B. `True`
3. 如何把字符串 `"12.5"` 转成数值并保留一位小数输出？

> 答案：1 报错 `ValueError`；2 B（非空字符串为 True）；3 先 `float("12.5")`，再用 `f"{x:.1f}"` 输出。

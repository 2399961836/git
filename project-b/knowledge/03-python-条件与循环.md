# Python 条件与循环

## 概念
- 条件语句：`if / elif / else`，条件为真才执行对应分支。
- `for` 循环用于遍历序列，常配合 `range(start, stop, step)` 与 `enumerate()`。
- `while` 循环在条件为真时重复执行。
- 循环控制：`break` 跳出整个循环，`continue` 跳过本次进入下一次，`pass` 占位。
- 列表推导式可简洁生成列表：`[x * 2 for x in nums]`。

## 代码示例
```python
score = 85
if score >= 90:
    level = "优秀"
elif score >= 60:
    level = "及格"
else:
    level = "不及格"
print(level)                     # 及格

total = 0
for i in range(1, 6):            # 1 到 5
    if i == 4:
        continue                 # 跳过 4
    total += i
print(total)                     # 11

n = 0
while n < 3:
    n += 1                       # 更新循环变量
print(n)                         # 3

squares = [x * x for x in range(5)]
print(squares)                   # [0, 1, 4, 9, 16]
```

## 易错点
- 混淆 `=`（赋值）与 `==`（比较）。
- `while` 循环忘记更新循环变量，导致死循环。
- 在 `for` 循环中遍历列表的同时删除元素，会造成漏元素，应遍历副本。
- `for i in range(n)` 的范围是 `0` 到 `n-1`，不包含 `n`。
- 条件语句块缩进不一致导致逻辑错误或 `IndentationError`。

## 自测题
1. 判断：`break` 和 `continue` 作用相同。
2. `for i in range(1, 5)` 会依次得到哪些数字？
3. 写出计算 1 到 100 累加的 `for` 循环代码。

> 答案：1 错（`break` 结束循环，`continue` 跳过本次）；2 `1, 2, 3, 4`；3 `s = 0; for i in range(1, 101): s += i`。

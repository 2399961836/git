# NumPy 向量化运算与索引

## 概念
- **向量化**：用数组整体运算代替 Python 循环，代码更短、速度更快。
- **广播**：不同形状数组运算时按规则自动对齐扩展。
- **索引与切片**：支持位置索引、切片、二维 `arr[行, 列]`。
- **布尔索引**：用条件表达式生成掩码筛选元素，如 `arr[arr > 3]`。
- 常用聚合函数：`sum`、`mean`、`std`、`min`、`max`、`np.where`。

## 代码示例
```python
import numpy as np

scores = np.array([88, 72, 95, 60])
print(scores[scores >= 80])          # [88 95] 布尔索引
print(scores.mean(), scores.std())   # 78.75 13.74...

# 向量化运算
penalty = np.array([2, 2, 2, 2])
print(scores - penalty)              # [86 70 93 58]

# 广播：每个元素加 5
print(scores + 5)                    # [93 77 100 65]

# 二维索引与切片
mat = np.array([[1, 2, 3], [4, 5, 6]])
print(mat[0, 1])                     # 2
print(mat[:, 1])                     # [2 5]
print(mat[mat > 3])                  # [4 5 6]

# 条件替换
print(np.where(scores < 80, 0, scores))  # [88 0 95 0]
```

## 易错点
- 数组切片得到的是**视图**，修改切片会影响原数组；需要独立副本用 `.copy()`。
- 布尔索引数组长度必须与原数组一致，否则报 `IndexError`。
- 广播不是任意形状都能对齐：从后往前逐维比较，需相等或其中一个为 1。
- 在 Python 循环里对数组逐个元素赋值很慢，优先用向量化写法。
- `np.where(条件, x, y)` 返回新数组，不会原地修改原数组。

## 自测题
1. `arr = np.array([1, 2, 3, 4])`，`arr[arr % 2 == 0]` 的结果是？
2. 判断：对 NumPy 数组切片后修改，原数组不受影响。
3. 用向量化方式把数组中小于 0 的数替换为 0。

> 答案：1 `[2 4]`；2 错（切片是视图，会影响原数组）；3 `np.where(arr < 0, 0, arr)`。

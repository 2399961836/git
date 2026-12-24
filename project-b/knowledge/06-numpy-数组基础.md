# NumPy 数组基础

## 概念
- NumPy 的核心是 `ndarray`（多维数组），提供高效向量化计算。
- 常用创建方式：`np.array()`、`np.zeros()`、`np.ones()`、`np.arange()`、`np.linspace()`。
- 基本属性：`shape`（形状）、`ndim`（维度）、`dtype`（元素类型）、`size`（元素总数）。
- `reshape()` 改变形状但不改变元素总数；`astype()` 转换元素类型。
- 与列表不同，数组支持逐元素运算，如 `arr * 2`。

## 代码示例
```python
import numpy as np

arr = np.array([1, 2, 3, 4])
print(arr.shape, arr.dtype)      # (4,) int64

zero = np.zeros((2, 3))          # 2 行 3 列全 0
ones = np.ones((2, 3))           # 全 1
seq = np.arange(0, 10, 2)        # [0 2 4 6 8]

mat = np.array([[1, 2], [3, 4]])
print(mat.ndim, mat.size)        # 2 4
print(mat.reshape(4))            # 拉平为 [1 2 3 4]

prices = arr.astype(float)
print(prices * 2)                # [2. 4. 6. 8.]
```

## 易错点
- Python 列表 `[1, 2] * 2` 是重复元素，而 `np.array([1, 2]) * 2` 是逐元素乘 2。
- `reshape` 前后元素总数必须一致，否则报 `ValueError`。
- 数组里混入字符串，`dtype` 会变成字符串类型，导致无法做数值计算。
- 需要浮点结果时提前用 `astype(float)`，否则整数除法可能不符合预期。
- 创建数组时传入列表长度不一致会报错，二维数组需保证每行等长。

## 自测题
1. `np.array([1, 2, 3, 4]).reshape(2, 2)` 的 `shape` 是什么？
2. 判断：`np.arange(0, 5)` 生成的数组包含 5。
3. 数组 `arr = np.array([1, 2, 3])`，`arr * 3` 的结果是什么？

> 答案：1 `(2, 2)`；2 错（不包含 5）；3 `[3 6 9]`（逐元素相乘）。

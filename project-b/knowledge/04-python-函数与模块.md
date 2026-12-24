# Python 函数与模块

## 概念
- 函数用 `def` 定义，把一段可复用逻辑封装起来；可接收参数并返回结果。
- 参数类型：位置参数、默认参数、关键字参数、可变参数 `*args` / `**kwargs`。
- 没有 `return` 语句时函数默认返回 `None`。
- 模块是 `.py` 文件，通过 `import 模块名` 或 `from 模块名 import 函数名` 导入。
- `if __name__ == "__main__":` 用于区分"直接运行"与"被导入"。

## 代码示例
```python
def clean_score(score, bonus=0):
    """清洗分数并加上加分项"""
    if score < 0:
        return 0
    return score + bonus

print(clean_score(80))            # 80
print(clean_score(80, bonus=5))   # 85

# 多返回值（元组解包）
def stats(nums):
    return min(nums), max(nums)

low, high = stats([3, 7, 2])
print(low, high)                  # 2 7

# 模块导入
import math
from math import sqrt
print(math.pi, sqrt(16))          # 3.141592653589793 4.0
```

## 易错点
- 忘记 `return`，结果得到 `None` 却以为返回了值。
- 默认参数不要使用可变对象（如 `=[]`），容易被多次调用共享修改。
- 关键字参数必须写在位置参数后面。
- 函数内修改全局变量需先声明 `global`，否则会创建局部变量。
- 导入模块时执行了模块顶层代码，可用 `if __name__ == "__main__":` 隔离。

## 自测题
1. 没有写 `return` 的函数默认返回什么？
2. 判断：`def f(a=1, b):` 这个函数定义是合法的。
3. 写出把列表中的负数替换为 0 的函数 `clamp(nums)`。

> 答案：1 `None`；2 错（默认参数不能在前）；3 可用 `[x if x >= 0 else 0 for x in nums]` 返回。

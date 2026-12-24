# Python 数据结构

## 概念
- **列表 list**：有序、可变，支持索引与切片；常用 `append`、`extend`、`insert`、`remove`、`pop`、`sort`。
- **字典 dict**：键值对集合，按键访问；常用 `get`、`keys`、`values`、`items`、`update`。
- **元组 tuple**：有序、不可变，常用于固定结构的数据。
- **集合 set**：无序、元素不重复，支持并集 `|`、交集 `&`、差集 `-`。
- 索引从 0 开始，负数表示倒数位置；切片 `lst[start:stop:step]` 不包含 `stop`。

## 代码示例
```python
scores = [88, 72, 95]
scores.append(60)            # [88, 72, 95, 60]
scores.sort(reverse=True)    # [95, 88, 72, 60]
print(scores[0], scores[-1]) # 95 60

student = {"name": "小明", "score": 88}
print(student.get("name"))          # 小明
print(student.get("age", "未知"))    # 未知，避免 KeyError
student["age"] = 20
for k, v in student.items():
    print(k, v)

point = (3, 4)               # 元组不可修改
tags = set(["python", "数据", "python"])
print(tags)                  # {'python', '数据'}，自动去重
```

## 易错点
- 索引越界触发 `IndexError`，取元素前先判断长度。
- 字典键不存在直接 `d[key]` 会触发 `KeyError`，优先用 `get()`。
- 元组不可修改，执行 `point[0] = 5` 会触发 `TypeError`。
- 列表切片返回新列表，而某些操作（如 `sort()`）是原地修改并返回 `None`。
- `a = b` 是引用赋值，修改 `b` 会影响 `a`，需要副本时用 `b.copy()`。

## 自测题
1. 列表 `[10, 20, 30, 40][1:3]` 的结果是？
2. 判断：元组定义后可以修改其中的元素。
3. 如何统计字符串列表中有多少个不重复元素？

> 答案：1 `[20, 30]`；2 错；3 转成 `set` 后取 `len()`。

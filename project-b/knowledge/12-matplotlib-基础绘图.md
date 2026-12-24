# Matplotlib 基础绘图

## 概念
- 常用入口：`import matplotlib.pyplot as plt`，用 `plt.plot`、`plt.bar`、`plt.scatter`、`plt.hist` 绘图。
- 常见图表用途：趋势看折线图，类别对比看柱状图，两个变量关系看散点图，分布看直方图或箱线图。
- 图表要素：标题 `title`、坐标轴标签 `xlabel/ylabel`、图例 `legend`、网格 `grid`、保存 `savefig`。
- 中文显示需设置字体：`plt.rcParams["font.sans-serif"] = ["SimHei"]` 并关闭负号乱码。
- 多子图可用 `plt.subplot(行, 列, 序号)` 或 `fig, axes = plt.subplots()`。

## 代码示例
```python
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["SimHei"]   # 显示中文
plt.rcParams["axes.unicode_minus"] = False     # 正常显示负号

months = ["1月", "2月", "3月"]
sales = [120, 150, 180]

plt.figure(figsize=(6, 4))
plt.plot(months, sales, marker="o", label="销售额")
plt.title("一季度销售额趋势")
plt.xlabel("月份")
plt.ylabel("销售额（万元）")
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("sales_trend.png", dpi=150)
plt.show()

# 柱状图对比类别
categories = ["A", "B", "C"]
values = [30, 50, 20]
plt.bar(categories, values, color=["#4C72B0", "#DD8452", "#55A868"])
plt.title("各类别销量对比")
plt.show()
```

## 易错点
- 未设置中文字体，标题和标签出现方块乱码。
- 调用 `plt.legend()` 前绘图语句没设置 `label`，图例空白。
- 同一张图里多次 `plt.plot` 后重复调用 `plt.show()` 导致图表异常。
- 忘记 `plt.tight_layout()`，子图标签重叠。
- 图省事只用默认图，没有根据"趋势/对比/关系/分布"选对图表类型。

## 自测题
1. 要展示 12 个月的销售额变化趋势，适合用什么图？
2. 判断：Matplotlib 默认就能正确显示中文标题。
3. 想在折线图上显示"销售额"图例，需要做哪两步？

> 答案：1 折线图 `plt.plot`；2 错（需设置中文字体）；3 绘图时设置 `label="销售额"`，再调用 `plt.legend()`。

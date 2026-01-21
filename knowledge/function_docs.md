# ChatBI 可用函数文档

## 月度汇总查询

### get_monthly_summary
查询某月的整体销售汇总数据。

**参数**:
- `year_month`: 月份，格式为 'YYYY-MM'，如 '2026-01'

**返回**:
- total_quantity: 总销量
- total_revenue: 总销售额
- avg_price: 平均单价
- sku_count: SKU数量

**适用问题**:
- "2026年1月整体销售情况如何？"
- "上个月的销售额是多少？"

---

### get_monthly_by_category
查询某月按品类分类的销售数据。

**参数**:
- `year_month`: 月份，格式为 'YYYY-MM'

**返回**:
- 各品类的销量、销售额、占比

**适用问题**:
- "各品类的销售占比是多少？"
- "哪个品类卖得最好？"

---

## 单品查询

### get_sku_monthly_metrics
查询某个SKU在某月的销售数据。

**参数**:
- `sku_id`: SKU编号，如 'SKU001'
- `year_month`: 月份

**返回**:
- SKU的销量、销售额、平均单价、销售额占比

**适用问题**:
- "可口可乐1月卖了多少？"
- "SKU001的销售情况"

---

### get_sku_metrics_by_name
通过商品名称（模糊匹配）查询销售数据。

**参数**:
- `sku_name_query`: 商品名称关键词
- `year_month`: 月份

**返回**:
- 匹配SKU的销售数据

**适用问题**:
- "可乐这个月卖了多少？"
- "方便面的销售额"

---

## 对比分析

### get_yoy_comparison
同比分析：与去年同期对比。

**参数**:
- `year_month`: 当前月份
- `metric`: 指标类型，'revenue'（销售额）或 'quantity'（销量）

**返回**:
- 当期数值、去年同期数值、变化量、变化率

**适用问题**:
- "今年1月和去年同期相比如何？"
- "销售额同比增长了多少？"

---

### get_mom_comparison
环比分析：与上月对比。

**参数**:
- `year_month`: 当前月份
- `metric`: 指标类型

**返回**:
- 当期数值、上期数值、变化量、变化率

**适用问题**:
- "这个月比上个月怎么样？"
- "环比增长率是多少？"

---

### get_sku_yoy_comparison
单品同比分析。

**参数**:
- `sku_id`: SKU编号
- `year_month`: 当前月份
- `metric`: 指标类型

**返回**:
- SKU的同比变化数据

**适用问题**:
- "可口可乐今年1月同比表现如何？"

---

## 排名分析

### get_top_skus
销售排名：按销售额或销量排名。

**参数**:
- `year_month`: 月份
- `metric`: 排名依据，'revenue' 或 'quantity'
- `top_n`: 返回数量，默认5
- `ascending`: 是否升序（True为最差，False为最好）

**返回**:
- 排名列表，包含SKU信息和数值

**适用问题**:
- "销量最高的5个商品"
- "哪些商品销售额最低？"

---

### get_top_growth_skus
增长排名：按增长率排名。

**参数**:
- `year_month`: 当前月份
- `comparison_type`: 'YoY'（同比）或 'MoM'（环比）
- `metric`: 指标类型
- `top_n`: 返回数量
- `ascending`: True为下滑最多，False为增长最快

**返回**:
- 增长排名列表

**适用问题**:
- "销量增长最快的商品有哪些？"
- "哪些商品同比下滑最严重？"

---

## 诊断分析

### decompose_revenue_change
销售额变化拆解：分析变化是由销量还是价格驱动。

**参数**:
- `year_month`: 当前月份
- `comparison_type`: 'YoY' 或 'MoM'

**返回**:
- 销量效应、价格效应、主要驱动因素

**适用问题**:
- "销售额下降是因为销量还是价格？"
- "增长主要靠什么驱动？"

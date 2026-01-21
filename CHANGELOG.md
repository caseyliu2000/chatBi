# Changelog

记录 ChatBI 项目的版本更新和功能变化。

---

## [v0.2.1] - 2026-01-21

**分支**: `dev02/mvpImprove`

### 问题修复

#### 中文搜索不准确
- **问题**: Gemini Embedding 对中文语义理解不佳，搜索"可口可乐"匹配到"统一方便面"
- **解决**: 切换到 **BGE 中文模型** + **混合检索**

### 新增功能

#### 1. BGE 中文 Embedding
- 切换到 `BAAI/bge-large-zh-v1.5`（目前中文 Embedding 效果最好的开源模型）
- 首次运行会自动下载模型（约 1.3GB）
- 离线可用，无需 API Key

#### 2. 混合检索（Hybrid Search）
- **精确匹配优先**: 关键词/别名完全匹配时直接返回
- **向量检索兜底**: 精确匹配无结果时使用语义检索
- 大幅提升 SKU 搜索准确率

```
搜索流程：
用户输入 → 精确匹配（SKU名/别名）→ 匹配成功 → 返回结果
                ↓ 匹配失败
           向量检索（BGE语义匹配）→ 返回结果
```

### 文件变更

| 文件 | 变更类型 | 说明 |
|------|----------|------|
| `src/rag_engine.py` | 修改 | 切换到 BGE + 实现混合检索 |
| `requirements.txt` | 修改 | 添加 `sentence-transformers` 依赖 |

### 技术细节
- 新增 `_build_sku_index()` 方法构建关键词索引
- 新增 `_exact_match_sku()` 方法实现精确匹配
- 修改 `search_sku()` 方法实现混合检索逻辑

---

## [v0.2.0] - 2026-01-21

**分支**: `dev02/mvpImprove`

### 新增功能

#### 1. Embedding 升级（已在 v0.2.1 替换）
- 从本地 `sentence-transformers` 切换到 Gemini Embedding
- 中文语义检索质量有提升，但仍有不准确问题

#### 2. 年度汇总查询
新增全年销售数据查询能力：

| 函数名 | 说明 |
|--------|------|
| `get_yearly_summary(year)` | 获取某年的整体销售汇总 |
| `get_sku_yearly_metrics(sku_id, year)` | 获取单品全年销售数据 |
| `search_sku_yearly_metrics(product_name, year)` | 通过商品名模糊搜索全年数据 |

**适用问题**：
- "2025年整体销售情况如何？"
- "可口可乐去年全年卖了多少？"
- "25年的销售量如何"

#### 3. 自定义时间段查询
新增灵活的时间段查询能力：

| 函数名 | 说明 |
|--------|------|
| `get_period_summary(start_month, end_month)` | 获取自定义时间段的销售汇总 |
| `get_sku_period_metrics(sku_id, start_month, end_month)` | 获取单品在指定时间段的销售数据 |

**适用问题**：
- "2025年上半年（1-6月）的销售情况"
- "去年Q4的销售额"
- "SKU001在1月到6月的表现"

### 文件变更

| 文件 | 变更类型 | 说明 |
|------|----------|------|
| `src/rag_engine.py` | 修改 | 切换到 Gemini Embedding |
| `src/calculator.py` | 修改 | 新增 4 个计算函数 |
| `src/tools.py` | 修改 | 新增 5 个 Function Calling schema |
| `knowledge/function_docs.md` | 修改 | 新增年度和时间段查询的文档 |

### 技术改进
- 基于 `docs/02rag_issue.md` 中发现的问题进行优化
- 解决"工具能力不足"问题：用户可查询全年/任意时间段数据
- 提升 RAG 检索精度：Gemini Embedding 对中文支持更好

---

## [v0.1.0] - 2026-01-21

**分支**: `main` / `dev01`

### 初始版本

#### 核心功能
- 基于 RAG 的 CLI 聊天系统
- ChromaDB 向量数据库存储知识库
- OpenAI/Gemini Function Calling 工具调用
- LiteLLM 多模型支持（OpenAI、Gemini）

#### 月度查询工具
- `get_monthly_summary` - 月度销售汇总
- `get_monthly_by_category` - 按品类分类查询
- `get_sku_monthly_metrics` - 单品月度查询
- `search_and_get_sku_metrics` - 商品模糊搜索

#### 对比分析工具
- `get_yoy_comparison` - 同比分析（YoY）
- `get_mom_comparison` - 环比分析（MoM）
- `get_sku_yoy_comparison` - 单品同比分析

#### 排名分析工具
- `get_top_skus` - 销售排名
- `get_top_growth_skus` - 增长排名

#### 诊断分析工具
- `decompose_revenue_change` - 销售额变化拆解（量价分析）

### 知识库
- `sku_metadata.json` - SKU 商品元数据
- `metric_definitions.md` - 业务指标定义
- `function_docs.md` - 工具函数文档

### 文档
- `docs/01rag_understanding.md` - RAG 核心概念说明
- `docs/02rag_issue.md` - RAG 实践问题总结

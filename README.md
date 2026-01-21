# ChatBI - 零售销售数据分析助手

基于 RAG + Function Calling 的 CLI 聊天系统，通过自然语言查询零售销售数据。

支持 **OpenAI** 和 **Google Gemini** 模型。

## 功能特性

- **自然语言查询**：用自然语言提问，获取销售数据分析结果
- **混合检索 (Hybrid Search)**：
  - 精确匹配优先（SKU 名称、别名）
  - BGE 中文向量检索兜底（语义匹配）
  - 支持"可乐"→"可口可乐"、"百事可乐"的智能匹配
- **多维度分析**：
  - 月度汇总（销量、销售额、均价）
  - **年度汇总**（全年销售数据）
  - **自定义时间段**（如 Q1、上半年）
  - 品类分析
  - 单品分析
  - 同比/环比对比
  - 销售排名
  - 销售额变化拆解（销量效应 vs 价格效应）
- **计算与生成分离**：所有数值由代码计算，LLM 不猜测数字
- **低幻觉设计**：数据不足时明确提示，不编造答案
- **多模型支持**：通过 LiteLLM 支持 OpenAI、Gemini 等多种 LLM

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

```bash
# 复制环境变量示例文件
cp .env.example .env

# 编辑 .env 文件，配置 LLM
```

**使用 Gemini（推荐）**:
```env
LLM_MODEL=gemini/gemini-2.0-flash
GEMINI_API_KEY=your-gemini-api-key
```

**使用 OpenAI**:
```env
LLM_MODEL=gpt-4o
OPENAI_API_KEY=sk-your-openai-api-key
```

### 3. 运行程序

```bash
python main.py
```

> **注意**: 首次运行会下载 BGE 中文 Embedding 模型（约 1.3GB），请耐心等待。

## 使用示例

```
您: 2026年1月整体销售情况如何？

ChatBI: 在 2026年1月，整体销售表现如下：
- 总销售额：12,098.5 元
- 总销量：3,840 件
- 平均单价：3.15 元
- SKU 数量：10 个

销售额较上月环比增长 8.2%，主要由销量增长驱动。
```

```
您: 可口可乐25年全年卖了多少？

ChatBI: 可口可乐 500ml 在 2025 年的销售数据：
- 全年总销量：945 件
- 全年总销售额：3,307.5 元
- 各月销售趋势：1月增长，12月达到峰值
```

```
您: 百事可乐呢？

ChatBI: 百事可乐 500ml 在 2025 年的销售数据：
- 全年总销量：775 件
- 全年总销售额：2,712.5 元
```

```
您: 销量增长最快的 5 个商品是哪些？

ChatBI: 2026年1月同比销量增长最快的 Top 5 商品：
1. 乐事薯片 +38.9%
2. 农夫山泉 +21.4%
...
```

## 支持的问题类型

### 月度分析
- "2026年1月整体销售情况如何？"
- "这个月和上个月相比怎么样？"

### 年度分析
- "2025年整体销售情况如何？"
- "可口可乐去年全年卖了多少？"
- "25年的销售量如何？"

### 自定义时间段
- "2025年上半年的销售情况"
- "去年Q4的销售额"
- "1月到6月SKU001的表现"

### 单品分析
- "可口可乐1月卖了多少？"
- "SKU001 的同比表现如何？"
- "百事可乐呢？"（支持上下文关联）

### 排名分析
- "销量最高的 5 个商品"
- "哪些商品销售额下滑最多？"

### 诊断分析
- "销售额下降是因为销量还是价格？"
- "各品类的销售占比"

## 项目结构

```
chatBi/
├── main.py                 # CLI 入口
├── config.py               # 配置管理
├── requirements.txt        # 依赖
├── .env.example            # 环境变量示例
├── CHANGELOG.md            # 更新日志
├── data/
│   ├── sales.csv           # 销售数据
│   └── calendar.csv        # 日历辅助表
├── knowledge/
│   ├── sku_metadata.json   # SKU 元数据（含别名，用于精确匹配）
│   ├── metric_definitions.md
│   └── function_docs.md
├── docs/
│   ├── 01rag_understanding.md  # RAG 概念说明
│   └── 02rag_issue.md          # RAG 实践问题
├── src/
│   ├── data_loader.py      # 数据加载
│   ├── calculator.py       # 指标计算引擎
│   ├── rag_engine.py       # RAG 检索引擎（混合检索）
│   ├── llm_agent.py        # LLM Agent
│   └── tools.py            # Function Calling 工具
└── tests/
    └── test_calculator.py
```

## 技术栈

- **Python 3.10+**
- **LiteLLM** - 多模型支持（OpenAI、Gemini）
- **BGE-large-zh-v1.5** - 中文 Embedding 模型
- **ChromaDB** - 向量数据库
- **Pandas** - 数据处理
- **Rich** - CLI 美化

## 运行测试

```bash
pytest tests/ -v
```

## 注意事项

1. 需要有效的 API Key（OpenAI 或 Gemini）
2. 首次运行会下载 BGE 模型（约 1.3GB），需要较长时间
3. 数据为模拟数据，仅供演示
4. 推荐使用 Gemini API（免费额度充足）

## 项目文档

- [RAG 核心概念](docs/01rag_understanding.md) - 理解 RAG 的工作原理
- [RAG 实践问题](docs/02rag_issue.md) - 开发中遇到的问题和解决方案
- [更新日志](CHANGELOG.md) - 版本更新记录

## License

MIT

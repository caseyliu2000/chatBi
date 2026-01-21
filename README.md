# ChatBI - 零售销售数据分析助手

基于 RAG + OpenAI Function Calling 的 CLI 聊天系统，通过自然语言查询零售销售数据。

## 功能特性

- **自然语言查询**：用自然语言提问，获取销售数据分析结果
- **RAG 智能检索**：支持商品名称模糊匹配（如"红色可乐"→"可口可乐"）
- **多维度分析**：
  - 月度汇总（销量、销售额、均价）
  - 品类分析
  - 单品分析
  - 同比/环比对比
  - 销售排名
  - 销售额变化拆解（销量效应 vs 价格效应）
- **计算与生成分离**：所有数值由代码计算，LLM 不猜测数字
- **低幻觉设计**：数据不足时明确提示，不编造答案

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

```bash
# 复制环境变量示例文件
cp .env.example .env

# 编辑 .env 文件，填入你的 OpenAI API Key
# OPENAI_API_KEY=sk-your-api-key-here
```

### 3. 运行程序

```bash
python main.py
```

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
您: 可乐这个月卖了多少？

ChatBI: 找到匹配商品「可口可乐 500ml」，2026年1月销售数据：
- 销量：380 件
- 销售额：1,330 元
- 占总销售额比例：11.0%
```

```
您: 销量增长最快的 5 个商品是哪些？

ChatBI: 2026年1月同比销量增长最快的 Top 5 商品：
1. 乐事薯片 +38.9%
2. 农夫山泉 +21.4%
...
```

## 支持的问题类型

### 总体趋势
- "2026年1月整体销售情况如何？"
- "这个月和上个月相比怎么样？"

### 单品分析
- "可口可乐1月卖了多少？"
- "SKU001 的同比表现如何？"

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
├── data/
│   ├── sales.csv           # 销售数据
│   └── calendar.csv        # 日历辅助表
├── knowledge/
│   ├── sku_metadata.json   # SKU 元数据
│   ├── metric_definitions.md
│   └── function_docs.md
├── src/
│   ├── data_loader.py      # 数据加载
│   ├── calculator.py       # 指标计算引擎
│   ├── rag_engine.py       # RAG 检索引擎
│   ├── llm_agent.py        # LLM Agent
│   └── tools.py            # Function Calling 工具
└── tests/
    └── test_calculator.py
```

## 技术栈

- **Python 3.10+**
- **OpenAI GPT-4o** - LLM 推理
- **ChromaDB** - 向量数据库
- **Pandas** - 数据处理
- **Rich** - CLI 美化

## 运行测试

```bash
pytest tests/ -v
```

## 注意事项

1. 需要有效的 OpenAI API Key
2. 首次运行会初始化向量数据库，可能需要几秒钟
3. 数据为模拟数据，仅供演示

## License

MIT

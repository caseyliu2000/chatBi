---
name: RAG ChatBI CLI
overview: 构建一个基于 RAG + OpenAI Function Calling 的 CLI 零售数据分析聊天系统，实现自然语言查询销售数据并获得业务洞察。
todos:
  - id: setup-project
    content: 创建项目结构、requirements.txt 和配置管理
    status: completed
  - id: prepare-data
    content: 生成模拟销售数据 CSV 和日历辅助表
    status: completed
  - id: impl-calculator
    content: 实现指标计算引擎（聚合、同比、环比、排名）
    status: completed
  - id: impl-rag
    content: 实现 RAG 引擎（ChromaDB + 知识库文档）
    status: completed
    dependencies:
      - setup-project
  - id: impl-tools
    content: 定义 Function Calling schema 和工具函数
    status: completed
    dependencies:
      - impl-calculator
  - id: impl-agent
    content: 实现 LLM Agent 主逻辑
    status: completed
    dependencies:
      - impl-rag
      - impl-tools
  - id: impl-cli
    content: 实现 CLI 入口和多轮对话
    status: completed
    dependencies:
      - impl-agent
---

# RAG ChatBI CLI 开发计划

## 技术栈确认

| 组件 | 选型 |

|------|------|

| 语言 | Python 3.10+ |

| LLM | OpenAI GPT-4o |

| 向量数据库 | ChromaDB |

| 数据存储 | CSV 文件 |

| 函数调用 | OpenAI Function Calling |

## 系统架构

```mermaid
flowchart TB
    subgraph input [用户输入层]
        CLI[CLI 终端]
    end
    
    subgraph rag [RAG 检索层]
        ChromaDB[(ChromaDB)]
        SKU[SKU元数据]
        MetricDef[指标定义]
        FuncDoc[函数文档]
    end
    
    subgraph llm [LLM 处理层]
        OpenAI[OpenAI GPT-4o]
        FuncCall[Function Calling]
    end
    
    subgraph calc [计算层]
        CalcEngine[指标计算引擎]
        DataLoader[CSV 数据加载]
    end
    
    CLI --> OpenAI
    OpenAI --> ChromaDB
    ChromaDB --> SKU
    ChromaDB --> MetricDef
    ChromaDB --> FuncDoc
    OpenAI --> FuncCall
    FuncCall --> CalcEngine
    CalcEngine --> DataLoader
    CalcEngine --> OpenAI
    OpenAI --> CLI
```

## 项目结构

```
chatBi/
├── main.py                 # CLI 入口
├── config.py               # 配置管理（从.env读取）
├── requirements.txt        # 依赖
├── .gitignore              # Git 忽略文件
├── .env.example            # 环境变量示例（可提交）
├── .env                    # 实际环境变量（不提交）
├── data/
│   ├── sales.csv           # 销售数据
│   └── calendar.csv        # 日历辅助表
├── knowledge/
│   ├── sku_metadata.json   # SKU元数据（用于RAG）
│   ├── metric_definitions.md # 指标定义文档
│   └── function_docs.md    # 函数说明文档
├── src/
│   ├── __init__.py
│   ├── data_loader.py      # 数据加载模块
│   ├── calculator.py       # 指标计算引擎
│   ├── rag_engine.py       # RAG 检索引擎
│   ├── llm_agent.py        # LLM Agent + Function Calling
│   └── tools.py            # 工具函数定义（供Function Calling）
└── tests/
    └── test_calculator.py  # 计算逻辑测试
```

## 实现步骤

### 阶段一：基础设施搭建

1. 创建项目结构和依赖文件
2. 创建 `.gitignore`（忽略 `.env`、`__pycache__`、ChromaDB 数据等）
3. 创建 `.env.example` 和配置管理（从环境变量读取 API Key）
4. 准备模拟销售数据 CSV（包含2025-2026年数据）

### 阶段二：数据与计算层

4. 实现数据加载模块（Pandas 读取 CSV）
5. 实现指标计算引擎：

   - 月度聚合指标（销量、销售额、平均价格）
   - SKU级指标（销量/销售额、占比、环比、同比）
   - 排名指标（Top N 增长/下滑商品）

### 阶段三：RAG 检索层

6. 创建知识库文档（SKU元数据、指标定义、函数文档）
7. 实现 ChromaDB 向量存储与检索
8. SKU 模糊匹配功能

### 阶段四：LLM Agent 层

9. 定义 OpenAI Function Calling schema（tools 定义）
10. 实现 LLM Agent 主循环：

    - 接收用户输入
    - RAG 检索上下文
    - 调用 OpenAI API
    - 执行函数调用
    - 返回结果给 LLM 生成回答

### 阶段五：CLI 交互

11. 实现 CLI 主程序（支持多轮对话）
12. 添加错误处理和边界情况提示

## 核心文件说明

- **[src/calculator.py](src/calculator.py)**：所有确定性计算逻辑，确保数值不由 LLM 生成
- **[src/tools.py](src/tools.py)**：定义 Function Calling 的 schema 和对应的执行函数
- **[src/rag_engine.py](src/rag_engine.py)**：ChromaDB 初始化、文档嵌入、相似度检索
- **[src/llm_agent.py](src/llm_agent.py)**：OpenAI API 调用、对话管理、工具调用处理

## 关键设计要点

1. **计算与生成分离**：`calculator.py` 中的函数只返回结构化数据，LLM 只负责解释
2. **低幻觉保障**：数据缺失时返回明确错误信息，禁止 LLM 猜测数值
3. **RAG 三用途**：SKU 模糊匹配 + 指标定义理解 + 函数选择辅助
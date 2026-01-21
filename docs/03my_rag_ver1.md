# 我的 RAG + Function Calling 系统理解 (v1)

本文档记录对 ChatBI 项目的整体理解，帮助未来复用 RAG 架构到其他项目。

---

## 一、系统定位

这是一个 **RAG + Function Calling** 系统，让你可以用自然语言查询私有数据（如销售数据、个人笔记等），LLM 会：
1. 理解你的问题
2. 查找相关数据
3. 调用工具计算
4. 生成人类可读的回答

---

## 二、核心流程图

```
用户提问
   ↓
┌─────────────────────────────────────────────────────────┐
│                    LLM Agent                            │
│  ┌─────────────┐     ┌─────────────┐     ┌──────────┐ │
│  │  RAG 检索   │────→│ 理解意图    │────→│ 调用工具 │ │
│  │(找相关知识) │     │(选择函数)   │     │(计算数据) │ │
│  └─────────────┘     └─────────────┘     └──────────┘ │
└─────────────────────────────────────────────────────────┘
   ↓
生成回答
```

---

## 三、各模块详解

### 1. Embedding + 向量数据库

```
原始知识 → Embedding 模型 → 向量 → ChromaDB 存储
```

- **Embedding 的好坏直接决定检索质量**
- 本项目使用 **BGE-large-zh-v1.5**（中文效果最好的开源模型）
- 另外加了**混合检索**：精确匹配 + 向量检索，双保险

### 2. Knowledge 目录

| 文件 | 作用 | 谁使用 |
|------|------|--------|
| `function_docs.md` | 工具函数说明书 | RAG 检索 → 告诉 LLM "你有什么能力" |
| `metric_definitions.md` | 业务术语定义 | RAG 检索 → 告诉 LLM "同比/环比是什么意思" |
| `sku_metadata.json` | SKU 别名映射 | RAG 检索 → "红色可乐" = "可口可乐 500ml" |

**关键点**：这些文件是给 **RAG 检索** 用的，不是直接喂给 LLM。用户提问时，RAG 会找出最相关的片段，作为上下文提供给 LLM。

### 3. `rag_engine.py` - RAG 检索引擎

**职责**：
1. **初始化时**：加载 knowledge/ 下的文件 → 向量化 → 存入 ChromaDB
2. **查询时**：
   - 用户输入 → 向量化
   - 在 ChromaDB 中找最相似的文档
   - 返回相关的 SKU、指标定义、函数文档

**混合检索**（本项目的特色）：
```
用户输入 "可口可乐"
    ↓
精确匹配：在 sku_metadata.json 的 aliases 中查找
    ↓ 找到了
直接返回 SKU001
    ↓ 没找到
向量检索：用 BGE 计算语义相似度
```

### 4. `tools.py` - 工具定义与路由

有**两个职责**：

**职责 1：定义 Function Calling Schema（告诉 LLM 有什么工具）**

```python
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_yearly_summary",
            "description": "获取某年的整体销售汇总数据",
            "parameters": {
                "type": "object",
                "properties": {
                    "year": {"type": "integer", "description": "年份"}
                },
                "required": ["year"]
            }
        }
    },
    # ... 更多工具定义
]
```

这个 `TOOLS` 列表会发送给 LLM，LLM 看到后就知道"我可以调用 `get_yearly_summary(year=2025)` 这个函数"。

**职责 2：路由执行（连接 LLM 和 calculator）**

```python
def execute_tool(tool_name: str, arguments: dict):
    if tool_name == "get_yearly_summary":
        return calculator.get_yearly_summary(arguments["year"])
    elif tool_name == "get_sku_yearly_metrics":
        return calculator.get_sku_yearly_metrics(arguments["sku_id"], arguments["year"])
    # ...
```

LLM 决定调用哪个函数后，`execute_tool` 负责把请求转发给 `calculator.py` 中的真正实现。

### 5. `calculator.py` - 业务计算逻辑

真正的业务逻辑：读取数据、计算指标、返回结果。

```python
def get_yearly_summary(self, year: int) -> dict:
    # 从 pandas DataFrame 中筛选、聚合、计算
    return {
        "total_quantity": 1000,
        "total_revenue": 5000.0,
        ...
    }
```

### 6. `llm_agent.py` - LLM 代理

核心循环：

```python
while True:
    # 1. 调用 LLM，带上 TOOLS 定义
    response = litellm.completion(
        model=self.model,
        messages=self.conversation_history,
        tools=TOOLS  # 告诉 LLM 有什么工具可用
    )
    
    # 2. 如果 LLM 决定调用工具
    if response.tool_calls:
        for tool_call in response.tool_calls:
            # 执行工具
            result = execute_tool(tool_call.function.name, tool_call.arguments)
            # 把结果加入对话历史
            self.conversation_history.append({"role": "tool", "content": result})
        # 继续循环，让 LLM 看到工具结果后生成回答
    else:
        # 3. LLM 不再调用工具，直接返回回答
        return response.content
```

### 7. `data_loader.py` - 数据加载

从 CSV 文件加载原始数据到 pandas DataFrame，供 calculator 使用。

---

## 四、完整调用流程示例

**用户问**："可口可乐2025年卖了多少？"

```
1. [RAG 检索]
   - 搜索 "可口可乐" → 精确匹配到 SKU001
   - 找到相关函数文档 → get_sku_yearly_metrics

2. [LLM 理解]
   - 收到用户问题 + RAG 上下文
   - 决定调用: get_sku_yearly_metrics(sku_id="SKU001", year=2025)

3. [tools.py 路由]
   - execute_tool("get_sku_yearly_metrics", {"sku_id": "SKU001", "year": 2025})
   - → 调用 calculator.get_sku_yearly_metrics()

4. [calculator.py 计算]
   - 从 sales.csv 筛选 SKU001 + 2025年的数据
   - 聚合计算 → 返回 {"total_quantity": 945, "total_revenue": 3307.5, ...}

5. [LLM 生成回答]
   - 看到工具返回的数据
   - 生成："可口可乐 500ml 在 2025 年的全年销量为 945 件，销售额 3,307.5 元..."
```

---

## 五、核心概念总结

| 概念 | 作用 | 本项目实现 |
|------|------|-----------|
| **RAG** | 检索增强生成，给 LLM 提供相关上下文 | `rag_engine.py` + `knowledge/` |
| **Function Calling** | 让 LLM 调用外部函数 | `tools.py` 定义 schema |
| **Tool Execution** | 执行 LLM 决定调用的函数 | `tools.py` → `calculator.py` |
| **混合检索** | 精确匹配 + 向量检索 | `rag_engine.py` 中的 `search_sku()` |
| **Embedding** | 文本向量化 | BGE-large-zh-v1.5 |
| **向量数据库** | 存储和检索向量 | ChromaDB |

---

## 六、关键认知

1. **`tools.py` 的双重职责**：定义 Schema（告诉 LLM 有什么） + 路由执行（调用真正的函数）
2. **RAG 不是直接喂给 LLM**，而是检索后作为上下文
3. **整个流程是循环的**：LLM 可能多次调用工具才给出最终答案
4. **Embedding 质量决定检索质量**：选对模型很重要（中文用 BGE）
5. **混合检索是好实践**：精确匹配 + 向量检索，双保险

---

## 七、如何复用到其他项目

### 步骤 1：准备知识库
- 整理你的私有数据（笔记、文档、数据库等）
- 创建 `knowledge/` 目录，存放需要被检索的内容

### 步骤 2：设计工具函数
- 思考用户可能问什么问题
- 为每类问题设计对应的计算函数
- 在 `tools.py` 中定义 Function Calling Schema

### 步骤 3：实现业务逻辑
- 在 `calculator.py` 中实现具体的数据处理逻辑
- 确保所有数值由代码计算，不让 LLM 猜测

### 步骤 4：配置 RAG
- 选择合适的 Embedding 模型（中文推荐 BGE）
- 配置向量数据库（ChromaDB 简单易用）
- 实现混合检索提高准确率

---

*文档版本：1.0*  
*记录时间：2026-01-21*  
*基于项目：ChatBI - RAG-based CLI Analytics Agent*

# RAG 技术深度理解指南

本文档基于 ChatBI 项目的实现，帮助你理解 RAG（Retrieval-Augmented Generation）的核心概念和方法论。

---

## 一、什么是 RAG？

### 1.1 定义

**RAG = Retrieval（检索） + Augmented（增强） + Generation（生成）**

简单来说：**先搜索相关信息，再让 LLM 基于这些信息回答问题**。

```
传统 LLM：用户问题 → LLM → 回答（仅依赖训练数据）

RAG 模式：用户问题 → 检索知识库 → 相关信息 + 用户问题 → LLM → 回答
```

### 1.2 为什么需要 RAG？

| 问题 | RAG 如何解决 |
|------|-------------|
| LLM 知识截止日期 | 检索实时更新的知识库 |
| LLM 不了解私有数据 | 将企业数据存入知识库 |
| LLM 容易产生幻觉 | 基于真实检索结果回答 |
| 难以引用来源 | 检索结果可追溯 |

### 1.3 核心流程图

```
┌─────────────────────────────────────────────────────────────┐
│                        RAG 流程                              │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  【离线阶段：构建知识库】                                      │
│                                                             │
│  原始文档 → 文本分块 → Embedding 向量化 → 存入向量数据库         │
│                                                             │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  【在线阶段：查询回答】                                        │
│                                                             │
│  用户问题 → Embedding 向量化 → 相似度检索 → Top-K 相关文档       │
│                    ↓                                        │
│             相关文档 + 用户问题 → LLM → 生成回答                │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 二、Knowledge 目录：知识库的原始素材

在 ChatBI 项目中，`knowledge/` 目录存放了三类知识文档，它们各有不同的用途：

### 2.1 sku_metadata.json —— 实体元数据

**作用**：存储商品信息，支持**模糊匹配**。

```json
{
  "sku_id": "SKU001",
  "sku_name": "可口可乐 500ml",
  "aliases": ["可乐", "红色可乐", "Coca-Cola", "coke", "肥宅快乐水"],
  "category": "饮料",
  "description": "经典碳酸饮料，500毫升装瓶装可口可乐"
}
```

**RAG 用途**：
- 用户说"那个红色的可乐"，系统通过向量检索找到"可口可乐 500ml"
- aliases（别名）字段扩展了匹配范围

**通用场景**：
- 电商：商品名、品牌、别名
- 客服：产品型号、常见叫法
- 医疗：药品名、通用名、商品名

### 2.2 metric_definitions.md —— 概念定义

**作用**：存储业务术语的定义，帮助 LLM 理解专业概念。

```markdown
### 同比 (Year-over-Year, YoY)
- **定义**: 与去年同期相比的变化
- **计算公式**: 同比增长率 = (本期 - 去年同期) / 去年同期 × 100%
```

**RAG 用途**：
- 用户问"同比是什么意思"，检索到定义后 LLM 可以准确解释
- 用户问"销售额同比变化"，LLM 知道要用同比公式

**通用场景**：
- 金融：KPI 指标定义
- 法律：法律条款解释
- 技术：API 文档、术语表

### 2.3 function_docs.md —— 工具说明

**作用**：告诉 LLM 有哪些工具可用，以及什么情况下使用。

```markdown
### get_yoy_comparison
同比分析：与去年同期对比。

**适用问题**:
- "今年1月和去年同期相比如何？"
- "销售额同比增长了多少？"
```

**RAG 用途**：
- 用户问"销售额同比增长多少"，检索到 `get_yoy_comparison` 是合适的工具
- 辅助 LLM 选择正确的 Function Calling

**通用场景**：
- 任何需要 LLM 调用外部工具的场景
- Agent 系统中的工具选择

---

## 三、rag_engine.py 代码解析

### 3.1 整体架构

```python
class RAGEngine:
    """RAG 引擎：负责知识库的存储和检索"""
    
    def __init__(self):
        self._client = None          # 向量数据库客户端
        self._embedding_fn = None    # 文本向量化函数
        self._collections = {}       # 不同类型知识的集合
        self._initialized = False    # 初始化状态
```

### 3.2 核心组件详解

#### 组件1：Embedding 函数（文本 → 向量）

```python
def _get_embedding_function(self):
    """获取 OpenAI 的 Embedding 函数"""
    self._embedding_fn = embedding_functions.OpenAIEmbeddingFunction(
        api_key=OPENAI_API_KEY,
        model_name="text-embedding-3-small"  # OpenAI 嵌入模型
    )
```

**原理**：
- 将文本转换为高维向量（如 1536 维）
- 语义相近的文本，向量也相近
- "可乐" 和 "Coca-Cola" 的向量会比较接近

#### 组件2：向量数据库（ChromaDB）

```python
def _get_client(self):
    """创建 ChromaDB 客户端"""
    self._client = chromadb.PersistentClient(path=str(CHROMA_DB_DIR))
```

**为什么用向量数据库**：
- 普通数据库：精确匹配（WHERE name = '可口可乐'）
- 向量数据库：相似度匹配（找与"红色可乐"最相似的商品）

#### 组件3：Collection（知识集合）

```python
# 创建三个不同的 Collection
self._collections['sku'] = client.get_or_create_collection(
    name="sku_metadata",           # 集合名称
    embedding_function=embedding_fn # 指定向量化函数
)
```

**类比**：Collection 就像数据库中的"表"，不同类型的知识存在不同的表中。

### 3.3 数据加载流程（离线阶段）

```python
def _load_sku_metadata(self, force=False):
    """将 SKU 数据加载到向量数据库"""
    
    # 1. 读取原始 JSON 文件
    with open(sku_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # 2. 构建可搜索的文档（关键步骤！）
    for sku in data.get('skus', []):
        # 将多个字段拼接成一个文档
        doc = f"{sku['sku_name']} {' '.join(sku['aliases'])} {sku['description']}"
        # 例如："可口可乐 500ml 可乐 红色可乐 Coca-Cola 经典碳酸饮料..."
        
        documents.append(doc)
        metadatas.append({
            "sku_id": sku['sku_id'],      # 元数据：用于返回结果
            "sku_name": sku['sku_name'],
            "type": "sku"
        })
        ids.append(sku['sku_id'])
    
    # 3. 添加到向量数据库（自动进行 Embedding）
    collection.add(documents=documents, metadatas=metadatas, ids=ids)
```

**关键设计**：
- `documents`：用于向量化和检索的文本（包含别名、描述等）
- `metadatas`：附加信息，检索后返回给调用方
- `ids`：唯一标识符

### 3.4 检索流程（在线阶段）

```python
def search_sku(self, query: str, top_k: int = 3) -> list[dict]:
    """搜索匹配的 SKU"""
    
    # 1. 向量相似度检索
    results = collection.query(
        query_texts=[query],    # 用户查询，如"红色可乐"
        n_results=top_k,        # 返回最相似的 3 个
        where={"type": "sku"}   # 过滤条件
    )
    
    # 2. 构建返回结果
    matches = []
    for i, metadata in enumerate(results['metadatas'][0]):
        matches.append({
            "sku_id": metadata.get('sku_id'),
            "sku_name": metadata.get('sku_name'),
            "relevance": 1 - results['distances'][0][i]  # 相似度分数
        })
    
    return matches
```

**检索过程**：
1. 用户输入 "红色可乐"
2. ChromaDB 将其向量化
3. 在 sku_metadata 集合中找最相似的向量
4. 返回对应的 SKU 信息

### 3.5 上下文聚合

```python
def get_context_for_query(self, query: str) -> dict:
    """为用户问题获取所有相关上下文"""
    return {
        "sku_matches": self.search_sku(query),           # 相关商品
        "metric_info": self.search_metric_definition(query),  # 相关指标定义
        "suggested_functions": self.search_function(query)    # 相关函数
    }
```

**设计思路**：一个问题可能涉及多类知识，一次性检索所有相关信息。

---

## 四、RAG 方法论总结（可复用模板）

### 4.1 RAG 项目四步法

```
┌────────────────────────────────────────────────────────────┐
│  Step 1: 识别知识类型                                        │
│  ↓                                                         │
│  Step 2: 设计文档结构（Document + Metadata）                 │
│  ↓                                                         │
│  Step 3: 实现检索逻辑                                        │
│  ↓                                                         │
│  Step 4: 整合到 LLM 流程                                     │
└────────────────────────────────────────────────────────────┘
```

### 4.2 Step 1：识别知识类型

**问自己这些问题**：
1. 用户可能用什么方式指称同一个东西？→ 需要**实体匹配**类知识
2. 用户需要理解什么概念？→ 需要**定义解释**类知识
3. 系统有什么能力可以调用？→ 需要**工具文档**类知识

### 4.3 Step 2：设计文档结构

**黄金法则**：Document 要包含所有可能的搜索词

```python
# ❌ 错误：只包含正式名称
doc = "可口可乐 500ml"

# ✅ 正确：包含别名、描述、分类等
doc = "可口可乐 500ml 可乐 红色可乐 Coca-Cola coke 肥宅快乐水 碳酸饮料 饮料"
```

**Metadata 存储结构化信息**：
```python
metadata = {
    "id": "SKU001",           # 唯一标识
    "name": "可口可乐 500ml", # 正式名称
    "type": "sku",            # 类型标签（用于过滤）
    "category": "饮料"        # 分类信息
}
```

### 4.4 Step 3：检索策略

**常用技巧**：

| 技巧 | 说明 | 示例 |
|------|------|------|
| Top-K | 返回最相似的 K 个结果 | `n_results=3` |
| 过滤器 | 按类型/分类过滤 | `where={"type": "sku"}` |
| 阈值 | 只返回相似度超过阈值的结果 | `if relevance > 0.7` |
| 混合检索 | 向量检索 + 关键词检索 | 先向量后 BM25 |

### 4.5 Step 4：整合到 LLM

**两种整合方式**：

**方式 A：Context Injection（上下文注入）**
```python
# 将检索结果拼接到 Prompt 中
context = rag_engine.search(user_query)
prompt = f"""
参考信息：
{context}

用户问题：{user_query}

请基于参考信息回答问题。
"""
```

**方式 B：Tool/Function Calling（本项目使用）**
```python
# 检索结果用于辅助 LLM 选择工具
context = rag_engine.get_context_for_query(user_query)
# LLM 根据 context 中的 suggested_functions 选择正确的工具调用
```

---

## 五、RAG 应用场景模板

### 场景 1：企业知识库问答

```
Knowledge 文件:
├── company_policies.md      # 公司规章制度
├── product_manual.md        # 产品使用手册
└── faq.json                 # 常见问题解答

检索用途: 找到相关政策/手册段落 → LLM 生成回答
```

### 场景 2：代码助手

```
Knowledge 文件:
├── api_docs.md              # API 文档
├── code_examples.json       # 代码示例
└── error_solutions.md       # 常见错误解决方案

检索用途: 找到相关 API/示例 → LLM 生成代码
```

### 场景 3：智能客服

```
Knowledge 文件:
├── products.json            # 产品信息（名称、别名、规格）
├── shipping_policy.md       # 配送政策
└── return_policy.md         # 退换货政策

检索用途: 识别用户提到的产品 → 找到相关政策 → 生成回答
```

---

## 六、核心要点速记

### 6.1 RAG 三要素

```
1. 知识库（Knowledge Base）
   - 存什么：原始文档、结构化数据
   - 怎么存：向量化后存入向量数据库

2. 检索器（Retriever）
   - 做什么：根据查询找相关文档
   - 怎么做：向量相似度计算

3. 生成器（Generator）
   - 做什么：基于检索结果生成回答
   - 怎么做：LLM + 检索结果作为上下文
```

### 6.2 设计 Checklist

- [ ] 识别了所有需要检索的知识类型
- [ ] 每类知识设计了合适的 Document 结构（包含搜索词）
- [ ] 每类知识设计了 Metadata（包含返回需要的信息）
- [ ] 确定了检索的 Top-K 数量
- [ ] 设计了检索结果与 LLM 的整合方式
- [ ] 考虑了知识更新机制

### 6.3 常见问题

**Q: 检索结果不准怎么办？**
- 扩充 Document 中的搜索词（别名、同义词）
- 调整 Top-K 数量
- 添加过滤条件缩小范围
- 考虑混合检索（向量 + 关键词）

**Q: 知识库太大怎么办？**
- 文档分块（Chunking）：将长文档切分为小段
- 分层索引：先粗筛再精筛
- 按类型/时间分 Collection

**Q: 如何评估 RAG 效果？**
- 检索准确率：检索结果是否包含正确答案
- 端到端准确率：最终回答是否正确
- 用户满意度：实际使用反馈

---

## 七、ChatBI 项目中 RAG 的具体应用

### 7.1 整体流程

```
用户: "红色可乐这个月卖了多少？"
         │
         ▼
┌─────────────────────────────────┐
│  RAG 检索阶段                    │
│  1. search_sku("红色可乐")       │
│     → 找到 SKU001 可口可乐       │
│  2. search_function(问题)        │
│     → 建议使用 get_sku_metrics   │
└─────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────┐
│  LLM + Function Calling         │
│  1. LLM 分析问题 + 检索上下文    │
│  2. 调用 get_sku_metrics(SKU001)│
│  3. 获取计算结果                 │
│  4. 生成自然语言回答             │
└─────────────────────────────────┘
         │
         ▼
回答: "可口可乐 500ml 本月销量 380 件，销售额 1330 元..."
```

### 7.2 RAG 解决的核心问题

| 问题 | RAG 解决方案 |
|------|-------------|
| 用户说"可乐"但数据库是"SKU001" | sku_metadata 模糊匹配 |
| LLM 不知道"同比"怎么算 | metric_definitions 提供定义 |
| LLM 不知道调用哪个函数 | function_docs 提供建议 |

---

## 八、扩展学习资源

1. **Embedding 原理**：了解 Word2Vec、BERT、OpenAI Embeddings
2. **向量数据库**：ChromaDB、Pinecone、Milvus、Faiss
3. **高级 RAG 技术**：
   - HyDE（假设性文档嵌入）
   - Re-ranking（重排序）
   - Query Expansion（查询扩展）
   - Multi-hop RAG（多跳检索）

---

*文档版本：1.0*  
*基于项目：ChatBI - RAG-based CLI Analytics Agent*

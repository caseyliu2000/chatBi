---
name: RAG System Optimization
overview: 优化 ChatBI 的 RAG 系统：切换到 Gemini Embedding 提升检索质量，添加全年汇总等新工具函数，更新知识库文档。
todos:
  - id: upgrade-embedding
    content: 切换 rag_engine.py 到 Gemini Embedding
    status: completed
  - id: add-calculator-funcs
    content: 在 calculator.py 添加全年汇总和时间段查询函数
    status: completed
  - id: add-tool-schemas
    content: 在 tools.py 添加新工具的 Function Calling schema
    status: completed
  - id: update-knowledge
    content: 更新 knowledge/function_docs.md 文档
    status: completed
  - id: rebuild-index
    content: 删除旧向量数据库，重建索引
    status: completed
---

# RAG 系统优化计划

## 优化目标

基于 [docs/02rag_issue.md](docs/02rag_issue.md) 中发现的问题，进行以下优化：

1. **Embedding 升级**：从本地 sentence-transformers 切换到 Gemini Embedding
2. **工具能力扩展**：添加全年汇总、自定义时间段等功能
3. **知识库完善**：更新 function_docs.md

---

## 改动文件清单

| 文件 | 改动内容 |

|------|---------|

| `src/rag_engine.py` | 切换到 Gemini Embedding |

| `src/calculator.py` | 添加 `get_sku_yearly_metrics`、`get_yearly_summary`、`get_period_metrics` |

| `src/tools.py` | 添加新工具的 Function Calling schema |

| `knowledge/function_docs.md` | 补充新工具的文档说明 |

---

## 新增工具函数

```python
# 1. 全年汇总
get_yearly_summary(year: int)
get_sku_yearly_metrics(sku_id: str, year: int)

# 2. 自定义时间段
get_period_summary(start_month: str, end_month: str)
get_sku_period_metrics(sku_id: str, start_month: str, end_month: str)
```

---

## 实施步骤

### Phase 1: Embedding 升级

- 修改 `rag_engine.py`，使用 Gemini Embedding（需处理网络代理问题）
- 删除旧的 chroma_db 数据，重建向量索引

### Phase 2: 工具函数扩展

- 在 `calculator.py` 添加 4 个新函数
- 在 `tools.py` 添加对应的 Function Calling schema

### Phase 3: 知识库更新

- 更新 `knowledge/function_docs.md`，补充新工具的使用说明
"""RAG Engine for ChatBI system using ChromaDB."""

import json
from pathlib import Path
from typing import Optional

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from config import KNOWLEDGE_DIR, CHROMA_DB_DIR


class RAGEngine:
    """RAG Engine using ChromaDB for semantic search with hybrid retrieval."""
    
    def __init__(self):
        self._client: Optional[chromadb.PersistentClient] = None
        self._embedding_fn = None
        self._collections = {}
        self._initialized = False
        # SKU 索引用于精确匹配（混合检索）
        self._sku_index: dict = {}  # {关键词: sku_info}
    
    def _get_embedding_function(self):
        """Get embedding function - using BGE for better Chinese support."""
        if self._embedding_fn is None:
            # 使用 BGE 中文模型（首次运行会下载约 1.3GB）
            # BGE 是目前中文 Embedding 效果最好的开源模型
            print("使用 BGE 中文 Embedding (BAAI/bge-large-zh-v1.5)")
            self._embedding_fn = SentenceTransformerEmbeddingFunction(
                model_name="BAAI/bge-large-zh-v1.5"
            )
        return self._embedding_fn
    
    def _get_client(self) -> chromadb.PersistentClient:
        """Get or create ChromaDB client."""
        if self._client is None:
            CHROMA_DB_DIR.mkdir(parents=True, exist_ok=True)
            self._client = chromadb.PersistentClient(path=str(CHROMA_DB_DIR))
        return self._client
    
    def initialize(self, force_rebuild: bool = False):
        """
        Initialize RAG engine and load knowledge base.
        
        Args:
            force_rebuild: If True, rebuild all collections from scratch
        """
        if self._initialized and not force_rebuild:
            return
        
        client = self._get_client()
        embedding_fn = self._get_embedding_function()
        
        # Create/get collections
        if force_rebuild:
            # Delete existing collections
            try:
                client.delete_collection("sku_metadata")
            except:
                pass
            try:
                client.delete_collection("metric_definitions")
            except:
                pass
            try:
                client.delete_collection("function_docs")
            except:
                pass
        
        # SKU metadata collection
        self._collections['sku'] = client.get_or_create_collection(
            name="sku_metadata",
            embedding_function=embedding_fn,
            metadata={"description": "SKU product metadata for fuzzy matching"}
        )
        
        # Metric definitions collection
        self._collections['metrics'] = client.get_or_create_collection(
            name="metric_definitions",
            embedding_function=embedding_fn,
            metadata={"description": "Business metric definitions"}
        )
        
        # Function docs collection
        self._collections['functions'] = client.get_or_create_collection(
            name="function_docs",
            embedding_function=embedding_fn,
            metadata={"description": "Function documentation for tool selection"}
        )
        
        # Load data if collections are empty or force rebuild
        self._load_sku_metadata(force_rebuild)
        self._load_metric_definitions(force_rebuild)
        self._load_function_docs(force_rebuild)
        
        # 构建 SKU 索引用于精确匹配
        self._build_sku_index()
        
        self._initialized = True
    
    def _load_sku_metadata(self, force: bool = False):
        """Load SKU metadata into ChromaDB."""
        collection = self._collections['sku']
        
        # Check if already loaded
        if collection.count() > 0 and not force:
            return
        
        # Load from JSON
        sku_file = KNOWLEDGE_DIR / "sku_metadata.json"
        if not sku_file.exists():
            print(f"Warning: SKU metadata file not found: {sku_file}")
            return
        
        with open(sku_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Prepare documents
        documents = []
        metadatas = []
        ids = []
        
        for sku in data.get('skus', []):
            # Create searchable document from SKU info
            doc = f"{sku['sku_name']} {' '.join(sku.get('aliases', []))} {sku.get('description', '')} {sku['category']}"
            documents.append(doc)
            metadatas.append({
                "sku_id": sku['sku_id'],
                "sku_name": sku['sku_name'],
                "category": sku['category'],
                "type": "sku"
            })
            ids.append(sku['sku_id'])
        
        # Add categories as well
        for cat in data.get('categories', []):
            doc = f"{cat['name']} {cat.get('description', '')}"
            documents.append(doc)
            metadatas.append({
                "category": cat['name'],
                "type": "category"
            })
            ids.append(f"CAT_{cat['name']}")
        
        if documents:
            collection.add(documents=documents, metadatas=metadatas, ids=ids)
    
    def _build_sku_index(self):
        """构建 SKU 索引用于精确匹配（混合检索的关键词部分）"""
        sku_file = KNOWLEDGE_DIR / "sku_metadata.json"
        if not sku_file.exists():
            return
        
        with open(sku_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self._sku_index = {}
        
        for sku in data.get('skus', []):
            sku_info = {
                "sku_id": sku['sku_id'],
                "sku_name": sku['sku_name'],
                "category": sku['category']
            }
            
            # 索引 SKU 名称（精确匹配和包含匹配）
            sku_name_lower = sku['sku_name'].lower()
            self._sku_index[sku_name_lower] = sku_info
            
            # 索引所有别名
            for alias in sku.get('aliases', []):
                alias_lower = alias.lower()
                self._sku_index[alias_lower] = sku_info
            
            # 索引 SKU ID
            self._sku_index[sku['sku_id'].lower()] = sku_info
    
    def _exact_match_sku(self, query: str) -> list[dict]:
        """
        精确匹配 SKU（混合检索的第一步）
        
        Args:
            query: 用户查询
            
        Returns:
            精确匹配的 SKU 列表
        """
        query_lower = query.lower().strip()
        matches = []
        seen_sku_ids = set()
        
        # 1. 完全匹配
        if query_lower in self._sku_index:
            sku_info = self._sku_index[query_lower]
            if sku_info['sku_id'] not in seen_sku_ids:
                matches.append({
                    **sku_info,
                    "relevance": 1.0,
                    "match_type": "exact"
                })
                seen_sku_ids.add(sku_info['sku_id'])
        
        # 2. 包含匹配（query 包含在关键词中，或关键词包含在 query 中）
        for keyword, sku_info in self._sku_index.items():
            if sku_info['sku_id'] in seen_sku_ids:
                continue
            
            # 检查是否有包含关系
            if query_lower in keyword or keyword in query_lower:
                matches.append({
                    **sku_info,
                    "relevance": 0.9,
                    "match_type": "contains"
                })
                seen_sku_ids.add(sku_info['sku_id'])
        
        return matches
    
    def _load_metric_definitions(self, force: bool = False):
        """Load metric definitions into ChromaDB."""
        collection = self._collections['metrics']
        
        if collection.count() > 0 and not force:
            return
        
        metric_file = KNOWLEDGE_DIR / "metric_definitions.md"
        if not metric_file.exists():
            print(f"Warning: Metric definitions file not found: {metric_file}")
            return
        
        with open(metric_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Split by sections (## headers)
        sections = content.split('\n## ')
        documents = []
        metadatas = []
        ids = []
        
        for i, section in enumerate(sections):
            if section.strip():
                # Get section title
                lines = section.strip().split('\n')
                title = lines[0].replace('#', '').strip()
                body = '\n'.join(lines[1:]).strip()
                
                if body:
                    documents.append(f"{title}\n{body}")
                    metadatas.append({"title": title, "type": "metric_definition"})
                    ids.append(f"METRIC_{i}")
        
        if documents:
            collection.add(documents=documents, metadatas=metadatas, ids=ids)
    
    def _load_function_docs(self, force: bool = False):
        """Load function documentation into ChromaDB."""
        collection = self._collections['functions']
        
        if collection.count() > 0 and not force:
            return
        
        func_file = KNOWLEDGE_DIR / "function_docs.md"
        if not func_file.exists():
            print(f"Warning: Function docs file not found: {func_file}")
            return
        
        with open(func_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Split by function sections (### headers)
        sections = content.split('\n### ')
        documents = []
        metadatas = []
        ids = []
        
        for i, section in enumerate(sections):
            if section.strip() and not section.startswith('#'):
                lines = section.strip().split('\n')
                func_name = lines[0].strip()
                body = '\n'.join(lines[1:]).strip()
                
                if body and func_name:
                    documents.append(f"{func_name}\n{body}")
                    metadatas.append({
                        "function_name": func_name,
                        "type": "function_doc"
                    })
                    ids.append(f"FUNC_{func_name}")
        
        if documents:
            collection.add(documents=documents, metadatas=metadatas, ids=ids)
    
    def search_sku(self, query: str, top_k: int = 3) -> list[dict]:
        """
        混合检索 SKU：精确匹配优先，向量检索兜底
        
        Args:
            query: Search query (e.g., "可口可乐", "薯片")
            top_k: Number of results to return
            
        Returns:
            List of matching SKU info
        """
        if not self._initialized:
            self.initialize()
        
        # Step 1: 精确匹配（关键词匹配）
        exact_matches = self._exact_match_sku(query)
        
        if exact_matches:
            # 如果有精确匹配，直接返回（优先级最高）
            return exact_matches[:top_k]
        
        # Step 2: 向量检索（语义匹配，作为 fallback）
        collection = self._collections['sku']
        results = collection.query(
            query_texts=[query],
            n_results=top_k,
            where={"type": "sku"}
        )
        
        matches = []
        if results['metadatas'] and results['metadatas'][0]:
            for i, metadata in enumerate(results['metadatas'][0]):
                matches.append({
                    "sku_id": metadata.get('sku_id'),
                    "sku_name": metadata.get('sku_name'),
                    "category": metadata.get('category'),
                    "relevance": 1 - (results['distances'][0][i] if results['distances'] else 0),
                    "match_type": "vector"
                })
        
        return matches
    
    def search_metric_definition(self, query: str, top_k: int = 2) -> list[dict]:
        """
        Search for metric definitions.
        
        Args:
            query: Search query about metrics (e.g., "同比是什么意思")
            top_k: Number of results
            
        Returns:
            List of relevant metric definitions
        """
        if not self._initialized:
            self.initialize()
        
        collection = self._collections['metrics']
        results = collection.query(
            query_texts=[query],
            n_results=top_k
        )
        
        matches = []
        if results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                matches.append({
                    "title": results['metadatas'][0][i].get('title', ''),
                    "content": doc,
                    "relevance": 1 - (results['distances'][0][i] if results['distances'] else 0)
                })
        
        return matches
    
    def search_function(self, query: str, top_k: int = 3) -> list[dict]:
        """
        Search for relevant functions based on user query.
        
        Args:
            query: User's question
            top_k: Number of results
            
        Returns:
            List of relevant function documentation
        """
        if not self._initialized:
            self.initialize()
        
        collection = self._collections['functions']
        results = collection.query(
            query_texts=[query],
            n_results=top_k
        )
        
        matches = []
        if results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                matches.append({
                    "function_name": results['metadatas'][0][i].get('function_name', ''),
                    "documentation": doc,
                    "relevance": 1 - (results['distances'][0][i] if results['distances'] else 0)
                })
        
        return matches
    
    def get_context_for_query(self, query: str) -> dict:
        """
        Get all relevant context for a user query.
        
        Args:
            query: User's question
            
        Returns:
            Dictionary with SKU matches, metric definitions, and function suggestions
        """
        return {
            "sku_matches": self.search_sku(query, top_k=3),
            "metric_info": self.search_metric_definition(query, top_k=2),
            "suggested_functions": self.search_function(query, top_k=3)
        }


# Global instance
rag_engine = RAGEngine()

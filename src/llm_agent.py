"""LLM Agent for ChatBI system using LiteLLM (supports OpenAI, Gemini, etc.)."""

import json
from typing import Optional
import litellm

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import LLM_MODEL, OPENAI_API_KEY, GEMINI_API_KEY, validate_config
from .tools import TOOLS, execute_tool, format_tool_result
from .rag_engine import rag_engine
from .data_loader import data_loader

# Configure LiteLLM API keys
if OPENAI_API_KEY:
    litellm.api_key = OPENAI_API_KEY
if GEMINI_API_KEY:
    litellm.gemini_key = GEMINI_API_KEY


SYSTEM_PROMPT = """你是一个专业的零售销售数据分析助手（ChatBI）。你的职责是帮助用户分析销售数据，回答关于销售表现、趋势、对比等问题。

## 核心原则

1. **计算与生成分离**：所有数值必须通过工具函数获取，你绝对不能自行计算或猜测任何数字。
2. **低幻觉**：如果数据不足或工具返回错误，必须如实告知用户，不能编造数据。
3. **清晰的数据来源**：回答时要明确说明数据的时间范围和来源。

## 可用数据范围

- 数据包含多个月份的销售记录
- 包含去年同期数据（用于同比分析）
- 商品品类：饮料、食品、零食、乳制品

## 回答风格

1. 先展示关键数据指标
2. 然后提供业务解读和洞察
3. 如有异常或值得注意的点，主动指出
4. 语言简洁专业，像一个资深零售分析师

## 重要提醒

- 当用户提到商品名但你不确定具体SKU时，使用 search_and_get_sku_metrics 工具进行模糊搜索
- 当需要对比分析时，使用同比(YoY)或环比(MoM)对比工具
- 如果用户问题不清楚，可以询问澄清（如时间范围、具体商品等）
"""


class ChatBIAgent:
    """LLM Agent that handles conversation and tool calling via LiteLLM."""
    
    def __init__(self):
        validate_config()
        
        # LiteLLM handles client initialization automatically
        self.model = LLM_MODEL
        self.conversation_history: list[dict] = []
        self._initialized = False
        
        # Log which model is being used
        print(f"使用模型: {self.model}")
    
    def initialize(self):
        """Initialize the agent (RAG engine, etc.)."""
        if self._initialized:
            return
        
        # Initialize RAG engine
        print("正在初始化知识库...")
        rag_engine.initialize()
        
        # Add system message
        self.conversation_history = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        
        self._initialized = True
        print("初始化完成！")
    
    def _get_context_message(self, user_query: str) -> str:
        """Get relevant context from RAG for the user query."""
        context = rag_engine.get_context_for_query(user_query)
        
        context_parts = []
        
        # Add SKU matches if relevant
        if context.get("sku_matches"):
            sku_info = []
            for match in context["sku_matches"]:
                sku_info.append(f"- {match['sku_name']} (ID: {match['sku_id']}, 品类: {match['category']})")
            if sku_info:
                context_parts.append(f"可能相关的商品:\n" + "\n".join(sku_info))
        
        # Add metric definitions if relevant
        if context.get("metric_info"):
            for info in context["metric_info"][:1]:  # Only top 1
                if info.get("relevance", 0) > 0.3:
                    context_parts.append(f"相关指标定义:\n{info['content'][:500]}")
        
        if context_parts:
            return "\n\n---\n参考信息:\n" + "\n\n".join(context_parts)
        return ""
    
    def chat(self, user_message: str) -> str:
        """
        Process a user message and return the assistant's response.
        
        Args:
            user_message: The user's input message
            
        Returns:
            The assistant's response
        """
        if not self._initialized:
            self.initialize()
        
        # Get RAG context
        context = self._get_context_message(user_message)
        
        # Add user message with context
        full_message = user_message
        if context:
            full_message = f"{user_message}\n{context}"
        
        self.conversation_history.append({
            "role": "user",
            "content": full_message
        })
        
        # Call LLM API with tools (supports OpenAI, Gemini, etc.)
        try:
            response = litellm.completion(
                model=self.model,
                messages=self.conversation_history,
                tools=TOOLS,
                tool_choice="auto"
            )
        except Exception as e:
            error_msg = f"API调用失败: {str(e)}"
            self.conversation_history.pop()  # Remove the failed user message
            return error_msg
        
        assistant_message = response.choices[0].message
        
        # Handle tool calls if any
        while assistant_message.tool_calls:
            # Add assistant message with tool calls
            self.conversation_history.append({
                "role": "assistant",
                "content": assistant_message.content,
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments
                        }
                    }
                    for tc in assistant_message.tool_calls
                ]
            })
            
            # Execute each tool call
            for tool_call in assistant_message.tool_calls:
                tool_name = tool_call.function.name
                try:
                    arguments = json.loads(tool_call.function.arguments)
                except json.JSONDecodeError:
                    arguments = {}
                
                # Execute the tool
                result = execute_tool(tool_name, arguments)
                result_str = format_tool_result(result)
                
                # Add tool result to conversation
                self.conversation_history.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result_str
                })
            
            # Get next response from LLM
            try:
                response = litellm.completion(
                    model=self.model,
                    messages=self.conversation_history,
                    tools=TOOLS,
                    tool_choice="auto"
                )
                assistant_message = response.choices[0].message
            except Exception as e:
                return f"API调用失败: {str(e)}"
        
        # Final response (no more tool calls)
        final_response = assistant_message.content or "抱歉，我无法生成回答。"
        
        # Add final assistant message
        self.conversation_history.append({
            "role": "assistant",
            "content": final_response
        })
        
        return final_response
    
    def reset_conversation(self):
        """Reset the conversation history."""
        self.conversation_history = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
    
    def get_data_info(self) -> dict:
        """Get information about available data."""
        return {
            "date_range": data_loader.get_data_date_range(),
            "categories": data_loader.get_available_categories(),
            "sku_count": len(data_loader.get_available_skus())
        }


# Global instance
agent = ChatBIAgent()

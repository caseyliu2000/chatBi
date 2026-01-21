"""OpenAI Function Calling tools definition for ChatBI system.

This module defines the tools schema and execution functions for the LLM.
"""

import json
from typing import Any
from .calculator import calculator
from .rag_engine import rag_engine
from .data_loader import data_loader


# ==================== Tool Definitions (OpenAI Function Calling Schema) ====================

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_monthly_summary",
            "description": "获取某月的整体销售汇总数据，包括总销量、总销售额、平均单价等",
            "parameters": {
                "type": "object",
                "properties": {
                    "year_month": {
                        "type": "string",
                        "description": "月份，格式为 YYYY-MM，例如 '2026-01'"
                    }
                },
                "required": ["year_month"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_monthly_by_category",
            "description": "获取某月按品类分类的销售数据，包括各品类的销量、销售额和占比",
            "parameters": {
                "type": "object",
                "properties": {
                    "year_month": {
                        "type": "string",
                        "description": "月份，格式为 YYYY-MM"
                    }
                },
                "required": ["year_month"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_sku_monthly_metrics",
            "description": "获取某个SKU在某月的销售数据，包括销量、销售额、平均单价、销售额占比",
            "parameters": {
                "type": "object",
                "properties": {
                    "sku_id": {
                        "type": "string",
                        "description": "SKU编号，例如 'SKU001'"
                    },
                    "year_month": {
                        "type": "string",
                        "description": "月份，格式为 YYYY-MM"
                    }
                },
                "required": ["sku_id", "year_month"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_and_get_sku_metrics",
            "description": "通过商品名称（支持模糊搜索）查询销售数据。当用户提到商品名称但不知道SKU编号时使用",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_name": {
                        "type": "string",
                        "description": "商品名称或关键词，例如 '可乐'、'薯片'、'牛奶'"
                    },
                    "year_month": {
                        "type": "string",
                        "description": "月份，格式为 YYYY-MM"
                    }
                },
                "required": ["product_name", "year_month"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_yoy_comparison",
            "description": "同比分析：将当月数据与去年同期对比，计算同比变化",
            "parameters": {
                "type": "object",
                "properties": {
                    "year_month": {
                        "type": "string",
                        "description": "当前月份，格式为 YYYY-MM"
                    },
                    "metric": {
                        "type": "string",
                        "enum": ["revenue", "quantity"],
                        "description": "对比指标：revenue（销售额）或 quantity（销量）"
                    }
                },
                "required": ["year_month", "metric"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_mom_comparison",
            "description": "环比分析：将当月数据与上月对比，计算环比变化",
            "parameters": {
                "type": "object",
                "properties": {
                    "year_month": {
                        "type": "string",
                        "description": "当前月份，格式为 YYYY-MM"
                    },
                    "metric": {
                        "type": "string",
                        "enum": ["revenue", "quantity"],
                        "description": "对比指标：revenue（销售额）或 quantity（销量）"
                    }
                },
                "required": ["year_month", "metric"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_sku_yoy_comparison",
            "description": "获取单个SKU的同比分析数据",
            "parameters": {
                "type": "object",
                "properties": {
                    "sku_id": {
                        "type": "string",
                        "description": "SKU编号"
                    },
                    "year_month": {
                        "type": "string",
                        "description": "当前月份"
                    },
                    "metric": {
                        "type": "string",
                        "enum": ["revenue", "quantity"],
                        "description": "对比指标"
                    }
                },
                "required": ["sku_id", "year_month", "metric"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_top_skus",
            "description": "获取销售排名：按销售额或销量排名的前N个或后N个商品",
            "parameters": {
                "type": "object",
                "properties": {
                    "year_month": {
                        "type": "string",
                        "description": "月份"
                    },
                    "metric": {
                        "type": "string",
                        "enum": ["revenue", "quantity"],
                        "description": "排名依据"
                    },
                    "top_n": {
                        "type": "integer",
                        "description": "返回数量，默认5"
                    },
                    "ascending": {
                        "type": "boolean",
                        "description": "是否升序排列（True为最差，False为最好），默认False"
                    }
                },
                "required": ["year_month", "metric"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_top_growth_skus",
            "description": "获取增长排名：按同比或环比增长率排名的商品",
            "parameters": {
                "type": "object",
                "properties": {
                    "year_month": {
                        "type": "string",
                        "description": "当前月份"
                    },
                    "comparison_type": {
                        "type": "string",
                        "enum": ["YoY", "MoM"],
                        "description": "对比类型：YoY（同比）或 MoM（环比）"
                    },
                    "metric": {
                        "type": "string",
                        "enum": ["revenue", "quantity"],
                        "description": "排名指标"
                    },
                    "top_n": {
                        "type": "integer",
                        "description": "返回数量，默认5"
                    },
                    "ascending": {
                        "type": "boolean",
                        "description": "是否升序（True为下滑最多，False为增长最快）"
                    }
                },
                "required": ["year_month", "comparison_type", "metric"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "decompose_revenue_change",
            "description": "销售额变化拆解：分析销售额变化是由销量变化还是价格变化驱动",
            "parameters": {
                "type": "object",
                "properties": {
                    "year_month": {
                        "type": "string",
                        "description": "当前月份"
                    },
                    "comparison_type": {
                        "type": "string",
                        "enum": ["YoY", "MoM"],
                        "description": "对比类型"
                    }
                },
                "required": ["year_month", "comparison_type"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_data_info",
            "description": "获取数据集信息：可用的时间范围、SKU列表、品类列表等",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_yearly_summary",
            "description": "获取某年的整体销售汇总数据，包括全年总销量、总销售额、各月明细",
            "parameters": {
                "type": "object",
                "properties": {
                    "year": {
                        "type": "integer",
                        "description": "年份，例如 2025"
                    }
                },
                "required": ["year"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_sku_yearly_metrics",
            "description": "获取某个SKU的全年销售数据，包括全年总销量、总销售额、各月明细",
            "parameters": {
                "type": "object",
                "properties": {
                    "sku_id": {
                        "type": "string",
                        "description": "SKU编号，例如 'SKU001'"
                    },
                    "year": {
                        "type": "integer",
                        "description": "年份，例如 2025"
                    }
                },
                "required": ["sku_id", "year"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_period_summary",
            "description": "获取自定义时间段的整体销售汇总数据",
            "parameters": {
                "type": "object",
                "properties": {
                    "start_month": {
                        "type": "string",
                        "description": "起始月份，格式为 YYYY-MM，例如 '2025-01'"
                    },
                    "end_month": {
                        "type": "string",
                        "description": "结束月份，格式为 YYYY-MM，例如 '2025-12'"
                    }
                },
                "required": ["start_month", "end_month"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_sku_period_metrics",
            "description": "获取某个SKU在自定义时间段的销售数据",
            "parameters": {
                "type": "object",
                "properties": {
                    "sku_id": {
                        "type": "string",
                        "description": "SKU编号，例如 'SKU001'"
                    },
                    "start_month": {
                        "type": "string",
                        "description": "起始月份，格式为 YYYY-MM"
                    },
                    "end_month": {
                        "type": "string",
                        "description": "结束月份，格式为 YYYY-MM"
                    }
                },
                "required": ["sku_id", "start_month", "end_month"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_sku_yearly_metrics",
            "description": "通过商品名称（支持模糊搜索）查询全年销售数据",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_name": {
                        "type": "string",
                        "description": "商品名称或关键词，例如 '可乐'、'薯片'"
                    },
                    "year": {
                        "type": "integer",
                        "description": "年份，例如 2025"
                    }
                },
                "required": ["product_name", "year"]
            }
        }
    }
]


# ==================== Tool Execution Functions ====================

def execute_tool(tool_name: str, arguments: dict) -> dict:
    """
    Execute a tool by name with given arguments.
    
    Args:
        tool_name: Name of the tool to execute
        arguments: Dictionary of arguments
        
    Returns:
        Dictionary with tool execution result
    """
    try:
        if tool_name == "get_monthly_summary":
            return calculator.get_monthly_summary(arguments["year_month"])
        
        elif tool_name == "get_monthly_by_category":
            return calculator.get_monthly_by_category(arguments["year_month"])
        
        elif tool_name == "get_sku_monthly_metrics":
            return calculator.get_sku_monthly_metrics(
                arguments["sku_id"],
                arguments["year_month"]
            )
        
        elif tool_name == "search_and_get_sku_metrics":
            # First use RAG to find matching SKU
            product_name = arguments["product_name"]
            year_month = arguments["year_month"]
            
            # Search SKU via RAG
            sku_matches = rag_engine.search_sku(product_name, top_k=3)
            
            if not sku_matches:
                return {
                    "error": f"未找到与 '{product_name}' 匹配的商品",
                    "suggestion": "请尝试其他关键词或查看可用商品列表"
                }
            
            # Get metrics for the best match
            best_match = sku_matches[0]
            result = calculator.get_sku_monthly_metrics(best_match["sku_id"], year_month)
            
            # Add matching info
            if "error" not in result:
                result["search_query"] = product_name
                result["match_confidence"] = best_match.get("relevance", 0)
                if len(sku_matches) > 1:
                    result["other_matches"] = [
                        {"sku_id": m["sku_id"], "sku_name": m["sku_name"]}
                        for m in sku_matches[1:]
                    ]
            
            return result
        
        elif tool_name == "get_yoy_comparison":
            return calculator.get_yoy_comparison(
                arguments["year_month"],
                arguments.get("metric", "revenue")
            )
        
        elif tool_name == "get_mom_comparison":
            return calculator.get_mom_comparison(
                arguments["year_month"],
                arguments.get("metric", "revenue")
            )
        
        elif tool_name == "get_sku_yoy_comparison":
            return calculator.get_sku_yoy_comparison(
                arguments["sku_id"],
                arguments["year_month"],
                arguments.get("metric", "revenue")
            )
        
        elif tool_name == "get_top_skus":
            return calculator.get_top_skus(
                arguments["year_month"],
                arguments.get("metric", "revenue"),
                arguments.get("top_n", 5),
                arguments.get("ascending", False)
            )
        
        elif tool_name == "get_top_growth_skus":
            return calculator.get_top_growth_skus(
                arguments["year_month"],
                arguments["comparison_type"],
                arguments.get("metric", "revenue"),
                arguments.get("top_n", 5),
                arguments.get("ascending", False)
            )
        
        elif tool_name == "decompose_revenue_change":
            return calculator.decompose_revenue_change(
                arguments["year_month"],
                arguments.get("comparison_type", "YoY")
            )
        
        elif tool_name == "get_data_info":
            return {
                "date_range": data_loader.get_data_date_range(),
                "categories": data_loader.get_available_categories(),
                "sku_count": len(data_loader.get_available_skus()),
                "sample_skus": data_loader.get_available_skus()[:5]
            }
        
        elif tool_name == "get_yearly_summary":
            return calculator.get_yearly_summary(arguments["year"])
        
        elif tool_name == "get_sku_yearly_metrics":
            return calculator.get_sku_yearly_metrics(
                arguments["sku_id"],
                arguments["year"]
            )
        
        elif tool_name == "get_period_summary":
            return calculator.get_period_summary(
                arguments["start_month"],
                arguments["end_month"]
            )
        
        elif tool_name == "get_sku_period_metrics":
            return calculator.get_sku_period_metrics(
                arguments["sku_id"],
                arguments["start_month"],
                arguments["end_month"]
            )
        
        elif tool_name == "search_sku_yearly_metrics":
            # Use RAG to find matching SKU, then get yearly metrics
            product_name = arguments["product_name"]
            year = arguments["year"]
            
            # Search SKU via RAG
            sku_matches = rag_engine.search_sku(product_name, top_k=3)
            
            if not sku_matches:
                return {
                    "error": f"未找到与 '{product_name}' 匹配的商品",
                    "suggestion": "请尝试其他关键词或查看可用商品列表"
                }
            
            # Get yearly metrics for the best match
            best_match = sku_matches[0]
            result = calculator.get_sku_yearly_metrics(best_match["sku_id"], year)
            
            # Add matching info
            if "error" not in result:
                result["search_query"] = product_name
                result["match_confidence"] = best_match.get("relevance", 0)
                if len(sku_matches) > 1:
                    result["other_matches"] = [
                        {"sku_id": m["sku_id"], "sku_name": m["sku_name"]}
                        for m in sku_matches[1:]
                    ]
            
            return result
        
        else:
            return {"error": f"Unknown tool: {tool_name}"}
    
    except Exception as e:
        return {"error": f"Tool execution failed: {str(e)}"}


def format_tool_result(result: dict) -> str:
    """
    Format tool result as a readable string for the LLM.
    
    Args:
        result: Dictionary result from tool execution
        
    Returns:
        Formatted string
    """
    return json.dumps(result, ensure_ascii=False, indent=2)

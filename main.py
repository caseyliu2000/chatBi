#!/usr/bin/env python3
"""
ChatBI - RAG-based CLI Analytics Agent for Retail Sales

A natural language interface for retail sales data analysis.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Prompt
from rich import print as rprint

from config import validate_config
from src.llm_agent import agent
from src.data_loader import data_loader


console = Console()


def print_welcome():
    """Print welcome message and data info."""
    welcome_text = """
# ChatBI - 零售销售数据分析助手

欢迎使用 ChatBI！我是您的零售数据分析助手，可以帮您：

- 查询整体销售表现
- 分析单品销售数据  
- 进行同比/环比对比
- 查看销售排名
- 诊断销售变化原因

**命令提示：**
- 输入问题开始分析
- 输入 `reset` 重置对话
- 输入 `info` 查看数据范围
- 输入 `exit` 或 `quit` 退出
"""
    console.print(Panel(Markdown(welcome_text), title="ChatBI", border_style="cyan"))


def print_data_info():
    """Print available data information."""
    try:
        info = agent.get_data_info()
        info_text = f"""
**数据范围信息：**

- 时间范围: {info['date_range']['min_date']} 至 {info['date_range']['max_date']}
- 可用月份: {', '.join(info['date_range']['months'])}
- 商品品类: {', '.join(info['categories'])}
- SKU数量: {info['sku_count']}
"""
        console.print(Panel(Markdown(info_text), title="数据信息", border_style="green"))
    except Exception as e:
        console.print(f"[red]获取数据信息失败: {e}[/red]")


def main():
    """Main entry point for ChatBI CLI."""
    # Validate configuration
    try:
        validate_config()
    except ValueError as e:
        console.print(f"[red]配置错误: {e}[/red]")
        console.print("\n[yellow]请按照以下步骤配置：[/yellow]")
        console.print("1. 复制 .env.example 为 .env")
        console.print("2. 在 .env 中填入你的 OpenAI API Key")
        sys.exit(1)
    
    # Print welcome message
    print_welcome()
    
    # Initialize agent
    console.print("\n[dim]正在初始化系统...[/dim]")
    try:
        agent.initialize()
    except Exception as e:
        console.print(f"[red]初始化失败: {e}[/red]")
        sys.exit(1)
    
    # Print data info
    print_data_info()
    
    console.print("\n[green]系统就绪！请输入您的问题：[/green]\n")
    
    # Main conversation loop
    while True:
        try:
            # Get user input
            user_input = Prompt.ask("[bold cyan]您[/bold cyan]").strip()
            
            if not user_input:
                continue
            
            # Handle special commands
            if user_input.lower() in ['exit', 'quit', '退出']:
                console.print("\n[yellow]感谢使用 ChatBI，再见！[/yellow]")
                break
            
            if user_input.lower() == 'reset':
                agent.reset_conversation()
                console.print("[green]对话已重置[/green]\n")
                continue
            
            if user_input.lower() == 'info':
                print_data_info()
                continue
            
            if user_input.lower() == 'help':
                print_welcome()
                continue
            
            # Process the question
            console.print()
            with console.status("[bold green]正在分析...[/bold green]"):
                response = agent.chat(user_input)
            
            # Display response
            console.print(Panel(
                Markdown(response),
                title="[bold green]ChatBI[/bold green]",
                border_style="green"
            ))
            console.print()
            
        except KeyboardInterrupt:
            console.print("\n\n[yellow]检测到中断，输入 'exit' 退出程序[/yellow]\n")
            continue
        except Exception as e:
            console.print(f"\n[red]发生错误: {e}[/red]\n")
            continue


if __name__ == "__main__":
    main()

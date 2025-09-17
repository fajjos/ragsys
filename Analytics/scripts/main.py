#!/usr/bin/env python3
"""
Production-Ready RAG Application for Task Management
===================================================

This application provides a comprehensive RAG (Retrieval-Augmented Generation) system
for querying task management data stored in MongoDB using Ollama LLM.

Features:
- MongoDB integration for data retrieval (with Atlas Vector Search)
- Embeddings stored in MongoDB documents
- Ollama LLM integration (llama3.1:8b)
- Terminal-based interface for testing
- Comprehensive error handling and logging
"""

import sys
import logging
import json
from typing import List, Dict, Any
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt
from rich.text import Text
from rich import print as rprint

from backend.rag_system import rag_system
from backend.config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('rag_app.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)
console = Console()

class RAGTerminalInterface:
    def __init__(self):
        self.console = Console()
        self.running = True
    
    def print_banner(self):
        """Print application banner"""
        banner = """
╔══════════════════════════════════════════════════════════════╗
║                    RAG Task Management System                ║
║                                                              ║
║  MongoDB Vector Search + Ollama                              ║
║  Model: llama3.1:8b                                         ║
╚══════════════════════════════════════════════════════════════╝
        """
        self.console.print(Panel(banner, style="bold blue"))
    
    def print_help(self):
        """Print help information"""
        commands = rag_system.get_available_commands()
        
        table = Table(title="Available Commands", show_header=True, header_style="bold magenta")
        table.add_column("Command", style="cyan", no_wrap=True)
        table.add_column("Description", style="white")
        
        for cmd in commands:
            if " - " in cmd:
                command, description = cmd.split(" - ", 1)
                table.add_row(command, description)
            else:
                table.add_row(cmd, "")
        
        self.console.print(table)
    
    def print_stats(self):
        """Print system statistics"""
        try:
            stats = rag_system.get_system_stats()
            
            if "error" in stats:
                self.console.print(f"[red]Error getting stats: {stats['error']}[/red]")
                return
            
            # Database stats
            db_stats = stats.get("database", {})
            db_table = Table(title="Database Statistics", show_header=True, header_style="bold green")
            db_table.add_column("Metric", style="cyan")
            db_table.add_column("Value", style="white")
            
            for key, value in db_stats.items():
                db_table.add_row(key, str(value))
            
            self.console.print(db_table)
            
            # Vector database stats
            vector_stats = stats.get("vector_database", {})
            if vector_stats:
                vector_table = Table(title="Vector Database Statistics", show_header=True, header_style="bold green")
                vector_table.add_column("Metric", style="cyan")
                vector_table.add_column("Value", style="white")
                
                for key, value in vector_stats.items():
                    vector_table.add_row(key, str(value))
                
                self.console.print(vector_table)
            
            # LLM stats
            llm_stats = stats.get("llm", {})
            llm_table = Table(title="LLM Configuration", show_header=True, header_style="bold green")
            llm_table.add_column("Setting", style="cyan")
            llm_table.add_column("Value", style="white")
            
            for key, value in llm_stats.items():
                llm_table.add_row(key, str(value))
            
            self.console.print(llm_table)
            
        except Exception as e:
            self.console.print(f"[red]Error displaying stats: {e}[/red]")
    
    def _format_field_details(self, metadata):
        """Format fieldDetails using question name mapping"""
        if not metadata:
            return ""
        field_details = []
        for key, value in metadata.items():
            if key.startswith("field_"):
                qid = key.replace("field_", "")
                qname = rag_system.get_question_name(qid)
                field_details.append(f"{qname}: {value}")
        return " | ".join(field_details)

    def handle_query(self, query_text: str, use_rag: bool = True):
        """Handle user queries"""
        try:
            self.console.print(f"\n[bold]Processing query:[/bold] {query_text}")
            self.console.print(f"[dim]Using {'RAG' if use_rag else 'direct LLM'} mode[/dim]\n")
            
            result = rag_system.query(query_text, use_rag=use_rag)
            
            if result["success"]:
                # Display response
                response_text = Text(result["response"])
                self.console.print(Panel(response_text, title="Response", border_style="green"))
                
                # Display retrieved documents if using RAG
                if use_rag and result.get("retrieved_docs"):
                    docs = result["retrieved_docs"]
                    self.console.print(f"\n[bold]Retrieved {len(docs)} documents:[/bold]")
                    
                    for i, doc in enumerate(docs, 1):
                        metadata = doc.get("metadata", {})
                        doc_type = metadata.get("type", "document")
                        gid = metadata.get("gid", "")
                        distance = doc.get("distance", 0)
                        # Format fieldDetails using question name mapping
                        field_details_str = self._format_field_details(metadata)
                        doc_panel = Panel(
                            f"Type: {doc_type}\nGID: {gid}\nDistance: {distance:.4f}\n{field_details_str}\n\n{doc.get('document', '')[:200]}...",
                            title=f"Document {i}",
                            border_style="yellow"
                        )
                        self.console.print(doc_panel)
            else:
                self.console.print(f"[red]Error: {result.get('error', 'Unknown error')}[/red]")
                
        except Exception as e:
            self.console.print(f"[red]Error processing query: {e}[/red]")
    
    def handle_search_gid(self, gid: str):
        """Handle GID search"""
        try:
            self.console.print(f"\n[bold]Searching for GID:[/bold] {gid}")
            
            result = rag_system.search_by_gid(gid)
            
            if result["success"]:
                task = result["task"]
                task_text = json.dumps(task, indent=2, default=str)
                
                self.console.print(Panel(
                    task_text,
                    title=f"Task Found - GID: {gid}",
                    border_style="green"
                ))
            else:
                self.console.print(f"[red]Error: {result.get('error', 'Unknown error')}[/red]")
                
        except Exception as e:
            self.console.print(f"[red]Error searching GID: {e}[/red]")
    
    def handle_reload(self):
        """Handle data reload"""
        try:
            self.console.print("\n[bold]Reloading and reindexing data...[/bold]")
            
            success = rag_system.load_and_index_data()
            
            if success:
                self.console.print("[green]Data reloaded and indexed successfully![/green]")
            else:
                self.console.print("[red]Failed to reload data[/red]")
                
        except Exception as e:
            self.console.print(f"[red]Error reloading data: {e}[/red]")
    
    def handle_debug_query(self, query_text: str):
        """Handle debug query to see what's happening internally"""
        try:
            self.console.print(f"\n[bold]Debugging query:[/bold] {query_text}")
            
            if rag_system.advanced_executor:
                debug_result = rag_system.advanced_executor.debug_query_execution(query_text)
                
                if debug_result.get('success'):
                    self.console.print(f"[green]Debug successful![/green]")
                    
                    # Show parsed query
                    if 'parsed_query' in debug_result:
                        parsed = debug_result['parsed_query']
                        self.console.print(f"\n[bold]Parsed Query:[/bold]")
                        self.console.print(f"  Type: {parsed.get('query_type')}")
                        self.console.print(f"  Field Filters: {parsed.get('field_filters')}")
                        self.console.print(f"  Comparison Filters: {parsed.get('comparison_filters')}")
                    
                    # Show numeric score fields found
                    if 'numeric_fields' in debug_result:
                        self.console.print(f"\n[bold]Numeric Score Fields Found:[/bold]")
                        for field in debug_result['numeric_fields']:
                            self.console.print(f"  ID: {field.get('field_id')}, Name: {field.get('field_name')}")
                            if 'sample_values' in field:
                                self.console.print(f"    Sample Values: {field.get('sample_values')}")
                    
                    # Show MongoDB query
                    if 'mongo_query' in debug_result:
                        self.console.print(f"\n[bold]MongoDB Query:[/bold]")
                        self.console.print(f"  {debug_result['mongo_query']}")
                    
                    # Show results
                    if 'result_count' in debug_result:
                        self.console.print(f"\n[bold]Results:[/bold] {debug_result['result_count']} found")
                    
                else:
                    self.console.print(f"[red]Debug failed: {debug_result.get('error', 'Unknown error')}[/red]")
                    
                    # Show what we have
                    if 'parsed_query' in debug_result:
                        self.console.print(f"\n[dim]Parsed query: {debug_result['parsed_query']}[/dim]")
                    if 'numeric_fields' in debug_result:
                        self.console.print(f"\n[dim]Numeric fields: {debug_result['numeric_fields']}[/dim]")
                    if 'mongo_query' in debug_result:
                        self.console.print(f"\n[dim]MongoDB query: {debug_result['mongo_query']}[/dim]")
            else:
                self.console.print("[red]Advanced executor not available[/red]")
                
        except Exception as e:
            self.console.print(f"[red]Error during debug: {e}[/red]")
    
    def run(self):
        """Main application loop"""
        try:
            self.print_banner()
            
            # Initialize RAG system
            self.console.print("\n[bold]Initializing RAG system...[/bold]")
            rag_system._initialize_system()
            
            # Initial data loading
            self.console.print("\n[bold]Loading and indexing data from MongoDB...[/bold]")
            success = rag_system.load_and_index_data()
            
            if success:
                self.console.print("[green]Data loaded and indexed successfully![/green]")
            else:
                self.console.print("[yellow]Warning: Failed to load data. You can try 'reload' command later.[/yellow]")
            
            self.console.print("\n[bold]System ready! Type 'help' for available commands.[/bold]\n")
            
            while self.running:
                try:
                    user_input = Prompt.ask("\n[bold cyan]RAG[/bold cyan] > ")
                    
                    if not user_input.strip():
                        continue
                    
                    # Allow free-form prompts: if input starts with known command word, treat as command; otherwise default to query
                    raw = user_input.strip()
                    parts = raw.split(" ", 1)
                    command = parts[0].lower()
                    args = parts[1] if len(parts) > 1 else ""

                    if command in ["quit", "exit"]:
                        self.running = False
                        self.console.print("[yellow]Goodbye![/yellow]")
                        
                    elif command == "help":
                        self.print_help()
                        
                    elif command == "stats":
                        self.print_stats()
                        
                    elif command == "reload":
                        self.handle_reload()
                        
                    elif command == "direct":
                        if not args:
                            self.console.print("[red]Please provide a query text[/red]")
                        else:
                            self.handle_query(args, use_rag=False)
                            
                    elif command == "search":
                        if not args:
                            self.console.print("[red]Please provide a GID[/red]")
                        else:
                            self.handle_search_gid(args)
                            
                    elif command == "debug":
                        if not args:
                            self.console.print("[red]Please provide a query to debug[/red]")
                        else:
                            self.handle_debug_query(args)
                            
                    else:
                        # Default: treat any free text as a RAG query
                        self.handle_query(raw, use_rag=True)
                        
                except KeyboardInterrupt:
                    self.console.print("\n[yellow]Use 'quit' or 'exit' to close the application[/yellow]")
                except Exception as e:
                    self.console.print(f"[red]Error processing command: {e}[/red]")
                    
        except Exception as e:
            self.console.print(f"[red]Fatal error: {e}[/red]")
        finally:
            rag_system.cleanup()

def main():
    """Main entry point"""
    try:
        interface = RAGTerminalInterface()
        interface.run()
    except KeyboardInterrupt:
        console.print("\n[yellow]Application interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[red]Fatal error: {e}[/red]")
        logger.error(f"Fatal error in main: {e}")

if __name__ == "__main__":
    main() 
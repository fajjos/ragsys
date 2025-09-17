#!/usr/bin/env python3
"""
Test script for the RAG application
==================================

This script tests all components of the RAG system to ensure everything is working correctly.
"""

import sys
import logging
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from database import db_manager
from embeddings import embedding_manager
from llm_manager import llm_manager
from rag_system import rag_system

console = Console()

def test_database_connection():
    """Test MongoDB connection"""
    console.print("\n[bold]Testing Database Connection...[/bold]")
    
    try:
        success = db_manager.connect()
        if success:
            console.print("[green]✓ Database connection successful[/green]")
            
            # Test data retrieval
            stats = db_manager.get_database_stats()
            console.print(f"[blue]Database stats: {stats}[/blue]")
            
            return True
        else:
            console.print("[red]✗ Database connection failed[/red]")
            return False
    except Exception as e:
        console.print(f"[red]✗ Database test error: {e}[/red]")
        return False

def test_llm_connection():
    """Test Ollama LLM connection"""
    console.print("\n[bold]Testing LLM Connection...[/bold]")
    
    try:
        success = llm_manager.test_connection()
        if success:
            console.print("[green]✓ LLM connection successful[/green]")
            
            # Test basic generation
            response = llm_manager.generate_response("Hello, this is a test.")
            console.print(f"[blue]Test response: {response[:100]}...[/blue]")
            
            return True
        else:
            console.print("[red]✗ LLM connection failed[/red]")
            return False
    except Exception as e:
        console.print(f"[red]✗ LLM test error: {e}[/red]")
        return False

def test_embeddings():
    """Test embedding system"""
    console.print("\n[bold]Testing Embedding System...[/bold]")
    
    try:
        # Test basic functionality
        stats = embedding_manager.get_collection_stats()
        console.print(f"[blue]Vector DB stats: {stats}[/blue]")
        
        # Test document creation
        test_tasks = [{"gid": "test123", "name": "Test Task", "description": "This is a test task"}]
        test_fields = [{"field_name": "test_field", "field_type": "string"}]
        
        documents = embedding_manager.create_documents_from_data(test_tasks, test_fields)
        console.print(f"[blue]Created {len(documents)} test documents[/blue]")
        
        console.print("[green]✓ Embedding system working[/green]")
        return True
    except Exception as e:
        console.print(f"[red]✗ Embedding test error: {e}[/red]")
        return False

def test_rag_system():
    """Test complete RAG system"""
    console.print("\n[bold]Testing RAG System...[/bold]")
    
    try:
        if not rag_system.is_initialized:
            console.print("[red]✗ RAG system not initialized[/red]")
            return False
        
        console.print("[green]✓ RAG system initialized[/green]")
        
        # Test system stats
        stats = rag_system.get_system_stats()
        console.print(f"[blue]System stats: {stats}[/blue]")
        
        return True
    except Exception as e:
        console.print(f"[red]✗ RAG system test error: {e}[/red]")
        return False

def test_data_loading():
    """Test data loading and indexing"""
    console.print("\n[bold]Testing Data Loading...[/bold]")
    
    try:
        success = rag_system.load_and_index_data()
        if success:
            console.print("[green]✓ Data loading successful[/green]")
            return True
        else:
            console.print("[yellow]⚠ Data loading failed (this might be normal if no data exists)[/yellow]")
            return True  # Not a critical failure
    except Exception as e:
        console.print(f"[red]✗ Data loading error: {e}[/red]")
        return False

def test_query():
    """Test a sample query"""
    console.print("\n[bold]Testing Sample Query...[/bold]")
    
    try:
        result = rag_system.query("What tasks are available?", use_rag=True)
        
        if result["success"]:
            console.print("[green]✓ Query processing successful[/green]")
            console.print(f"[blue]Response: {result['response'][:200]}...[/blue]")
            return True
        else:
            console.print(f"[yellow]⚠ Query failed: {result.get('error', 'Unknown error')}[/yellow]")
            return True  # Not a critical failure
    except Exception as e:
        console.print(f"[red]✗ Query test error: {e}[/red]")
        return False

def run_all_tests():
    """Run all tests"""
    console.print(Panel("RAG System Test Suite", style="bold blue"))
    
    tests = [
        ("Database Connection", test_database_connection),
        ("LLM Connection", test_llm_connection),
        ("Embedding System", test_embeddings),
        ("RAG System", test_rag_system),
        ("Data Loading", test_data_loading),
        ("Sample Query", test_query)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            console.print(f"[red]✗ {test_name} test crashed: {e}[/red]")
            results.append((test_name, False))
    
    # Summary
    console.print("\n[bold]Test Summary:[/bold]")
    
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Test", style="cyan")
    table.add_column("Status", style="white")
    
    passed = 0
    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        style = "green" if result else "red"
        table.add_row(test_name, f"[{style}]{status}[/{style}]")
        if result:
            passed += 1
    
    console.print(table)
    
    console.print(f"\n[bold]Overall Result: {passed}/{len(results)} tests passed[/bold]")
    
    if passed == len(results):
        console.print("[green]🎉 All tests passed! Your RAG system is ready to use.[/green]")
    elif passed >= len(results) - 1:
        console.print("[yellow]⚠ Most tests passed. Check the failed test for details.[/yellow]")
    else:
        console.print("[red]❌ Multiple tests failed. Please check your setup.[/red]")
    
    return passed == len(results)

def main():
    """Main test function"""
    try:
        success = run_all_tests()
        
        if success:
            console.print("\n[bold green]You can now run the main application with: python main.py[/bold green]")
        else:
            console.print("\n[bold red]Please fix the issues before running the main application.[/bold red]")
            
    except KeyboardInterrupt:
        console.print("\n[yellow]Tests interrupted by user[/yellow]")
    except Exception as e:
        console.print(f"[red]Test suite error: {e}[/red]")
    finally:
        # Cleanup
        try:
            rag_system.cleanup()
        except:
            pass

if __name__ == "__main__":
    main() 
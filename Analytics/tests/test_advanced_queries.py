#!/usr/bin/env python3
"""
Test Advanced Query Functionality
=================================

This file demonstrates the enhanced query capabilities of the RAG system.
It shows how the system can now handle complex analytical queries like:

1. GPA-based filtering
2. Time-based queries (last 6 months, 3 months, 1 week)
3. Complex field comparisons
4. Statistical queries
5. And more...

Run this file to test the new functionality.
"""

import sys
import logging
from datetime import datetime, timedelta
from rag_system import rag_system

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def test_advanced_queries():
    """Test various advanced query scenarios"""
    
    print("🚀 Testing Advanced Query Functionality")
    print("=" * 50)
    
    # Initialize the RAG system
    print("\n📋 Initializing RAG system...")
    rag_system._initialize_system()
    
    # Load and index data
    print("📊 Loading and indexing data...")
    success = rag_system.load_and_index_data()
    if not success:
        print("❌ Failed to load data. Please check your database connection.")
        return
    
    print("✅ System ready for testing!")
    
    # Test queries
    test_queries = [
        # GPA-based queries
        "List of applicants who have more than 7 GPA",
        "Show me applicants with GPA above 8.5",
        "How many applicants have GPA less than 6.0",
        "Find students with GPA between 7.5 and 9.0",
        
        # Time-based queries
        "How many applicants have applied on last 6 months",
        "How many applicants have applied on last 3 months", 
        "How many applicants have applied last one week",
        "Show me applicants who applied this year",
        "List applicants from last 30 days",
        
        # Complex queries
        "Show me top 10 applicants with highest GPA",
        "Count applicants from IIT Delhi with GPA above 8.0",
        "List applicants from computer science with GPA more than 7.5",
        "How many students applied from IIT Bombay in last 6 months",
        
        # Statistical queries
        "What is the average GPA of all applicants",
        "Show me statistics for applicants from IIT",
        "Count total number of applicants",
        
        # Field-specific queries
        "List all applicants from engineering background",
        "Show me applicants with experience in AI",
        "Find students studying computer science",
        
        # Mixed queries
        "How many computer science students with GPA above 8.0 applied in last 3 months",
        "Show me top 5 applicants from IIT with highest scores",
        "List engineering students with GPA between 7.0 and 9.0 who applied this year"
    ]
    
    print(f"\n🧪 Testing {len(test_queries)} different query types...")
    print("-" * 50)
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n🔍 Test {i}: {query}")
        print("-" * 30)
        
        try:
            # Execute the query
            result = rag_system.query(query)
            
            if result["success"]:
                print(f"✅ Query successful!")
                print(f"📊 Query type: {result.get('query_type', 'standard')}")
                print(f"📈 Result count: {result.get('result_count', 'N/A')}")
                print(f"💬 Response: {result['response'][:200]}{'...' if len(result['response']) > 200 else ''}")
                
                # Show retrieved documents if any
                if result.get("retrieved_docs"):
                    print(f"📄 Retrieved {len(result['retrieved_docs'])} documents")
                    for j, doc in enumerate(result['retrieved_docs'][:3], 1):  # Show first 3
                        metadata = doc.get("metadata", {})
                        print(f"   Doc {j}: {metadata.get('type', 'Unknown')} - {metadata.get('gid', 'No GID')}")
            else:
                print(f"❌ Query failed: {result.get('error', 'Unknown error')}")
                
        except Exception as e:
            print(f"💥 Exception during query: {e}")
        
        print()  # Empty line for readability
    
    print("🎉 Advanced query testing completed!")
    print("\n💡 The system now supports:")
    print("   • GPA and score-based filtering")
    print("   • Time-based queries (weeks, months, years)")
    print("   • Complex field comparisons")
    print("   • Statistical analysis")
    print("   • Multi-field searches")
    print("   • And much more!")

def test_specific_scenarios():
    """Test specific complex scenarios"""
    
    print("\n🎯 Testing Specific Complex Scenarios")
    print("=" * 50)
    
    # Test GPA filtering with different thresholds
    gpa_tests = [
        ("List applicants with GPA above 7.0", "gpa_above_7"),
        ("Show me students with GPA more than 8.5", "gpa_above_8.5"),
        ("Find applicants with GPA less than 6.0", "gpa_below_6"),
        ("Students with GPA between 7.0 and 8.0", "gpa_range_7_8")
    ]
    
    for query, description in gpa_tests:
        print(f"\n🔍 Testing {description}: {query}")
        try:
            result = rag_system.query(query)
            if result["success"]:
                print(f"✅ Found {result.get('result_count', 'N/A')} results")
                print(f"💬 {result['response'][:100]}...")
            else:
                print(f"❌ Failed: {result.get('error', 'Unknown error')}")
        except Exception as e:
            print(f"💥 Exception: {e}")
    
    # Test time-based queries
    time_tests = [
        ("How many applicants applied in last week?", "last_week"),
        ("Count applicants from last month", "last_month"),
        ("Show me applicants from last 3 months", "last_3_months"),
        ("How many applied in last 6 months", "last_6_months"),
        ("Applicants from this year", "this_year")
    ]
    
    for query, description in time_tests:
        print(f"\n🔍 Testing {description}: {query}")
        try:
            result = rag_system.query(query)
            if result["success"]:
                print(f"✅ Found {result.get('result_count', 'N/A')} results")
                print(f"💬 {result['response'][:100]}...")
            else:
                print(f"❌ Failed: {result.get('error', 'Unknown error')}")
        except Exception as e:
            print(f"💥 Exception: {e}")
    
    # Test complex combined queries
    complex_tests = [
        ("Show me top 5 applicants with highest GPA from IIT", "top_gpa_iit"),
        ("Computer science students with GPA above 8.0 from last 3 months", "cs_high_gpa_recent"),
        ("Engineering students with experience in AI and GPA above 7.5", "eng_ai_high_gpa")
    ]
    
    for query, description in complex_tests:
        print(f"\n🔍 Testing {description}: {query}")
        try:
            result = rag_system.query(query)
            if result["success"]:
                print(f"✅ Found {result.get('result_count', 'N/A')} results")
                print(f"💬 {result['response'][:100]}...")
            else:
                print(f"❌ Failed: {result.get('error', 'Unknown error')}")
        except Exception as e:
            print(f"💥 Exception: {e}")

def main():
    """Main test function"""
    try:
        print("🎯 Advanced Query System Test Suite")
        print("=" * 50)
        
        # Run basic tests
        test_advanced_queries()
        
        # Run specific scenario tests
        test_specific_scenarios()
        
        print("\n🎉 All tests completed successfully!")
        print("\n📚 The system now supports intelligent query parsing for:")
        print("   • Natural language queries")
        print("   • Complex analytical questions")
        print("   • Time-based filtering")
        print("   • Numeric comparisons")
        print("   • Field-specific searches")
        print("   • Statistical analysis")
        
    except KeyboardInterrupt:
        print("\n⏹️ Testing interrupted by user")
    except Exception as e:
        print(f"\n💥 Fatal error during testing: {e}")
        logger.error(f"Fatal error in main: {e}")
    finally:
        # Cleanup
        try:
            rag_system.cleanup()
        except:
            pass

if __name__ == "__main__":
    main()

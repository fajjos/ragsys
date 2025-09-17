#!/usr/bin/env python3
"""
Test script to verify the optimized query works and finds Al-Quds University applicant
"""

import logging
from rag_system import RAGSystem
from database import db_manager

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_optimized_query():
    """Test the optimized query functionality"""
    
    print("🚀 Testing Optimized Query System")
    print("=" * 60)
    
    # Initialize RAG system
    rag_system = RAGSystem()
    rag_system._initialize_system()
    
    if not rag_system.is_initialized:
        print("❌ Failed to initialize RAG system")
        return
    
    print("✅ RAG system initialized successfully")
    
    # Test the specific query
    test_query = "Show me the applicants who have applied within the qs rating of 851-1000"
    print(f"\n🔍 Testing query: {test_query}")
    print("-" * 60)
    
    # Test the full cross-collection query
    result = rag_system._handle_cross_collection_query(test_query)
    if result:
        print("✅ Cross-collection query successful!")
        print(f"Query type: {result.get('query_type')}")
        print(f"Applicants found: {result.get('applicants_found', 0)}")
        print(f"Universities found: {len(result.get('universities_found', []))}")
        print(f"Response: {result.get('response', 'No response')}")
        
        # Check if we found the Al-Quds University applicant
        if result.get('retrieved_docs'):
            print(f"\n📋 Found {len(result.get('retrieved_docs'))} applicants:")
            for i, applicant in enumerate(result.get('retrieved_docs'), 1):
                print(f"  {i}. GID: {applicant.get('gid')}")
                if 'fieldDetails' in applicant:
                    for field in applicant['fieldDetails']:
                        print(f"     {field.get('questionId')}: {field.get('value')}")
    else:
        print("❌ Cross-collection query failed")

def test_direct_search():
    """Test direct search for Al-Quds University"""
    
    print("\n" + "=" * 60)
    print("🔍 Direct Search Test for Al-Quds University")
    print("=" * 60)
    
    # Connect to database
    if not db_manager.connect():
        print("❌ Cannot connect to database")
        return
    
    print("✅ Database connected successfully")
    
    # Test direct search for Al-Quds University
    search_query = {
        "fieldDetails": {
            "$elemMatch": {
                "value": "Al-Quds University"
            }
        }
    }
    
    results = db_manager.search_tasks(search_query)
    print(f"Direct search for 'Al-Quds University': Found {len(results)} results")
    
    if results:
        print("Sample result:")
        task = results[0]
        print(f"  GID: {task.get('gid')}")
        if 'fieldDetails' in task:
            for field in task['fieldDetails']:
                print(f"    {field.get('questionId')}: {field.get('value')}")

def test_optimized_method():
    """Test the optimized _find_applicants_by_universities method directly"""
    
    print("\n" + "=" * 60)
    print("🔍 Testing Optimized Method Directly")
    print("=" * 60)
    
    # Initialize RAG system
    rag_system = RAGSystem()
    rag_system._initialize_system()
    
    if not rag_system.is_initialized:
        print("❌ Failed to initialize RAG system")
        return
    
    # Test with just Al-Quds University
    universities = ["Al-Quds University"]
    applicants = rag_system._find_applicants_by_universities(universities)
    
    print(f"Found {len(applicants)} applicants for Al-Quds University")
    
    if applicants:
        print("Applicants found:")
        for i, applicant in enumerate(applicants, 1):
            print(f"  {i}. GID: {applicant.get('gid')}")
            if 'fieldDetails' in applicant:
                for field in applicant['fieldDetails']:
                    print(f"     {field.get('questionId')}: {field.get('value')}")

if __name__ == "__main__":
    try:
        test_optimized_query()
        test_direct_search()
        test_optimized_method()
        print("\n🎉 Test completed!")
    except Exception as e:
        logger.error(f"Test failed with error: {e}")
        print(f"❌ Test failed: {e}")


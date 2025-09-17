#!/usr/bin/env python3
"""
Test script for cross-collection query functionality
Demonstrates mapping between task1 and Universityranking collections
"""

import logging
from typing import List, Dict, Any
from rag_system import RAGSystem
from database import db_manager

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class TestConfiguration:
    """Configuration class for test parameters"""
    
    def __init__(self):
        self.sample_data_limit = 3
        self.test_query_templates = [
            "Show me the applicants who have applied within the qs rating of {range}",
            "List all applicants from universities ranked {range} in QS",
            "Who applied to universities with QS ranking {range}?",
            "Show me students who applied to universities in QS range {range}",
            "Find applicants from universities ranked {range} by QS",
        ]
        self.edge_case_templates = [
            "Show me applicants from QS ranking {range}",
            "Who applied to universities ranked {range}?",
            "List applicants from universities with QS ranking {range}",
        ]

def get_available_qs_ranges() -> List[str]:
    """Dynamically get available QS ranking ranges from the database"""
    try:
        if not db_manager.connect():
            logger.warning("Cannot connect to database - no QS ranges available")
            return []
        
        rankings = db_manager.get_all_university_rankings()
        if not rankings:
            logger.warning("No university rankings found in database")
            return []
        
        # Extract unique ranking ranges from actual data only
        ranges = set()
        for ranking in rankings:
            if 'categoryranking' in ranking:
                for cat in ranking['categoryranking']:
                    if 'ranking' in cat and cat['ranking']:
                        try:
                            rank_num = int(cat['ranking'])
                            # Create dynamic ranges based on actual data
                            if rank_num <= 50:
                                ranges.add("1-50")
                            elif rank_num <= 100:
                                ranges.add("51-100")
                            elif rank_num <= 200:
                                ranges.add("101-200")
                            elif rank_num <= 300:
                                ranges.add("201-300")
                            elif rank_num <= 400:
                                ranges.add("301-400")
                            elif rank_num <= 500:
                                ranges.add("401-500")
                            elif rank_num <= 600:
                                ranges.add("501-600")
                            elif rank_num <= 700:
                                ranges.add("601-700")
                            elif rank_num <= 800:
                                ranges.add("701-800")
                            elif rank_num <= 900:
                                ranges.add("801-900")
                            elif rank_num <= 1000:
                                ranges.add("901-1000")
                            else:
                                ranges.add("1000+")
                        except (ValueError, TypeError):
                            continue
        
        available_ranges = sorted(list(ranges))
        logger.info(f"Found {len(available_ranges)} QS ranking ranges in database: {available_ranges}")
        return available_ranges
    
    except Exception as e:
        logger.error(f"Error determining QS ranges from database: {e}")
        return []

def generate_test_queries(config: TestConfiguration, qs_ranges: List[str]) -> List[str]:
    """Generate test queries using available QS ranges"""
    if not qs_ranges:
        logger.warning("No QS ranges available - cannot generate test queries")
        return []
    
    queries = []
    
    # Use available QS ranges for testing
    selected_ranges = qs_ranges[:min(3, len(qs_ranges))]
    
    for template in config.test_query_templates:
        for qs_range in selected_ranges:
            queries.append(template.format(range=qs_range))
    
    return queries

def generate_edge_case_queries(config: TestConfiguration, qs_ranges: List[str]) -> List[str]:
    """Generate edge case queries using available QS ranges"""
    if not qs_ranges:
        logger.warning("No QS ranges available - cannot generate edge case queries")
        return []
    
    queries = []
    
    # Use different QS ranges for edge cases
    if len(qs_ranges) >= 2:
        selected_ranges = qs_ranges[-2:]  # Use last 2 ranges for edge cases
    else:
        selected_ranges = qs_ranges
    
    for template in config.edge_case_templates:
        for qs_range in selected_ranges:
            queries.append(template.format(range=qs_range))
    
    return queries

def test_cross_collection_query():
    """Test the cross-collection query functionality"""
    
    print("🚀 Testing Cross-Collection Query Functionality")
    print("=" * 60)
    
    # Initialize configuration
    config = TestConfiguration()
    
    # Get available QS ranges dynamically
    qs_ranges = get_available_qs_ranges()
    
    if not qs_ranges:
        print("❌ No QS ranking ranges found in database!")
        print("   Please ensure your database contains university ranking data.")
        print("   The system cannot generate test queries without this data.")
        return
    
    print(f"📊 Available QS ranking ranges: {', '.join(qs_ranges)}")
    
    # Initialize RAG system
    rag_system = RAGSystem()
    rag_system._initialize_system()
    
    if not rag_system.is_initialized:
        print("❌ Failed to initialize RAG system")
        return
    
    print("✅ RAG system initialized successfully")
    
    # Generate test queries dynamically
    test_queries = generate_test_queries(config, qs_ranges)
    
    if not test_queries:
        print("❌ Could not generate test queries!")
        return
    
    # Test the first generated query as main example
    main_query = test_queries[0]
    print(f"\n🔍 Testing main query: {main_query}")
    print("-" * 60)
    
    # Execute the query
    result = rag_system.query(main_query)
    
    if result.get('success'):
        print("✅ Query executed successfully!")
        print(f"📊 Query type: {result.get('query_type', 'unknown')}")
        print(f"📈 Results found: {result.get('applicants_found', 0)}")
        
        if result.get('universities_found'):
            print(f"🏫 Universities found: {result['universities_found']}")
        
        print("\n📋 Response:")
        print(result.get('response', 'No response generated'))
        
    else:
        print("❌ Query failed!")
        print(f"Error: {result.get('error', 'Unknown error')}")
    
    # Test additional variations
    print("\n" + "=" * 60)
    print("🧪 Testing Additional Query Variations")
    print("=" * 60)
    
    for i, query in enumerate(test_queries[1:], 1):
        print(f"\n{i}. Testing: {query}")
        print("-" * 40)
        
        result = rag_system.query(query)
        
        if result.get('success'):
            print(f"✅ Success - Found {result.get('applicants_found', 0)} applicants")
            if result.get('universities_found'):
                print(f"   Universities: {result['universities_found']}")
        else:
            print(f"❌ Failed: {result.get('error', 'Unknown error')}")
    
    # Test edge cases
    print("\n" + "=" * 60)
    print("🔬 Testing Edge Cases")
    print("=" * 60)
    
    edge_cases = generate_edge_case_queries(config, qs_ranges)
    
    if not edge_cases:
        print("⚠️  Not enough QS ranges available for edge case testing")
    else:
        for i, query in enumerate(edge_cases, 1):
            print(f"\n{i}. Testing: {query}")
            print("-" * 40)
            
            result = rag_system.query(query)
            
            if result.get('success'):
                print(f"✅ Success - Found {result.get('applicants_found', 0)} applicants")
                if result.get('universities_found'):
                    print(f"   Universities: {result['universities_found']}")
            else:
                print(f"❌ Failed: {result.get('error', 'Unknown error')}")

def test_data_integrity():
    """Test data integrity and show sample data"""
    
    print("\n" + "=" * 60)
    print("📊 Data Integrity Check")
    print("=" * 60)
    
    # Initialize configuration
    config = TestConfiguration()
    
    # Check database connection
    if not db_manager.connect():
        print("❌ Cannot connect to database")
        return
    
    # Get sample data dynamically
    all_tasks = db_manager.get_all_tasks()
    all_rankings = db_manager.get_all_university_rankings()
    
    # Use configuration for sample size
    sample_size = min(config.sample_data_limit, len(all_tasks))
    tasks = all_tasks[:sample_size] if all_tasks else []
    
    sample_rankings_size = min(config.sample_data_limit, len(all_rankings))
    rankings = all_rankings[:sample_rankings_size] if all_rankings else []
    
    print(f"📋 Sample Tasks ({len(tasks)} shown out of {len(all_tasks)} total):")
    for i, task in enumerate(tasks, 1):
        print(f"  {i}. GID: {task.get('gid', 'N/A')}")
        if 'fieldDetails' in task:
            field_limit = min(3, len(task['fieldDetails']))
            for field in task['fieldDetails'][:field_limit]:
                print(f"     - {field.get('questionId', 'N/A')}: {field.get('value', 'N/A')}")
    
    print(f"\n🏫 Sample University Rankings ({len(rankings)} shown out of {len(all_rankings)} total):")
    for i, ranking in enumerate(rankings, 1):
        print(f"  {i}. {ranking.get('name', 'N/A')}")
        if 'categoryranking' in ranking:
            for cat in ranking['categoryranking']:
                print(f"     - {cat.get('type', 'N/A')}: {cat.get('ranking', 'N/A')}")

if __name__ == "__main__":
    try:
        test_cross_collection_query()
        test_data_integrity()
        print("\n🎉 All tests completed!")
    except Exception as e:
        logger.error(f"Test failed with error: {e}")
        print(f"❌ Test failed: {e}")

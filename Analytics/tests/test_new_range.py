#!/usr/bin/env python3
"""
Test script to debug the new QS range "851-1000" issue
"""

import logging
from rag_system import RAGSystem
from database import db_manager

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_new_range():
    """Test the new QS range 851-1000"""
    
    print("🔍 Testing New QS Range: 851-1000")
    print("=" * 60)
    
    # Initialize RAG system
    rag_system = RAGSystem()
    rag_system._initialize_system()
    
    if not rag_system.is_initialized:
        print("❌ Failed to initialize RAG system")
        return
    
    print("✅ RAG system initialized successfully")
    
    # Test the specific query
    test_query = "show me applicants from the qs ranking 851-1000"
    print(f"\n🔍 Testing query: {test_query}")
    print("-" * 60)
    
    # Test QS range extraction
    qs_range = rag_system._extract_qs_range(test_query)
    print(f"Extracted QS range: {qs_range}")
    
    if qs_range:
        # Test university discovery
        universities = rag_system._find_universities_by_qs_range(qs_range)
        print(f"Found {len(universities)} universities in QS range {qs_range}")
        
        if universities:
            print("Sample universities:")
            for i, uni in enumerate(universities[:5], 1):
                print(f"  {i}. {uni}")
        
        # Test applicant discovery
        applicants = rag_system._find_applicants_by_universities(universities)
        print(f"Found {len(applicants)} applicants")
        
        if applicants:
            print("Sample applicants:")
            for i, applicant in enumerate(applicants[:3], 1):
                print(f"  {i}. GID: {applicant.get('gid')}")
                if 'fieldDetails' in applicant:
                    for field in applicant['fieldDetails']:
                        print(f"     {field.get('questionId')}: {field.get('value')}")
    
    # Test the full cross-collection query
    print(f"\n🎯 Testing full cross-collection query:")
    print("-" * 60)
    
    result = rag_system._handle_cross_collection_query(test_query)
    if result:
        print("✅ Cross-collection query successful!")
        print(f"Query type: {result.get('query_type')}")
        print(f"Applicants found: {result.get('applicants_found', 0)}")
        print(f"Universities found: {result.get('universities_found', 0)}")
        print(f"Response: {result.get('response', 'No response')}")
    else:
        print("❌ Cross-collection query failed")

def test_database_connection():
    """Test database connection and data availability"""
    
    print("\n" + "=" * 60)
    print("🔍 Database Connection Test")
    print("=" * 60)
    
    # Connect to database
    if not db_manager.connect():
        print("❌ Cannot connect to database")
        return
    
    print("✅ Database connected successfully")
    
    # Check if we have university ranking data
    try:
        rankings = db_manager.get_all_university_rankings()
        print(f"Total university rankings: {len(rankings)}")
        
        # Look for QS rankings in the 851-1000 range
        qs_rankings = []
        for ranking in rankings:
            if 'categoryranking' in ranking:
                for cat in ranking['categoryranking']:
                    if cat.get('type', '').lower() == 'qs':
                        ranking_value = cat.get('ranking', '')
                        if ranking_value:
                            # Try to parse the ranking
                            try:
                                if '-' in ranking_value:
                                    parts = ranking_value.split('-')
                                    if len(parts) == 2:
                                        start = int(parts[0])
                                        end = int(parts[1])
                                        if start >= 851 and end <= 1000:
                                            qs_rankings.append({
                                                'name': ranking.get('name', 'Unknown'),
                                                'ranking': ranking_value
                                            })
                            except:
                                pass
        
        print(f"QS rankings in range 851-1000: {len(qs_rankings)}")
        if qs_rankings:
            print("Sample QS rankings in range:")
            for i, ranking in enumerate(qs_rankings[:5], 1):
                print(f"  {i}. {ranking['name']}: {ranking['ranking']}")
        
    except Exception as e:
        print(f"❌ Error checking university rankings: {e}")

if __name__ == "__main__":
    try:
        test_new_range()
        test_database_connection()
        print("\n🎉 Test completed!")
    except Exception as e:
        logger.error(f"Test failed with error: {e}")
        print(f"❌ Test failed: {e}")


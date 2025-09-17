#!/usr/bin/env python3
"""
Simple Test for Query Parsing
=============================
"""

from rag_system import rag_system

def test_query_parsing():
    """Test the query parsing process"""
    
    print("🧪 Testing Query Parsing")
    print("=" * 50)
    
    # Initialize the system
    print("\n📋 Initializing RAG system...")
    rag_system._initialize_system()
    
    # Load data
    print("📊 Loading data...")
    success = rag_system.load_and_index_data()
    if not success:
        print("❌ Failed to load data")
        return
    
    print("✅ System ready for testing")
    
    # Test query
    test_query = "List of applicants who have more than 7 GPA"
    print(f"\n🧪 Testing query: {test_query}")
    print("-" * 50)
    
    try:
        # Parse the query
        if rag_system.advanced_executor:
            parsed_query = rag_system.advanced_executor.parser.parse_query(test_query)
            print(f"\n📊 Parsed Query:")
            print(f"  Query Type: {parsed_query.get('query_type')}")
            print(f"  Field Filters: {parsed_query.get('field_filters')}")
            print(f"  Comparison Filters: {parsed_query.get('comparison_filters')}")
            print(f"  Search Terms: {parsed_query.get('search_terms')}")
            
            # Check field filters structure
            field_filters = parsed_query.get('field_filters', [])
            if field_filters:
                print(f"\n🔍 Field Filter Details:")
                for i, filter_info in enumerate(field_filters):
                    print(f"  Filter {i+1}:")
                    print(f"    Field Type: {filter_info.get('field_type')}")
                    print(f"    Field ID: {filter_info.get('field_id')}")
                    print(f"    Field Name: {filter_info.get('field_name')}")
                    print(f"    Comparison: {filter_info.get('comparison')}")
                    print(f"    Value: {filter_info.get('value')}")
                    print(f"    Has comparison: {'comparison' in filter_info}")
                    print(f"    Has value: {'value' in filter_info}")
            
            # Build MongoDB query
            print(f"\n🗄️ Building MongoDB Query...")
            mongo_query = rag_system.advanced_executor._build_mongo_query(parsed_query)
            print(f"  Final Query: {mongo_query}")
            
        else:
            print("❌ Advanced executor not available")
            
    except Exception as e:
        print(f"💥 Exception during testing: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_query_parsing()

#!/usr/bin/env python3
"""
Debug GPA Query Issue
=====================

This script helps debug why GPA queries aren't working.
"""

import logging
from backend.rag_system import rag_system

# Enable debug logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def debug_gpa_query():
    """Debug the GPA query issue"""
    
    print("🔍 Debugging GPA Query Issue")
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
    
    print("✅ System ready for debugging")
    
    # Test query: "List of applicants who have more than 7 GPA"
    test_query = "List of applicants who have more than 7 GPA"
    
    print(f"\n🧪 Testing query: {test_query}")
    print("-" * 50)
    
    try:
        # Use the debug method
        debug_result = rag_system.debug_query_execution(test_query)
        
        print(f"\n📊 Debug Results:")
        print(f"Success: {debug_result.get('success')}")
        
        if 'error' in debug_result:
            print(f"Error: {debug_result['error']}")
        
        if 'parsed_query' in debug_result:
            print(f"\n🔍 Parsed Query:")
            parsed = debug_result['parsed_query']
            print(f"  Query Type: {parsed.get('query_type')}")
            print(f"  Field Filters: {parsed.get('field_filters')}")
            print(f"  Comparison Filters: {parsed.get('comparison_filters')}")
        
        if 'numeric_fields' in debug_result:
            print(f"\n🎯 Numeric Score Fields Found:")
            for field in debug_result['numeric_fields']:
                print(f"  Field ID: {field.get('field_id')}")
                print(f"  Field Name: {field.get('field_name')}")
                if 'sample_values' in field:
                    print(f"    Sample Values: {field.get('sample_values')}")
        
        if 'mongo_query' in debug_result:
            print(f"\n🗄️ MongoDB Query:")
            print(f"  Query: {debug_result['mongo_query']}")
        
        if 'result_count' in debug_result:
            print(f"\n📈 Results:")
            print(f"  Count: {debug_result['result_count']}")
        
        if 'sample_task' in debug_result and debug_result['sample_task']:
            print(f"\n📄 Sample Task:")
            sample = debug_result['sample_task']
            print(f"  GID: {sample.get('gid')}")
            if 'fieldDetails' in sample:
                print(f"  Field Details Count: {len(sample['fieldDetails'])}")
                for i, field in enumerate(sample['fieldDetails'][:5]):  # Show first 5
                    print(f"    Field {i}: questionId={field.get('questionId')}, value={field.get('value')}")
            
    except Exception as e:
        print(f"💥 Exception during debug: {e}")
        import traceback
        traceback.print_exc()

def test_direct_database_query():
    """Test a direct database query to see if the data is accessible"""
    
    print(f"\n🗄️ Testing Direct Database Query")
    print("-" * 50)
    
    try:
        # Test 1: Get all tasks
        db_manager = rag_system.get_database_manager()
        all_tasks = db_manager.get_all_tasks()
        print(f"Total tasks in database: {len(all_tasks)}")
        
        if all_tasks:
            # Test 2: Look at first task structure
            first_task = all_tasks[0]
            print(f"\nFirst task GID: {first_task.get('gid')}")
            print(f"First task fieldDetails count: {len(first_task.get('fieldDetails', []))}")
            
            # Test 3: Look for GPA-like fields
            if 'fieldDetails' in first_task:
                print(f"\nField Details:")
                for i, field in enumerate(first_task['fieldDetails']):
                    if isinstance(field, dict):
                        qid = field.get('questionId')
                        value = field.get('value')
                        print(f"  Field {i}: questionId={qid}, value={value}")
                        
                        # Check if this looks like a GPA field
                        try:
                            float_val = float(str(value))
                            if 0 <= float_val <= 10:
                                print(f"    ⭐ Potential GPA field: {qid} = {float_val}")
                        except:
                            pass
            
            # Test 4: Try to find tasks with GPA > 7
            print(f"\n🔍 Testing direct query for GPA > 7...")
            
            # Look for numeric fields dynamically
            numeric_fields = []
            for task in all_tasks[:5]:  # Check first 5 tasks
                if 'fieldDetails' in task:
                    for field in task['fieldDetails']:
                        if isinstance(field, dict) and 'questionId' in field and 'value' in field:
                            try:
                                float_val = float(str(field['value']))
                                if 0 <= float_val <= 10:  # Potential numeric field
                                    numeric_fields.append({
                                        'questionId': field['questionId'],
                                        'sample_value': field['value']
                                    })
                            except:
                                pass
            
            if numeric_fields:
                # Use the first numeric field found
                test_field = numeric_fields[0]['questionId']
                print(f"✅ Found numeric field: {test_field} with sample value: {numeric_fields[0]['sample_value']}")
                
                gpa_query = {
                    "fieldDetails": {
                        "$elemMatch": {
                            "questionId": test_field,
                            "value": {"$gt": 7.0}
                        }
                    }
                }
            else:
                print("❌ No numeric fields found")
                return
            
            print(f"Query: {gpa_query}")
            
            try:
                gpa_results = db_manager.search_tasks(gpa_query)
                print(f"✅ Direct query found {len(gpa_results)} tasks with GPA > 7")
                
                if gpa_results:
                    print(f"Sample results:")
                    for i, task in enumerate(gpa_results[:3]):
                        gpa_value = None
                                                 for field in task.get('fieldDetails', []):
                             if field.get('questionId') == test_field:
                                 gpa_value = field.get('value')
                                 break
                        print(f"  {i+1}. GID: {task.get('gid')}, GPA: {gpa_value}")
                        
            except Exception as e:
                print(f"❌ Direct query failed: {e}")
        
    except Exception as e:
        print(f"💥 Exception during direct database test: {e}")
        import traceback
        traceback.print_exc()

def main():
    """Main debug function"""
    try:
        debug_gpa_query()
        test_direct_database_query()
        
        print(f"\n🎯 Debug Summary:")
        print(f"The issue is likely in one of these areas:")
        print(f"1. Field detection not finding the numeric field")
        print(f"2. Query building not handling numeric comparisons properly")
        print(f"3. MongoDB query syntax issues")
        print(f"4. Data type conversion problems")
        
    except Exception as e:
        print(f"💥 Fatal error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

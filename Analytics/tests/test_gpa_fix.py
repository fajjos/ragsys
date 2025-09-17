#!/usr/bin/env python3
"""
Test GPA Fix
============

This script tests the fixed GPA query functionality.
"""

import logging
from database import MongoDBManager

# Enable debug logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def test_gpa_query():
    """Test the GPA query functionality"""
    
    print("🧪 Testing Fixed GPA Query")
    print("=" * 50)
    
    try:
        # Initialize database manager
        db_manager = MongoDBManager()
        if not db_manager.connect():
            print("❌ Failed to connect to database")
            return
        
        # Test 1: Get all tasks to see the data
        print("\n📊 Getting all tasks...")
        all_tasks = db_manager.get_all_tasks()
        print(f"Total tasks: {len(all_tasks)}")
        
        if all_tasks:
            # Show first task structure
            first_task = all_tasks[0]
            print(f"\nFirst task GID: {first_task.get('gid')}")
            if 'fieldDetails' in first_task:
                for i, field in enumerate(first_task['fieldDetails']):
                    if isinstance(field, dict):
                        qid = field.get('questionId')
                        value = field.get('value')
                        print(f"  Field {i}: questionId={qid}, value={value} (type: {type(value)})")
        
        # Test 2: Try the fixed numeric field search with dynamic field detection
        print(f"\n🔍 Testing numeric field > 7.0 query...")
        
        # First, find numeric fields dynamically
        numeric_fields = []
        if all_tasks:
            for task in all_tasks[:5]:  # Check first 5 tasks
                if 'fieldDetails' in task:
                    for field in task['fieldDetails']:
                        if isinstance(field, dict) and 'questionId' in field and 'value' in field:
                            try:
                                float_val = float(str(field['value']))
                                if 0 <= float_val <= 10:  # Potential GPA-like field
                                    numeric_fields.append({
                                        'questionId': field['questionId'],
                                        'sample_value': field['value'],
                                        'converted_value': float_val
                                    })
                            except:
                                pass
        
        if numeric_fields:
            # Use the first numeric field found
            test_field = numeric_fields[0]['questionId']
            print(f"✅ Found numeric field: {test_field} with sample value: {numeric_fields[0]['sample_value']}")
            
            gpa_tasks = db_manager.search_tasks_by_numeric_field(test_field, "greater_than", 7.0)
            print(f"✅ Found {len(gpa_tasks)} tasks with field {test_field} > 7.0")
            
            if gpa_tasks:
                print(f"\n📄 Sample results:")
                for i, task in enumerate(gpa_tasks[:3]):  # Show first 3
                    gid = task.get('gid', 'N/A')
                    field_value = None
                    if 'fieldDetails' in task:
                        for field in task['fieldDetails']:
                            if field.get('questionId') == test_field:
                                field_value = field.get('value')
                                break
                    print(f"  {i+1}. GID: {gid}, Field {test_field}: {field_value}")
            
            # Test 3: Try different thresholds
            print(f"\n🔍 Testing field {test_field} > 8.0 query...")
            gpa_tasks_8 = db_manager.search_tasks_by_numeric_field(test_field, "greater_than", 8.0)
            print(f"✅ Found {len(gpa_tasks_8)} tasks with field {test_field} > 8.0")
            
            print(f"\n🔍 Testing field {test_field} > 6.0 query...")
            gpa_tasks_6 = db_manager.search_tasks_by_numeric_field(test_field, "greater_than", 6.0)
            print(f"✅ Found {len(gpa_tasks_6)} tasks with field {test_field} > 6.0")
            
            # Test 4: Try range query
            print(f"\n🔍 Testing field {test_field} between 7.0 and 9.0...")
            gpa_tasks_range = db_manager.search_tasks_by_numeric_field(test_field, "greater_equal", 7.0)
            # Filter for upper bound manually since we don't have range operator in this method
            gpa_tasks_range_filtered = [t for t in gpa_tasks_range if 
                                      any(f.get('questionId') == test_field and 
                                          float(f.get('value', 0)) <= 9.0 
                                          for f in t.get('fieldDetails', []))]
            print(f"✅ Found {len(gpa_tasks_range_filtered)} tasks with field {test_field} between 7.0 and 9.0")
        else:
            print("❌ No numeric fields found in the data")
        
    except Exception as e:
        print(f"💥 Error during testing: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_gpa_query()

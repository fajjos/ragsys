#!/usr/bin/env python3
"""
Simple test to verify the exact matching issue
"""

import re
from database import db_manager

def test_exact_matching():
    """Test exact matching for Al-Quds University"""
    
    print("🔍 Testing Exact Matching for Al-Quds University")
    print("=" * 60)
    
    # Connect to database
    if not db_manager.connect():
        print("❌ Cannot connect to database")
        return
    
    # Test 1: Direct search for "Al-Quds University"
    print("\n1. Direct search for 'Al-Quds University':")
    query1 = {
        "fieldDetails": {
            "$elemMatch": {
                "value": "Al-Quds University"
            }
        }
    }
    
    results1 = db_manager.search_tasks(query1)
    print(f"   Found {len(results1)} results")
    
    if results1:
        task = results1[0]
        print(f"   GID: {task.get('gid')}")
        if 'fieldDetails' in task:
            for field in task['fieldDetails']:
                print(f"     {field.get('questionId')}: {field.get('value')}")
    
    # Test 2: Search with questionId "2"
    print("\n2. Search with questionId '2':")
    query2 = {
        "fieldDetails": {
            "$elemMatch": {
                "questionId": "2",
                "value": "Al-Quds University"
            }
        }
    }
    
    results2 = db_manager.search_tasks(query2)
    print(f"   Found {len(results2)} results")
    
    # Test 3: Test regex patterns
    print("\n3. Testing regex patterns:")
    
    test_value = "Al-Quds University"
    patterns = [
        r'Al\-Quds[\\s\-]*University',
        r'Al-Quds University',
        r'Al-Quds.*University',
        r'.*Al-Quds.*University.*',
        r'Al-Quds',
        r'University'
    ]
    
    for i, pattern in enumerate(patterns, 1):
        match = re.search(pattern, test_value, re.IGNORECASE)
        print(f"   Pattern {i}: {pattern}")
        print(f"   Match: {match is not None}")
        if match:
            print(f"   Matched: '{match.group()}'")
    
    # Test 4: MongoDB regex search
    print("\n4. MongoDB regex search:")
    
    # Simple pattern
    query3 = {
        "fieldDetails": {
            "$elemMatch": {
                "value": {"$regex": "Al-Quds University", "$options": "i"}
            }
        }
    }
    
    results3 = db_manager.search_tasks(query3)
    print(f"   Simple regex: Found {len(results3)} results")
    
    # Complex pattern
    query4 = {
        "fieldDetails": {
            "$elemMatch": {
                "value": {"$regex": "Al-Quds.*University", "$options": "i"}
            }
        }
    }
    
    results4 = db_manager.search_tasks(query4)
    print(f"   Complex regex: Found {len(results4)} results")
    
    # Test 5: Search with questionId and regex
    print("\n5. Search with questionId '2' and regex:")
    
    query5 = {
        "fieldDetails": {
            "$elemMatch": {
                "questionId": "2",
                "value": {"$regex": "Al-Quds.*University", "$options": "i"}
            }
        }
    }
    
    results5 = db_manager.search_tasks(query5)
    print(f"   Found {len(results5)} results")

if __name__ == "__main__":
    test_exact_matching()

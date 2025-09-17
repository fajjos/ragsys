#!/usr/bin/env python3
"""
Debug script to identify why the cross-collection query is not finding applicants
"""

import logging
from backend.rag_system import RAGSystem
from backend.database import db_manager

# Set up logging
logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def debug_field_matching():
    """Debug the field matching issue"""
    
    print("🔍 Debugging Field Matching Issue")
    print("=" * 60)
    
    # Initialize RAG system
    rag_system = RAGSystem()
    rag_system._initialize_system()
    
    if not rag_system.is_initialized:
        print("❌ Failed to initialize RAG system")
        return
    
    print("✅ RAG system initialized successfully")
    
    # Step 1: Check question mappings
    print("\n📋 Question Mappings:")
    print("-" * 40)
    for qid, qname in rag_system.question_id_to_name.items():
        print(f"  {qid}: {qname}")
    
    # Step 2: Find institution question IDs
    print("\n🏫 Institution Question IDs:")
    print("-" * 40)
    institution_qids = rag_system._find_institution_question_ids()
    print(f"Found institution QIDs: {institution_qids}")
    
    # Step 3: Check if "Al-Quds University" exists in the data
    print("\n🔍 Checking for 'Al-Quds University' in data:")
    print("-" * 40)
    
    # Search for the specific applicant
    search_query = {
        "fieldDetails": {
            "$elemMatch": {
                "value": "Al-Quds University"
            }
        }
    }
    
    results = db_manager.search_tasks(search_query)
    print(f"Found {len(results)} tasks with 'Al-Quds University'")
    
    if results:
        print("Sample result:")
        task = results[0]
        print(f"  GID: {task.get('gid')}")
        if 'fieldDetails' in task:
            for field in task['fieldDetails']:
                print(f"    {field.get('questionId')}: {field.get('value')}")
    
    # Step 4: Test the specific search queries that the system builds
    print("\n🧪 Testing Search Queries:")
    print("-" * 40)
    
    universities = ["Al-Quds University"]
    search_queries = []
    
    for university in universities:
        pattern = rag_system._make_relaxed_regex(university)
        print(f"University: {university}")
        print(f"Pattern: {pattern}")
        
        # Query using institution question IDs if available
        if institution_qids:
            query1 = {
                "fieldDetails": {
                    "$elemMatch": {
                        "questionId": {"$in": institution_qids},
                        "value": {"$regex": pattern, "$options": "i"}
                    }
                }
            }
            search_queries.append(query1)
            print(f"  Query 1: {query1}")
            
            # Test this query
            results1 = db_manager.search_tasks(query1)
            print(f"  Results 1: {len(results1)} found")
        
        # Also try exact match
        query2 = {
            "fieldDetails": {
                "$elemMatch": {
                    "questionId": {"$in": institution_qids},
                    "value": {"$regex": f"^{pattern}$", "$options": "i"}
                }
            }
        }
        search_queries.append(query2)
        print(f"  Query 2: {query2}")
        
        # Test this query
        results2 = db_manager.search_tasks(query2)
        print(f"  Results 2: {len(results2)} found")
        
        # Fallback: search in any fieldDetails value
        query3 = {
            "fieldDetails": {
                "$elemMatch": {
                    "value": {"$regex": pattern, "$options": "i"}
                }
            }
        }
        search_queries.append(query3)
        print(f"  Query 3: {query3}")
        
        # Test this query
        results3 = db_manager.search_tasks(query3)
        print(f"  Results 3: {len(results3)} found")
    
    # Step 5: Test the actual cross-collection query method
    print("\n🎯 Testing Cross-Collection Query Method:")
    print("-" * 40)
    
    # Test the specific method
    applicants = rag_system._find_applicants_by_universities(["Al-Quds University"])
    print(f"Found {len(applicants)} applicants using _find_applicants_by_universities")
    
    if applicants:
        print("Sample applicant:")
        applicant = applicants[0]
        print(f"  GID: {applicant.get('gid')}")
        if 'fieldDetails' in applicant:
            for field in applicant['fieldDetails']:
                print(f"    {field.get('questionId')}: {field.get('value')}")

def test_simple_search():
    """Test simple search to verify data exists"""
    
    print("\n" + "=" * 60)
    print("🔍 Simple Search Test")
    print("=" * 60)
    
    # Connect to database
    if not db_manager.connect():
        print("❌ Cannot connect to database")
        return
    
    # Get all tasks
    all_tasks = db_manager.get_all_tasks()
    print(f"Total tasks in database: {len(all_tasks)}")
    
    # Look for any task with "Al-Quds" or "University"
    al_quds_tasks = []
    university_tasks = []
    
    for task in all_tasks:
        if 'fieldDetails' in task:
            for field in task['fieldDetails']:
                value = str(field.get('value', '')).lower()
                if 'al-quds' in value:
                    al_quds_tasks.append(task)
                if 'university' in value:
                    university_tasks.append(task)
    
    print(f"Tasks with 'al-quds': {len(al_quds_tasks)}")
    print(f"Tasks with 'university': {len(university_tasks)}")
    
    if al_quds_tasks:
        print("Sample Al-Quds task:")
        task = al_quds_tasks[0]
        print(f"  GID: {task.get('gid')}")
        if 'fieldDetails' in task:
            for field in task['fieldDetails']:
                print(f"    {field.get('questionId')}: {field.get('value')}")

if __name__ == "__main__":
    try:
        debug_field_matching()
        test_simple_search()
        print("\n🎉 Debug completed!")
    except Exception as e:
        logger.error(f"Debug failed with error: {e}")
        print(f"❌ Debug failed: {e}")


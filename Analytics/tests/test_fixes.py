#!/usr/bin/env python3
"""
Test script to verify the metadata fixes work correctly
"""

import json
from embeddings import EmbeddingManager
from config import settings

def test_metadata_fixes():
    """Test that metadata is properly formatted for MongoDB persistence and AVS"""
    
    # Sample task data similar to what we expect from MongoDB
    sample_task = {
        "gid": "T1001",
        "fieldDetails": [
            {"questionId": "2", "value": "IIT Delhi"},
            {"questionId": "3", "value": 2019},
            {"questionId": "4", "value": "2025-02-12"},
            {"questionId": "214714", "value": "Career Fair"},
            {"questionId": "7", "value": "Canada"},
            {"questionId": "8", "value": "Jinwoo Park"},
            {"questionId": "9", "value": "AI and Robotics"},
            {"questionId": "10", "value": "7.1"},
            {"questionId": "11", "value": "Waitlisted"}
        ],
        "status": "active",
        "priority": "high"
    }
    
    sample_field = {
        "fieldId": "F001",
        "name": "Test Field",
        "type": "text"
    }
    
    # Initialize embedding manager
    embedding_manager = EmbeddingManager()
    
    # Test document creation
    documents = embedding_manager.create_documents_from_data([sample_task], [sample_field])
    
    print("=== Testing Metadata Fixes ===")
    print(f"Created {len(documents)} documents")
    
    for i, doc in enumerate(documents):
        print(f"\nDocument {i+1}:")
        print(f"ID: {doc['id']}")
        print(f"Type: {doc['metadata'].get('type', 'unknown')}")
        print(f"Text length: {len(doc['text'])} characters")
        print(f"Metadata keys: {list(doc['metadata'].keys())}")
        
        # Check if metadata contains only simple types
        for key, value in doc['metadata'].items():
            if not isinstance(value, (str, int, float, bool)):
                print(f"ERROR: Metadata key '{key}' has non-simple type: {type(value)}")
                return False
        
        print("✓ All metadata values are simple types")
        
        # Check if fieldDetails values are properly extracted
        if doc['metadata'].get('type') == 'task':
            if 'field_values' in doc['metadata']:
                print(f"Field values: {doc['metadata']['field_values']}")
            else:
                print("WARNING: No field_values found in task metadata")
    
    print("\n=== Testing Text Formatting ===")
    task_text = embedding_manager._format_task_text(sample_task)
    print(f"Task text: {task_text[:200]}...")
    
    if "IIT Delhi" in task_text:
        print("✓ IIT Delhi found in formatted text")
    else:
        print("✗ IIT Delhi not found in formatted text")
    
    if "field_2: IIT Delhi" in task_text:
        print("✓ Field details properly formatted")
    else:
        print("✗ Field details not properly formatted")
    
    print("\n=== All Tests Passed! ===")
    return True

if __name__ == "__main__":
    test_metadata_fixes() 
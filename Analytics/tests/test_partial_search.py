#!/usr/bin/env python3
"""
Test script to demonstrate the improved partial search functionality.
This script tests various partial institution searches to show how the system
now handles queries like "IIT" vs "IIT Delhi" much better.
"""

import requests
import json
import time

# Configuration
API_BASE_URL = "http://localhost:8000"
TEST_QUERIES = [
    "How many applicants are from IIT",
    "Show me students at IIT",
    "Count applicants from Delhi",
    "List students at MIT",
    "How many people are from University",
    "Show me candidates at College",
    "applicants from IIT",
    "students at University",
    "people from Delhi",
    "candidates at MIT"
]

def test_partial_search(query):
    """Test a single partial search query"""
    print(f"\n{'='*60}")
    print(f"Testing: {query}")
    print(f"{'='*60}")
    
    try:
        # Test the partial search debug endpoint
        response = requests.post(
            f"{API_BASE_URL}/debug/partial_search",
            json={"query": query},
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            
            # Display parsed intent
            print(f"✅ Parsed Intent:")
            intent = data.get("parsed_intent", {})
            print(f"   Mode: {intent.get('mode', 'N/A')}")
            print(f"   Value: {intent.get('value', 'N/A')}")
            print(f"   Field Name: {intent.get('field_name', 'N/A')}")
            print(f"   Field ID: {intent.get('field_id', 'N/A')}")
            
            # Display candidate QIDs
            candidate_qids = data.get("candidate_qids", [])
            print(f"✅ Candidate QIDs: {len(candidate_qids)} found")
            if candidate_qids:
                print(f"   Top QIDs: {candidate_qids[:3]}")
            
            # Display search strategy results
            search_strategies = data.get("search_strategies", {})
            if search_strategies:
                print(f"✅ Search Strategy Results:")
                for strategy_name, strategy_result in search_strategies.items():
                    if "error" in strategy_result:
                        print(f"   ❌ {strategy_name}: Error - {strategy_result['error']}")
                    else:
                        print(f"   ✅ {strategy_name}: {strategy_result['count']} results")
            
            # Display autocomplete results
            autocomplete_results = data.get("autocomplete_results", [])
            if isinstance(autocomplete_results, list):
                print(f"✅ Autocomplete: {len(autocomplete_results)} results")
            else:
                print(f"❌ Autocomplete: {autocomplete_results}")
            
            # Display vector search results
            vector_results = data.get("vector_results", [])
            if isinstance(vector_results, list):
                print(f"✅ Vector Search: {len(vector_results)} results")
            else:
                print(f"❌ Vector Search: {vector_results}")
                
        else:
            print(f"❌ API Error: {response.status_code}")
            print(f"   Response: {response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Request Error: {e}")
    except Exception as e:
        print(f"❌ Unexpected Error: {e}")

def test_regular_query(query):
    """Test a regular query through the main query endpoint"""
    print(f"\n{'='*60}")
    print(f"Testing Regular Query: {query}")
    print(f"{'='*60}")
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/query",
            json={"query": query, "use_rag": True},
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            
            if data.get("success"):
                print(f"✅ Query successful!")
                print(f"   Response: {data.get('response', 'N/A')[:200]}...")
                print(f"   Retrieved docs: {len(data.get('retrieved_docs', []))}")
            else:
                print(f"❌ Query failed: {data.get('error', 'Unknown error')}")
        else:
            print(f"❌ API Error: {response.status_code}")
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Request Error: {e}")
    except Exception as e:
        print(f"❌ Unexpected Error: {e}")

def main():
    """Main test function"""
    print("🚀 Testing Improved Partial Search Functionality")
    print("This script demonstrates how the system now handles partial institution searches better.")
    print("Make sure the API is running on http://localhost:8000")
    
    # Test if API is running
    try:
        health_response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        if health_response.status_code == 200:
            print("✅ API is running and healthy")
        else:
            print("❌ API is not healthy")
            return
    except requests.exceptions.RequestException:
        print("❌ Cannot connect to API. Please start the API first.")
        print("   Run: python api.py")
        return
    
    # Test partial searches
    print(f"\n🔍 Testing {len(TEST_QUERIES)} partial search queries...")
    for query in TEST_QUERIES:
        test_partial_search(query)
        time.sleep(1)  # Small delay between requests
    
    # Test a few regular queries to show the full flow
    print(f"\n🔍 Testing regular query flow...")
    regular_test_queries = [
        "How many applicants are from IIT",
        "Show me students at IIT",
        "Count applicants from Delhi"
    ]
    
    for query in regular_test_queries:
        test_regular_query(query)
        time.sleep(1)
    
    print(f"\n🎉 Testing completed!")
    print("The system should now handle partial institution searches much better.")
    print("Try queries like 'IIT' instead of 'IIT Delhi' in the Streamlit interface.")

if __name__ == "__main__":
    main()

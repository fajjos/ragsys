#!/usr/bin/env python3
"""
Simple test script to verify the improved search logic works without hardcoding.
This tests basic queries to ensure the system finds results.
"""

import requests
import json

# Configuration
API_BASE_URL = "http://localhost:8000"

def test_basic_search():
    """Test basic search functionality"""
    print("🚀 Testing Basic Search Functionality")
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
    
    # Test queries
    test_queries = [
        "How many applicants are from IIT",
        "Show me students at IIT", 
        "Count applicants from Delhi",
        "List students at MIT",
        "How many people are from University",
        "Show me candidates at College"
    ]
    
    for query in test_queries:
        print(f"\n{'='*60}")
        print(f"Testing: {query}")
        print(f"{'='*60}")
        
        try:
            # Test the main query endpoint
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
                print(f"   Response: {response.text}")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Request Error: {e}")
        except Exception as e:
            print(f"❌ Unexpected Error: {e}")
    
    print(f"\n🎉 Testing completed!")
    print("Check the results above to see if the improved search logic is working.")

if __name__ == "__main__":
    test_basic_search()

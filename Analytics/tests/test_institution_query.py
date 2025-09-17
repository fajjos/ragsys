#!/usr/bin/env python3
"""
Test script for institution queries in the RAG System
"""

import requests
import json
import time

# Configuration
API_BASE_URL = "http://localhost:8000"
TIMEOUT = 30

def test_institution_queries():
    """Test various institution-related queries"""
    print("🧪 Testing Institution Queries")
    print("=" * 50)
    
    # Test queries
    test_queries = [
        "How many applicants from IIT Delhi?",
        "How many applicants from IIT?",
        "How many applicants from Delhi?",
        "How many applicants from IIT Bombay?",
        "How many applicants from University of Delhi?",
        "How many applicants from IIT Kanpur?",
        "How many applicants from IIT Roorkee?",
        "How many applicants from IIT Madras?",
        "How many applicants from Delhi University?",
        "How many applicants from IIT Delhi in 2023?",
        "How many applicants from IIT in 2023?",
        "How many applicants from Delhi in 2023?"
    ]
    
    passed = 0
    total = len(test_queries)
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n📋 Test {i}/{total}: {query}")
        print("-" * 40)
        
        try:
            # Test the query
            response = requests.post(
                f"{API_BASE_URL}/query",
                json={"query": query, "use_rag": True},
                timeout=TIMEOUT
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    response_text = data.get("response", "")
                    print(f"✅ Query successful")
                    print(f"   Response: {response_text}")
                    
                    # Check if we got a meaningful response
                    if response_text and response_text != "No matching items found.":
                        if response_text.isdigit() or "No matching items found" not in response_text:
                            passed += 1
                            print(f"   ✅ Meaningful response")
                        else:
                            print(f"   ⚠️ Response might be empty or 'No matching items found'")
                    else:
                        print(f"   ❌ Empty response or 'No matching items found'")
                else:
                    print(f"❌ Query failed: {data.get('error', 'Unknown error')}")
            else:
                print(f"❌ HTTP Error: {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Request failed: {e}")
        except Exception as e:
            print(f"💥 Unexpected error: {e}")
        
        time.sleep(1)  # Small delay between tests
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 TEST SUMMARY")
    print(f"Passed: {passed}/{total}")
    print(f"Success Rate: {(passed/total)*100:.1f}%")
    
    if passed == total:
        print("🎉 All institution queries working correctly!")
    elif passed > total * 0.7:
        print("⚠️ Most institution queries working, some issues remain.")
    else:
        print("❌ Many institution queries failing. Check the system configuration.")
    
    print(f"\n🌐 API Documentation: {API_BASE_URL}/docs")
    print(f"🔗 Health Check: {API_BASE_URL}/health")

def test_debug_endpoint():
    """Test the debug endpoint with an institution query"""
    print("\n🔍 Testing Debug Endpoint")
    print("=" * 30)
    
    test_query = "How many applicants from IIT Delhi?"
    print(f"Debug query: {test_query}")
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/debug/parse_intent",
            json={"query": test_query},
            timeout=TIMEOUT
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Debug endpoint working")
            print(f"Parsed Intent: {json.dumps(data.get('parsed_intent', {}), indent=2)}")
            print(f"Candidate QIDs: {data.get('candidate_qids', [])}")
        else:
            print(f"❌ Debug endpoint failed: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Debug test failed: {e}")

if __name__ == "__main__":
    print("🚀 Starting Institution Query Tests...")
    print("Make sure the FastAPI backend is running on port 8000")
    print()
    
    # Test debug endpoint first
    test_debug_endpoint()
    
    # Test institution queries
    test_institution_queries()

#!/usr/bin/env python3
"""
Test script for the RAG System FastAPI backend
"""

import requests
import json
import time
from typing import Dict, Any

# Configuration
API_BASE_URL = "http://localhost:8000"
TIMEOUT = 10

def test_health_endpoint() -> bool:
    """Test the health endpoint"""
    print("🔍 Testing health endpoint...")
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=TIMEOUT)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health check passed: {data}")
            return True
        else:
            print(f"❌ Health check failed with status {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Health check failed: {e}")
        return False

def test_root_endpoint() -> bool:
    """Test the root endpoint"""
    print("🔍 Testing root endpoint...")
    try:
        response = requests.get(f"{API_BASE_URL}/", timeout=TIMEOUT)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Root endpoint working: {data}")
            return True
        else:
            print(f"❌ Root endpoint failed with status {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Root endpoint failed: {e}")
        return False

def test_stats_endpoint() -> bool:
    """Test the stats endpoint"""
    print("🔍 Testing stats endpoint...")
    try:
        response = requests.get(f"{API_BASE_URL}/stats", timeout=TIMEOUT)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Stats endpoint working")
            print(f"   - System initialized: {data.get('system_initialized', 'Unknown')}")
            print(f"   - Database: {'Available' if data.get('database') else 'Not available'}")
            print(f"   - Vector DB: {'Available' if data.get('vector_database') else 'Not available'}")
            print(f"   - LLM: {'Available' if data.get('llm') else 'Not available'}")
            return True
        else:
            print(f"❌ Stats endpoint failed with status {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Stats endpoint failed: {e}")
        return False

def test_query_endpoint() -> bool:
    """Test the query endpoint"""
    print("🔍 Testing query endpoint...")
    
    # Test data
    test_queries = [
        {"query": "How many tasks are there?", "use_rag": True},
        {"query": "What is the system status?", "use_rag": False}
    ]
    
    for i, test_query in enumerate(test_queries, 1):
        print(f"   Testing query {i}: {test_query['query']}")
        try:
            response = requests.post(
                f"{API_BASE_URL}/query",
                json=test_query,
                timeout=TIMEOUT
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    print(f"   ✅ Query {i} successful")
                    print(f"      Response: {data.get('response', 'No response')[:100]}...")
                else:
                    print(f"   ⚠️ Query {i} failed: {data.get('error', 'Unknown error')}")
            else:
                print(f"   ❌ Query {i} failed with status {response.status_code}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"   ❌ Query {i} failed: {e}")
            return False
    
    return True

def test_search_endpoint() -> bool:
    """Test the search endpoint"""
    print("🔍 Testing search endpoint...")
    
    # Test with a sample GID (this might not exist in your database)
    test_gid = "test123"
    print(f"   Testing search for GID: {test_gid}")
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/search",
            json={"gid": test_gid},
            timeout=TIMEOUT
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("success"):
                print(f"   ✅ Search successful for GID: {test_gid}")
            else:
                print(f"   ⚠️ Search failed (expected for test GID): {data.get('error', 'Unknown error')}")
            return True
        else:
            print(f"   ❌ Search failed with status {response.status_code}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Search failed: {e}")
        return False

def test_commands_endpoint() -> bool:
    """Test the commands endpoint"""
    print("🔍 Testing commands endpoint...")
    try:
        response = requests.get(f"{API_BASE_URL}/commands", timeout=TIMEOUT)
        if response.status_code == 200:
            commands = response.json()
            print(f"✅ Commands endpoint working - {len(commands)} commands available")
            for cmd in commands[:3]:  # Show first 3 commands
                print(f"   - {cmd}")
            if len(commands) > 3:
                print(f"   ... and {len(commands) - 3} more")
            return True
        else:
            print(f"❌ Commands endpoint failed with status {response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Commands endpoint failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 RAG System API Test Suite")
    print("=" * 50)
    
    # Check if API is accessible
    print(f"🔗 Testing API at: {API_BASE_URL}")
    print()
    
    tests = [
        ("Health Check", test_health_endpoint),
        ("Root Endpoint", test_root_endpoint),
        ("Stats Endpoint", test_stats_endpoint),
        ("Query Endpoint", test_query_endpoint),
        ("Search Endpoint", test_search_endpoint),
        ("Commands Endpoint", test_commands_endpoint)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n📋 {test_name}")
        print("-" * 30)
        
        try:
            if test_func():
                passed += 1
                print(f"✅ {test_name} PASSED")
            else:
                print(f"❌ {test_name} FAILED")
        except Exception as e:
            print(f"💥 {test_name} ERROR: {e}")
        
        time.sleep(0.5)  # Small delay between tests
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 TEST SUMMARY")
    print(f"Passed: {passed}/{total}")
    print(f"Success Rate: {(passed/total)*100:.1f}%")
    
    if passed == total:
        print("🎉 All tests passed! The API is working correctly.")
    elif passed > total * 0.5:
        print("⚠️ Some tests failed, but the API is mostly functional.")
    else:
        print("❌ Many tests failed. Please check the API configuration.")
    
    print(f"\n🌐 API Documentation: {API_BASE_URL}/docs")
    print(f"🔗 Health Check: {API_BASE_URL}/health")

if __name__ == "__main__":
    main()

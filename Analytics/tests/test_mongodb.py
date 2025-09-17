#!/usr/bin/env python3
"""
Test script to check MongoDB connectivity
"""

from database import db_manager
from config import settings

def test_mongodb_connection():
    """Test MongoDB connection"""
    
    print("=== Testing MongoDB Connection ===")
    print(f"MongoDB URI: {settings.MONGODB_URI}")
    print(f"Database: {settings.DATABASE_NAME}")
    print(f"Task Collection: {settings.TASK_COLLECTION}")
    print(f"Fields Collection: {settings.FIELDS_COLLECTION}")
    
    # Try to connect
    print("\nAttempting to connect to MongoDB...")
    success = db_manager.connect()
    
    if success:
        print("✅ Successfully connected to MongoDB")
        
        # Try to get some data
        print("\nTesting data retrieval...")
        tasks = db_manager.get_all_tasks()
        fields = db_manager.get_all_fields()
        
        print(f"Retrieved {len(tasks)} tasks and {len(fields)} fields")
        
        if tasks:
            print("Sample task keys:", list(tasks[0].keys()))
            if "fieldDetails" in tasks[0]:
                print("Sample fieldDetails:", tasks[0]["fieldDetails"][:2])
        
        # Get database stats
        stats = db_manager.get_database_stats()
        print(f"Database stats: {stats}")
        
        # Disconnect
        db_manager.disconnect()
        print("✅ MongoDB connection test completed successfully")
        return True
    else:
        print("❌ Failed to connect to MongoDB")
        print("This could be due to:")
        print("1. Network connectivity issues")
        print("2. Invalid connection string")
        print("3. MongoDB Atlas cluster being down")
        print("4. Firewall blocking the connection")
        return False

if __name__ == "__main__":
    test_mongodb_connection() 
#!/usr/bin/env python3
"""
Test script to verify UniversityRanking embeddings functionality.
This script will:
1. Test the connection to MongoDB
2. Check if UniversityRanking collection exists and has documents
3. Test embedding generation and search functionality
"""

import logging
from typing import List, Dict, Any
from database import db_manager
from embeddings import embedding_manager
from config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_university_ranking_connection():
    """Test connection to MongoDB and UniversityRanking collection."""
    try:
        if not db_manager.connect():
            logger.error("Failed to connect to MongoDB")
            return False

        # Check if UniversityRanking collection exists and has documents
        university_rankings = db_manager.get_all_university_rankings()
        logger.info(f"Found {len(university_rankings)} UniversityRanking documents")
        
        if university_rankings:
            # Show a sample document structure
            sample = university_rankings[0]
            logger.info(f"Sample UniversityRanking document keys: {list(sample.keys())}")
            logger.info(f"Sample document: {sample}")
        
        return True
    except Exception as e:
        logger.error(f"Error testing UniversityRanking connection: {e}")
        return False


def test_university_ranking_embeddings():
    """Test embedding generation for UniversityRanking documents."""
    try:
        # Get UniversityRanking documents
        university_rankings = db_manager.get_all_university_rankings()
        
        if not university_rankings:
            logger.warning("No UniversityRanking documents to test")
            return True

        # Create documents for embedding generation
        documents = embedding_manager.create_documents_from_data(
            tasks=[],
            fields=[],
            university_rankings=university_rankings
        )

        logger.info(f"Created {len(documents)} documents for embedding generation")

        # Test embedding generation (without storing)
        if documents:
            sample_doc = documents[0]
            logger.info(f"Sample document text: {sample_doc['text'][:200]}...")
            logger.info(f"Sample document metadata: {sample_doc['metadata']}")

        return True
    except Exception as e:
        logger.error(f"Error testing UniversityRanking embeddings: {e}")
        return False


def test_university_ranking_search():
    """Test search functionality for UniversityRanking documents."""
    try:
        # Test search with a sample query
        test_queries = [
            "university ranking",
            "top universities",
            "academic excellence",
            "research university"
        ]

        for query in test_queries:
            logger.info(f"Testing search with query: '{query}'")
            results = embedding_manager.search_similar(query, n_results=3)
            
            logger.info(f"Found {len(results)} results for query '{query}'")
            for i, result in enumerate(results):
                doc_type = result.get("metadata", {}).get("type", "unknown")
                logger.info(f"  Result {i+1}: Type={doc_type}, Distance={result.get('distance', 'N/A')}")
                logger.info(f"    Text: {result.get('document', '')[:100]}...")

        return True
    except Exception as e:
        logger.error(f"Error testing UniversityRanking search: {e}")
        return False


def test_university_ranking_stats():
    """Test statistics for UniversityRanking embeddings."""
    try:
        stats = embedding_manager.get_collection_stats()
        logger.info("Embedding statistics:")
        for key, value in stats.items():
            logger.info(f"  {key}: {value}")
        
        return True
    except Exception as e:
        logger.error(f"Error testing UniversityRanking stats: {e}")
        return False


def main():
    """Main function to run all tests."""
    logger.info("Starting UniversityRanking embedding tests...")
    
    tests = [
        ("Connection Test", test_university_ranking_connection),
        ("Embedding Generation Test", test_university_ranking_embeddings),
        ("Search Test", test_university_ranking_search),
        ("Statistics Test", test_university_ranking_stats),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        logger.info(f"\n{'='*50}")
        logger.info(f"Running {test_name}...")
        try:
            if test_func():
                logger.info(f"✓ {test_name} PASSED")
                passed += 1
            else:
                logger.error(f"✗ {test_name} FAILED")
        except Exception as e:
            logger.error(f"✗ {test_name} FAILED with exception: {e}")
    
    logger.info(f"\n{'='*50}")
    logger.info(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("All tests passed! UniversityRanking embeddings are working correctly.")
    else:
        logger.error("Some tests failed. Please check the logs above.")
        exit(1)
    
    # Disconnect from MongoDB
    db_manager.disconnect()


if __name__ == "__main__":
    main()


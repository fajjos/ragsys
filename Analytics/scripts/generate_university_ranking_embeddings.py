#!/usr/bin/env python3
"""
Script to generate embeddings for UniversityRanking collection in MongoDB.
This script will:
1. Connect to MongoDB
2. Retrieve all UniversityRanking documents
3. Generate embeddings for each document
4. Store the embeddings back in MongoDB
"""

import logging
from typing import List, Dict, Any
from backend.database import db_manager
from backend.embeddings import embedding_manager
from backend.config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def generate_university_ranking_embeddings():
    """Generate embeddings for all UniversityRanking documents."""
    try:
        # Connect to MongoDB
        if not db_manager.connect():
            logger.error("Failed to connect to MongoDB")
            return False

        # Get all UniversityRanking documents
        logger.info("Retrieving UniversityRanking documents from MongoDB...")
        university_rankings = db_manager.get_all_university_rankings()
        
        if not university_rankings:
            logger.warning("No UniversityRanking documents found in the database")
            return True

        logger.info(f"Found {len(university_rankings)} UniversityRanking documents")

        # Create documents for embedding generation
        documents = embedding_manager.create_documents_from_data(
            tasks=[],  # Empty list since we're only processing university rankings
            fields=[],  # Empty list since we're only processing university rankings
            university_rankings=university_rankings
        )

        if not documents:
            logger.warning("No documents created for embedding generation")
            return True

        logger.info(f"Created {len(documents)} documents for embedding generation")

        # Generate and store embeddings
        logger.info("Generating and storing embeddings...")
        success = embedding_manager.add_documents(documents)

        if success:
            logger.info("Successfully generated and stored UniversityRanking embeddings")
            
            # Get statistics
            stats = embedding_manager.get_collection_stats()
            logger.info(f"Embedding statistics: {stats}")
        else:
            logger.error("Failed to generate and store UniversityRanking embeddings")

        return success

    except Exception as e:
        logger.error(f"Error generating UniversityRanking embeddings: {e}")
        return False
    finally:
        # Disconnect from MongoDB
        db_manager.disconnect()


def main():
    """Main function to run the embedding generation."""
    logger.info("Starting UniversityRanking embedding generation...")
    
    success = generate_university_ranking_embeddings()
    
    if success:
        logger.info("UniversityRanking embedding generation completed successfully")
    else:
        logger.error("UniversityRanking embedding generation failed")
        exit(1)


if __name__ == "__main__":
    main()


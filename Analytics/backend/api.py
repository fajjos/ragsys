from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import uvicorn
import logging
import os, sys

# Support running both as a module (uvicorn backend.api:app) and as a script (python backend/api.py)
try:
    from .rag_system import rag_system  # type: ignore
    from .config import settings as _settings  # type: ignore
    _ABS_IMPORT = False
except Exception:
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from backend.rag_system import rag_system  # type: ignore
    from backend.config import settings as _settings  # type: ignore
    _ABS_IMPORT = True

# Configure logging via settings (default WARNING to reduce terminal noise)
numeric_level = getattr(logging, str(_settings.LOG_LEVEL).upper(), logging.WARNING)
logging.basicConfig(level=numeric_level)
logger = logging.getLogger(__name__)
logger.setLevel(numeric_level)

# Initialize FastAPI app
app = FastAPI(
    title="RAG System API",
    description="API for RAG (Retrieval-Augmented Generation) system with MongoDB and LLM integration",
    version="1.0.0"
)

# Add CORS middleware for Streamlit frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict this to your Streamlit app URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models for request/response
class QueryRequest(BaseModel):
    query: str
    use_rag: bool = True

class SearchRequest(BaseModel):
    gid: str

class SystemStatsResponse(BaseModel):
    database: Dict[str, Any]
    vector_database: Dict[str, Any]
    llm: Dict[str, Any]
    system_initialized: bool

class QueryResponse(BaseModel):
    success: bool
    response: Optional[str] = None
    retrieved_docs: Optional[List[Dict[str, Any]]] = None
    query: str
    error: Optional[str] = None

class SearchResponse(BaseModel):
    success: bool
    task: Optional[Dict[str, Any]] = None
    gid: str
    error: Optional[str] = None

class ReloadResponse(BaseModel):
    success: bool
    message: str
    error: Optional[str] = None

@app.on_event("startup")
async def startup_event():
    """Initialize the RAG system on startup"""
    try:
        logger.info("Starting RAG System API...")
        rag_system._initialize_system()
        logger.info("RAG System initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize RAG System: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    try:
        rag_system.cleanup()
        logger.info("RAG System cleanup completed")
    except Exception as e:
        logger.error(f"Error during cleanup: {e}")

@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint"""
    return {
        "message": "RAG System API is running",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.get("/health", response_model=Dict[str, Any])
async def health_check():
    """Health check endpoint"""
    try:
        stats = rag_system.get_system_stats()
        return {
            "status": "healthy",
            "system_initialized": stats.get("system_initialized", False),
            "database_connected": rag_system.db_connected,
            "llm_connected": rag_system.llm_connected
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/query", response_model=QueryResponse)
async def process_query(request: QueryRequest):
    """Process a user query using the RAG system"""
    try:
        logger.info(f"Processing query: {request.query}")
        
        # Process the query through the RAG system
        result = rag_system.query(request.query, use_rag=request.use_rag)
        
        return QueryResponse(**result)
        
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/search", response_model=SearchResponse)
async def search_by_gid(request: SearchRequest):
    """Search for a specific task by GID"""
    try:
        logger.info(f"Searching for GID: {request.gid}")
        
        result = rag_system.search_by_gid(request.gid)
        
        return SearchResponse(**result)
        
    except Exception as e:
        logger.error(f"Error searching by GID: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats", response_model=SystemStatsResponse)
async def get_system_stats():
    """Get comprehensive system statistics"""
    try:
        stats = rag_system.get_system_stats()
        return SystemStatsResponse(**stats)
        
    except Exception as e:
        logger.error(f"Error getting system stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/reload", response_model=ReloadResponse)
async def reload_data(background_tasks: BackgroundTasks):
    """Reload and reindex data from the database"""
    try:
        logger.info("Starting data reload and reindexing...")
        
        # Run the reload in background to avoid blocking
        background_tasks.add_task(rag_system.load_and_index_data)
        
        return ReloadResponse(
            success=True,
            message="Data reload started in background. Check /stats endpoint for progress."
        )
        
    except Exception as e:
        logger.error(f"Error starting data reload: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/commands", response_model=List[str])
async def get_available_commands():
    """Get list of available commands"""
    try:
        return rag_system.get_available_commands()
    except Exception as e:
        logger.error(f"Error getting commands: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/debug/parse_intent")
async def debug_parse_intent(request: QueryRequest):
    """Debug endpoint to see how the system parses a query"""
    try:
        logger.info(f"Debug parsing query: {request.query}")
        
        # Get the parsed intent
        intent = rag_system._parse_structured_intent(request.query)
        
        # Get candidate QIDs
        candidate_qids = rag_system._candidate_qids_from_query(request.query)
        
        # Get question mappings for debugging
        question_mappings = {
            "id_to_name": rag_system.question_id_to_name,
            "name_to_id": rag_system.question_name_to_id
        }
        
        # Get sample data to understand the structure
        sample_data = {}
        try:
            # Get a few sample tasks to understand the data structure
            if _ABS_IMPORT:
                from backend.database import db_manager  # type: ignore
            else:
                from .database import db_manager  # type: ignore
            sample_tasks = db_manager.get_all_tasks()
            if sample_tasks:
                sample_task = sample_tasks[0]  # First task
                sample_data = {
                    "sample_task_keys": list(sample_task.keys()),
                    "sample_field_details": sample_task.get("fieldDetails", [])[:3] if sample_task.get("fieldDetails") else [],
                    "total_tasks": len(sample_tasks)
                }
        except Exception as e:
            sample_data = {"error": str(e)}
        
        return {
            "query": request.query,
            "parsed_intent": intent,
            "candidate_qids": candidate_qids,
            "question_mappings": question_mappings,
            "sample_data": sample_data,
            "system_initialized": rag_system.is_initialized,
            "db_connected": rag_system.db_connected,
            "llm_connected": rag_system.llm_connected
        }
        
    except Exception as e:
        logger.error(f"Error in debug endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/debug/partial_search")
async def debug_partial_search(request: QueryRequest):
    """Debug endpoint to test partial search functionality for institutions"""
    try:
        logger.info(f"Testing partial search for query: {request.query}")
        
        # Test the enhanced search strategies
        intent = rag_system._parse_structured_intent(request.query)
        candidate_qids = rag_system._candidate_qids_from_query(request.query)
        
        # Test the search strategies directly
        search_results = {}
        if intent.get("value"):
            val = str(intent["value"])
            
            # Test different search strategies
            search_strategies = [
                {"name": "Exact Match", "query": {"fieldDetails": {"$elemMatch": {"value": val}}}},
                {"name": "Case-insensitive Regex", "query": {"fieldDetails": {"$elemMatch": {"value": {"$regex": val, "$options": "i"}}}}},
                {"name": "Contains Match", "query": {"fieldDetails": {"$elemMatch": {"value": {"$regex": f".*{val}.*", "$options": "i"}}}}},
                {"name": "Word Boundary Match", "query": {"fieldDetails": {"$elemMatch": {"value": {"$regex": f"\\b{val}[A-Za-z0-9\\s&/\\-]*", "$options": "i"}}}}},
                {"name": "Institution Field Search", "query": {"fieldDetails": {"$elemMatch": {"questionName": {"$regex": "institution|university|college|school|academy", "$options": "i"}}}}},
                {"name": "Location Field Search", "query": {"fieldDetails": {"$elemMatch": {"questionName": {"$regex": "location|city|state|country|address|place", "$options": "i"}}}}},
            ]
            
            # Execute each strategy
            for strategy in search_strategies:
                try:
                    if _ABS_IMPORT:
                        from backend.database import db_manager  # type: ignore
                    else:
                        from .database import db_manager  # type: ignore
                    results = db_manager.search_tasks(strategy["query"])
                    search_results[strategy["name"]] = {
                        "count": len(results),
                        "sample_results": results[:3] if results else []
                    }
                except Exception as e:
                    search_results[strategy["name"]] = {"error": str(e)}
        
        # Test autocomplete
        autocomplete_results = []
        try:
            if _ABS_IMPORT:
                from backend.database import db_manager  # type: ignore
            else:
                from .database import db_manager  # type: ignore
            autocomplete_results = db_manager.autocomplete_tasks(request.query, limit=5)
        except Exception as e:
            autocomplete_results = {"error": str(e)}
        
        # Test vector search
        vector_results = []
        try:
            if _ABS_IMPORT:
                from backend.embeddings import embedding_manager  # type: ignore
            else:
                from .embeddings import embedding_manager  # type: ignore
            vector_results = embedding_manager.search_similar(request.query, n_results=5)
        except Exception as e:
            vector_results = {"error": str(e)}
        
        return {
            "query": request.query,
            "parsed_intent": intent,
            "candidate_qids": candidate_qids,
            "search_strategies": search_results,
            "autocomplete_results": autocomplete_results,
            "vector_results": vector_results,
            "system_initialized": rag_system.is_initialized,
            "db_connected": rag_system.db_connected,
            "llm_connected": rag_system.llm_connected
        }
        
    except Exception as e:
        logger.error(f"Error in partial search debug endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    # If run directly, ensure uvicorn sees the right app path
    uvicorn.run("backend.api:app", host="0.0.0.0", port=8000, reload=True, log_level="info")

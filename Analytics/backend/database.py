from typing import List, Dict, Any, Optional
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError, PyMongoError
from bson import ObjectId
import logging
from .config import settings
import re

logger = logging.getLogger(__name__)

class MongoDBManager:
    def __init__(self):
        self.client: Optional[MongoClient] = None
        self.db = None
        self.task_collection = None
        self.fields_collection = None
        self.university_ranking_collection = None
        self._vector_indexes_ensured = False
        self._text_indexes_ensured = False
        
    def connect(self) -> bool:
        """Establish connection to MongoDB"""
        try:
            self.client = MongoClient(
                settings.MONGODB_URI,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=10000
            )
            
            # Test the connection
            self.client.admin.command('ping')
            
            self.db = self.client[settings.DATABASE_NAME]
            self.task_collection = self.db[settings.TASK_COLLECTION]
            self.fields_collection = self.db[settings.FIELDS_COLLECTION]
            self.university_ranking_collection = self.db[settings.UNIVERSITY_RANKING_COLLECTION]
            
            logger.info("Successfully connected to MongoDB")
            return True
            
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error connecting to MongoDB: {e}")
            return False
    
    def disconnect(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed")
    
    def get_all_tasks(self) -> List[Dict[str, Any]]:
        """Retrieve all tasks from the database, including _id for precise updates"""
        try:
            tasks = list(self.task_collection.find({}, {}))
            logger.info(f"Retrieved {len(tasks)} tasks from database")
            return tasks
        except Exception as e:
            logger.error(f"Error retrieving tasks: {e}")
            return []
    
    def get_all_fields(self) -> List[Dict[str, Any]]:
        """Retrieve all project fields from the database, including _id for precise updates"""
        try:
            fields = list(self.fields_collection.find({}, {}))
            logger.info(f"Retrieved {len(fields)} fields from database")
            return fields
        except Exception as e:
            logger.error(f"Error retrieving fields: {e}")
            return []
    
    def get_all_university_rankings(self) -> List[Dict[str, Any]]:
        """Retrieve all university ranking documents from the database, including _id for precise updates"""
        try:
            rankings = list(self.university_ranking_collection.find({}, {}))
            logger.info(f"Retrieved {len(rankings)} university ranking documents from database")
            return rankings
        except Exception as e:
            logger.error(f"Error retrieving university rankings: {e}")
            return []

    def get_university_ranking_sample(self) -> Dict[str, Any]:
        """Retrieve one sample ranking document (for schema introspection)."""
        try:
            doc = self.university_ranking_collection.find_one({}, {})
            return doc or {}
        except Exception as e:
            logger.error(f"Error retrieving university ranking sample: {e}")
            return {}

    def search_university_rankings(self, match_query: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Search UniversityRanking with a provided MongoDB match query (dict)."""
        try:
            cursor = self.university_ranking_collection.find(match_query, {'_id': 0})
            return list(cursor)
        except Exception as e:
            logger.error(f"Error searching university rankings: {e}")
            return []

    def aggregate_university_rankings(self, pipeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Run an aggregation pipeline on UniversityRanking (LLM-planned)."""
        try:
            results = list(self.university_ranking_collection.aggregate(pipeline))
            # strip _id if present
            for r in results:
                if isinstance(r, dict) and "_id" in r:
                    r.pop("_id", None)
            return results
        except Exception as e:
            logger.error(f"Error aggregating university rankings: {e}")
            return []

    def find_one_university_ranking(self, match_query: Dict[str, Any]) -> Dict[str, Any]:
        try:
            doc = self.university_ranking_collection.find_one(match_query, {})
            if not doc:
                return {}
            doc.pop("_id", None)
            return doc
        except Exception as e:
            logger.error(f"Error find_one university ranking: {e}")
            return {}
    
    def get_task_by_gid(self, gid: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific task by GID"""
        try:
            task = self.task_collection.find_one({"gid": gid}, {'_id': 0})
            return task
        except Exception as e:
            logger.error(f"Error retrieving task with GID {gid}: {e}")
            return None
    
    def search_tasks(self, query: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Search tasks based on query criteria"""
        try:
            tasks = list(self.task_collection.find(query, {'_id': 0}))
            return tasks
        except Exception as e:
            logger.error(f"Error searching tasks: {e}")
            return []

    def get_task_sample(self) -> Dict[str, Any]:
        """Retrieve one sample task document (for schema introspection)."""
        try:
            doc = self.task_collection.find_one({}, {})
            return doc or {}
        except Exception as e:
            logger.error(f"Error retrieving task sample: {e}")
            return {}

    def search_tasks_advanced(self, query: Dict[str, Any], sort_by: str = None, limit: int = None) -> List[Dict[str, Any]]:
        """Advanced search with sorting and limiting capabilities"""
        try:
            # Build the find operation
            find_op = self.task_collection.find(query, {'_id': 0})
            
            # Apply sorting if specified
            if sort_by:
                # Try to determine sort direction and field
                if sort_by.startswith('-'):
                    sort_field = sort_by[1:]
                    sort_direction = -1
                else:
                    sort_field = sort_by
                    sort_direction = 1
                
                # Map common sort fields to actual database fields
                sort_mapping = {
                    'numeric_score': 'fieldDetails.value',  # Will need special handling
                    'score': 'fieldDetails.value',  # Will need special handling
                    'date': 'createdAt',
                    'name': 'name',
                    'title': 'title',
                    'institution': 'institution'
                }
                
                if sort_field in sort_mapping:
                    find_op = find_op.sort(sort_mapping[sort_field], sort_direction)
            
            # Apply limit if specified
            if limit:
                find_op = find_op.limit(limit)
            
            tasks = list(find_op)
            return tasks
        except Exception as e:
            logger.error(f"Error in advanced search: {e}")
            return []

    def search_tasks_by_date_range(self, start_date: str, end_date: str, date_field: str = None) -> List[Dict[str, Any]]:
        """Search tasks within a date range"""
        try:
            # If no specific date field is provided, try to find one
            if not date_field:
                # Look for common date fields in the data
                sample_task = self.task_collection.find_one({}, {'_id': 0})
                if sample_task and 'fieldDetails' in sample_task:
                    for field in sample_task['fieldDetails']:
                        if isinstance(field, dict) and 'questionName' in field:
                            field_name = field['questionName'].lower()
                            if any(date_term in field_name for date_term in ['date', 'when', 'applied', 'submitted', 'created', 'registered']):
                                date_field = field['questionId']
                                break
            
            if date_field:
                # Search in fieldDetails
                query = {
                    "fieldDetails": {
                        "$elemMatch": {
                            "questionId": date_field,
                            "value": {
                                "$gte": start_date,
                                "$lte": end_date
                            }
                        }
                    }
                }
            else:
                # Fallback to searching in main document fields
                query = {
                    "$or": [
                        {"createdAt": {"$gte": start_date, "$lte": end_date}},
                        {"updatedAt": {"$gte": start_date, "$lte": end_date}},
                        {"appliedDate": {"$gte": start_date, "$lte": end_date}},
                        {"submittedDate": {"$gte": start_date, "$lte": end_date}}
                    ]
                }
            
            tasks = list(self.task_collection.find(query, {'_id': 0}))
            return tasks
        except Exception as e:
            logger.error(f"Error searching tasks by date range: {e}")
            return []

    def search_tasks_by_numeric_field(self, field_id: str, comparison: str, value: float) -> List[Dict[str, Any]]:
        """Search tasks by numeric field with comparison operators"""
        try:
            # For numeric comparisons, we need to handle string values in the database
            # MongoDB can't compare strings with numbers directly, so we use aggregation pipeline
            
            pipeline = [
                {
                    "$match": {
                        "fieldDetails": {
                            "$elemMatch": {"questionId": field_id}
                        }
                    }
                },
                {
                    "$addFields": {
                        "numeric_value": {
                            "$toDouble": {
                                "$arrayElemAt": [
                                    {
                                        "$map": {
                                            "input": {
                                                "$filter": {
                                                    "input": "$fieldDetails",
                                                    "cond": {"$eq": ["$$this.questionId", field_id]}
                                                }
                                            },
                                            "as": "field",
                                            "in": "$$field.value"
                                        }
                                    },
                                    0
                                ]
                            }
                        }
                    }
                }
            ]
            
            # Add the comparison filter
            if comparison == 'greater_than':
                pipeline.append({"$match": {"numeric_value": {"$gt": value}}})
            elif comparison == 'less_than':
                pipeline.append({"$match": {"numeric_value": {"$lt": value}}})
            elif comparison == 'greater_equal':
                pipeline.append({"$match": {"numeric_value": {"$gte": value}}})
            elif comparison == 'less_equal':
                pipeline.append({"$match": {"numeric_value": {"$lte": value}}})
            elif comparison == 'equals':
                pipeline.append({"$match": {"numeric_value": value}})
            else:
                # Default to greater than
                pipeline.append({"$match": {"numeric_value": {"$gt": value}}})
            
            # Remove the temporary field
            pipeline.append({"$unset": "numeric_value"})
            
            logger.info(f"Executing numeric field aggregation pipeline: {pipeline}")
            tasks = list(self.task_collection.aggregate(pipeline))
            logger.info(f"Found {len(tasks)} tasks with numeric field {field_id} {comparison} {value}")
            return tasks
            
        except Exception as e:
            logger.error(f"Error searching tasks by numeric field: {e}")
            return []

    def search_tasks_by_text_field(self, field_id: str, search_text: str, exact_match: bool = False) -> List[Dict[str, Any]]:
        """Search tasks by text field with flexible matching"""
        try:
            if exact_match:
                # Exact match
                value_condition = search_text
            else:
                # Case-insensitive regex match
                value_condition = {"$regex": f".*{re.escape(search_text)}.*", "$options": "i"}
            
            query = {
                "fieldDetails": {
                    "$elemMatch": {
                        "questionId": field_id,
                        "value": value_condition
                    }
                }
            }
            
            tasks = list(self.task_collection.find(query, {'_id': 0}))
            return tasks
        except Exception as e:
            logger.error(f"Error searching tasks by text field: {e}")
            return []

    def get_field_statistics(self, field_id: str) -> Dict[str, Any]:
        """Get statistics for a specific field"""
        try:
            pipeline = [
                {
                    "$match": {
                        "fieldDetails": {
                            "$elemMatch": {"questionId": field_id}
                        }
                    }
                },
                {
                    "$unwind": "$fieldDetails"
                },
                {
                    "$match": {
                        "fieldDetails.questionId": field_id
                    }
                },
                {
                    "$group": {
                        "_id": None,
                        "count": {"$sum": 1},
                        "values": {"$push": "$fieldDetails.value"},
                        "min_value": {"$min": "$fieldDetails.value"},
                        "max_value": {"$max": "$fieldDetails.value"}
                    }
                }
            ]
            
            result = list(self.task_collection.aggregate(pipeline))
            if result:
                stats = result[0]
                # Try to convert values to numeric for better statistics
                numeric_values = []
                for val in stats['values']:
                    try:
                        if isinstance(val, str):
                            # Try to extract numeric value from string
                            num_match = re.search(r'(\d+(?:\.\d+)?)', val)
                            if num_match:
                                numeric_values.append(float(num_match.group(1)))
                        else:
                            numeric_values.append(float(val))
                    except (ValueError, TypeError):
                        continue
                
                if numeric_values:
                    stats['numeric_count'] = len(numeric_values)
                    stats['numeric_min'] = min(numeric_values)
                    stats['numeric_max'] = max(numeric_values)
                    stats['numeric_avg'] = sum(numeric_values) / len(numeric_values)
                
                return stats
            else:
                return {"count": 0, "values": [], "min_value": None, "max_value": None}
                
        except Exception as e:
            logger.error(f"Error getting field statistics: {e}")
            return {"count": 0, "values": [], "min_value": None, "max_value": None}

    # ===== Atlas Search Autocomplete =====
    def autocomplete_tasks(self, query_text: str, limit: int = 10, paths: Optional[List[str]] = None, index_name: str = "default") -> List[Dict[str, Any]]:
        """Use Atlas Search autocomplete on Task1.
        Assumes an Atlas Search index exists on Task1 named `index_name` with autocomplete mapping on the specified paths.
        """
        try:
            # Enhanced search paths for better institution matching
            search_paths = paths or [
                "embedding_text", "name", "title", 
                "institution", "university", "college", "school", "academy",
                "location", "city", "state", "country", "address", "place"
            ]
            
            # Adjust fuzzy matching based on query characteristics
            query_lower = query_text.lower()
            
            # For short queries (likely partial searches), use more aggressive fuzzy matching
            if len(query_text.strip()) <= 10:
                fuzzy_config = {"maxEdits": 2, "prefixLength": 1}
                logger.info("Detected short query, using aggressive fuzzy matching")
            # For queries with specific patterns (like "from X", "at X"), use enhanced fuzzy matching
            elif any(pattern in query_lower for pattern in [" from ", " at ", " in "]):
                fuzzy_config = {"maxEdits": 2, "prefixLength": 1}
                logger.info("Detected location/institution pattern, using enhanced fuzzy matching")
            else:
                # Default fuzzy matching
                fuzzy_config = {"maxEdits": 1, "prefixLength": 1}
            
            collected: List[Dict[str, Any]] = []
            for path in search_paths:
                pipeline = [
                    {
                        "$search": {
                            "index": index_name,
                            "autocomplete": {
                                "path": path,
                                "query": query_text,
                                "fuzzy": fuzzy_config,
                            },
                        }
                    },
                    {"$limit": int(limit)},
                    {"$project": {"_id": 0, "embedding": 0, "score": {"$meta": "searchScore"}}},
                ]
                try:
                    results = list(self.task_collection.aggregate(pipeline))
                    for r in results:
                        r["_autocomplete_path"] = path  # annotate for debugging/merging
                    collected.extend(results)
                except PyMongoError as e:
                    logger.debug(f"Autocomplete on path '{path}' skipped: {e}")

            # De-duplicate by stable key preference: gid, then name+title, then repr
            unique: List[Dict[str, Any]] = []
            seen: set = set()
            for doc in collected:
                key = None
                if "gid" in doc and doc["gid"]:
                    key = f"gid:{doc['gid']}"
                elif doc.get("name") or doc.get("title"):
                    key = f"nt:{doc.get('name','')}|{doc.get('title','')}"
                else:
                    key = f"repr:{repr(sorted([(k, v) for k, v in doc.items() if k not in {'embedding','score'}]))[:128]}"
                if key not in seen:
                    seen.add(key)
                    unique.append(doc)

            # Trim to limit overall
            return unique[:limit]
        except Exception as e:
            logger.debug(f"autocomplete_tasks failed: {e}")
            return []
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            task_count = self.task_collection.count_documents({})
            fields_count = self.fields_collection.count_documents({})
            
            return {
                "task_count": task_count,
                "fields_count": fields_count,
                "database_name": settings.DATABASE_NAME,
                "collections": [settings.TASK_COLLECTION, settings.FIELDS_COLLECTION]
            }
        except Exception as e:
            logger.error(f"Error getting database stats: {e}")
            return {}

    # ===== Embedding persistence and vector search helpers =====
    def ensure_vector_search_indexes(self, num_dimensions: int) -> None:
        """Create Atlas Vector Search indexes for Task1 and ProjectField1 if missing.
        Best-effort: ignore errors if indexes already exist or server doesn't support AVS.
        """
        if self._vector_indexes_ensured:
            return
        try:
            index_def = {
                "name": "embedding_index",
                "definition": {
                    "fields": [
                        {
                            "type": "vector",
                            "path": "embedding",
                            "numDimensions": int(num_dimensions),
                            "similarity": "cosine",
                        }
                    ]
                },
            }
            # create for Task1
            try:
                self.db.command(
                    {
                        "createSearchIndexes": settings.TASK_COLLECTION,
                        "indexes": [index_def],
                    }
                )
                logger.info("Ensured vector index on Task1.embedding")
            except PyMongoError as e:
                logger.debug(f"Task1 vector index ensure note: {e}")

            # create for ProjectField1
            try:
                self.db.command(
                    {
                        "createSearchIndexes": settings.FIELDS_COLLECTION,
                        "indexes": [index_def],
                    }
                )
                logger.info("Ensured vector index on ProjectField1.embedding")
            except PyMongoError as e:
                logger.debug(f"ProjectField1 vector index ensure note: {e}")

            # create for UniversityRanking
            try:
                self.db.command(
                    {
                        "createSearchIndexes": settings.UNIVERSITY_RANKING_COLLECTION,
                        "indexes": [index_def],
                    }
                )
                logger.info("Ensured vector index on UniversityRanking.embedding")
            except PyMongoError as e:
                logger.debug(f"UniversityRanking vector index ensure note: {e}")

            self._vector_indexes_ensured = True
        except Exception as e:
            logger.debug(f"Skipping vector index ensure (not supported or already exists): {e}")

    def ensure_text_indexes(self) -> None:
        """Ensure classic text index on embedding_text for keyword fallback search."""
        if self._text_indexes_ensured:
            return
        try:
            try:
                self.task_collection.create_index([("embedding_text", "text")], name="embedding_text_text")
            except Exception as e:
                logger.debug(f"Task1 text index note: {e}")
            try:
                self.fields_collection.create_index([("embedding_text", "text")], name="embedding_text_text")
            except Exception as e:
                logger.debug(f"ProjectField1 text index note: {e}")
            try:
                self.university_ranking_collection.create_index([("embedding_text", "text")], name="embedding_text_text")
            except Exception as e:
                logger.debug(f"UniversityRanking text index note: {e}")
            self._text_indexes_ensured = True
        except Exception as e:
            logger.debug(f"Skipping text index ensure: {e}")

    def _set_embedding_fields(self, coll, filter_query: Dict[str, Any], vector: List[float], text: str) -> bool:
        try:
            update = {
                "$set": {
                    "embedding": vector,
                    "embedding_text": text,
                }
            }
            res = coll.update_one(filter_query, update)
            return bool(res.matched_count)
        except Exception as e:
            logger.error(f"Failed to set embedding: {e}")
            return False

    def update_task_embedding_by_id_str(self, id_str: str, vector: List[float], text: str) -> bool:
        try:
            # Try ObjectId, fall back to plain string _id
            filter_candidates = []
            try:
                filter_candidates.append({"_id": ObjectId(id_str)})
            except Exception:
                pass
            filter_candidates.append({"_id": id_str})

            for f in filter_candidates:
                if self._set_embedding_fields(self.task_collection, f, vector, text):
                    return True
            return False
        except Exception as e:
            logger.error(f"update_task_embedding_by_id_str error: {e}")
            return False

    def update_field_embedding_by_id_str(self, id_str: str, vector: List[float], text: str) -> bool:
        try:
            # Try ObjectId, fall back to plain string _id
            filter_candidates = []
            try:
                filter_candidates.append({"_id": ObjectId(id_str)})
            except Exception:
                pass
            filter_candidates.append({"_id": id_str})

            for f in filter_candidates:
                if self._set_embedding_fields(self.fields_collection, f, vector, text):
                    return True
            return False
        except Exception as e:
            logger.error(f"update_field_embedding_by_id_str error: {e}")
            return False

    def update_university_ranking_embedding_by_id_str(self, id_str: str, vector: List[float], text: str) -> bool:
        try:
            # Try ObjectId, fall back to plain string _id
            filter_candidates = []
            try:
                filter_candidates.append({"_id": ObjectId(id_str)})
            except Exception:
                pass
            filter_candidates.append({"_id": id_str})

            for f in filter_candidates:
                if self._set_embedding_fields(self.university_ranking_collection, f, vector, text):
                    return True
            return False
        except Exception as e:
            logger.error(f"update_university_ranking_embedding_by_id_str error: {e}")
            return False

    def update_task_embedding_by_gid(self, gid: str, vector: List[float], text: str) -> bool:
        return self._set_embedding_fields(self.task_collection, {"gid": gid}, vector, text)

    def _vector_search_pipeline(self, path: str, query_vector: List[float], limit: int) -> List[Dict[str, Any]]:
        # Prefer $vectorSearch; fall back to $search with knnBeta if needed
        return [
            {
                "$vectorSearch": {
                    "index": "embedding_index",
                    "path": path,
                    "queryVector": query_vector,
                    "numCandidates": max(100, limit * 40),
                    "limit": limit,
                }
            },
            {"$set": {"score": {"$meta": "vectorSearchScore"}}},
        ]

    def _vector_search_fallback_pipeline(self, path: str, query_vector: List[float], limit: int) -> List[Dict[str, Any]]:
        return [
            {
                "$search": {
                    "index": "embedding_index",
                    "knnBeta": {"vector": query_vector, "path": path, "k": limit},
                }
            },
            {"$set": {"score": {"$meta": "searchScore"}}},
        ]

    def vector_search_tasks(self, query_vector: List[float], limit: int) -> List[Dict[str, Any]]:
        try:
            pipeline = self._vector_search_pipeline("embedding", query_vector, limit)
            pipeline += [{"$project": {"_id": 0, "embedding": 0}}]
            return list(self.task_collection.aggregate(pipeline))
        except Exception as e:
            logger.debug(f"vector_search_tasks primary pipeline failed: {e}")
            try:
                pipeline = self._vector_search_fallback_pipeline("embedding", query_vector, limit)
                pipeline += [{"$project": {"_id": 0, "embedding": 0}}]
                return list(self.task_collection.aggregate(pipeline))
            except Exception as ee:
                logger.error(f"vector_search_tasks failed: {ee}")
                return []

    def vector_search_fields(self, query_vector: List[float], limit: int) -> List[Dict[str, Any]]:
        try:
            pipeline = self._vector_search_pipeline("embedding", query_vector, limit)
            pipeline += [{"$project": {"_id": 0, "embedding": 0}}]
            return list(self.fields_collection.aggregate(pipeline))
        except Exception as e:
            logger.debug(f"vector_search_fields primary pipeline failed: {e}")
            try:
                pipeline = self._vector_search_fallback_pipeline("embedding", query_vector, limit)
                pipeline += [{"$project": {"_id": 0, "embedding": 0}}]
                return list(self.fields_collection.aggregate(pipeline))
            except Exception as ee:
                logger.error(f"vector_search_fields failed: {ee}")
                return []

    def vector_search_university_rankings(self, query_vector: List[float], limit: int) -> List[Dict[str, Any]]:
        try:
            pipeline = self._vector_search_pipeline("embedding", query_vector, limit)
            pipeline += [{"$project": {"_id": 0, "embedding": 0}}]
            return list(self.university_ranking_collection.aggregate(pipeline))
        except Exception as e:
            logger.debug(f"vector_search_university_rankings primary pipeline failed: {e}")
            try:
                pipeline = self._vector_search_fallback_pipeline("embedding", query_vector, limit)
                pipeline += [{"$project": {"_id": 0, "embedding": 0}}]
                return list(self.university_ranking_collection.aggregate(pipeline))
            except Exception as ee:
                logger.error(f"vector_search_university_rankings failed: {ee}")
                return []

    def get_vector_stats(self) -> Dict[str, Any]:
        try:
            tasks_with_vec = self.task_collection.count_documents({"embedding": {"$type": "array"}})
            fields_with_vec = self.fields_collection.count_documents({"embedding": {"$type": "array"}})
            university_rankings_with_vec = self.university_ranking_collection.count_documents({"embedding": {"$type": "array"}})
            return {
                "tasks_with_embeddings": tasks_with_vec,
                "fields_with_embeddings": fields_with_vec,
                "university_rankings_with_embeddings": university_rankings_with_vec,
                "index_name": "embedding_index",
                "path": "embedding",
            }
        except Exception as e:
            logger.error(f"Error getting vector stats: {e}")
            return {}

    def clear_all_embeddings(self) -> None:
        try:
            self.task_collection.update_many({}, {"$unset": {"embedding": 1, "embedding_text": 1}})
        except Exception as e:
            logger.debug(f"Clear embeddings on Task1 note: {e}")
        try:
            self.fields_collection.update_many({}, {"$unset": {"embedding": 1, "embedding_text": 1}})
        except Exception as e:
            logger.debug(f"Clear embeddings on ProjectField1 note: {e}")
        try:
            self.university_ranking_collection.update_many({}, {"$unset": {"embedding": 1, "embedding_text": 1}})
        except Exception as e:
            logger.debug(f"Clear embeddings on UniversityRanking note: {e}")

    # ----- Keyword fallback search -----
    def keyword_search_tasks(self, query_text: str, limit: int) -> List[Dict[str, Any]]:
        try:
            self.ensure_text_indexes()
            cursor = self.task_collection.find({"$text": {"$search": query_text}}, {"_id": 0, "embedding": 0}).limit(limit)
            results = list(cursor)
            # add pseudo score field if available
            return results
        except Exception as e:
            logger.debug(f"keyword_search_tasks failed: {e}")
            # fallback naive regex if text search not available
            try:
                import re
                tokens = [t for t in re.findall(r"[A-Za-z0-9_]+", query_text) if len(t) >= 3]
                ors = [{"embedding_text": {"$regex": t, "$options": "i"}} for t in tokens[:5]] or [{"embedding_text": {"$regex": ".+", "$options": "i"}}]
                cursor = self.task_collection.find({"$or": ors}, {"_id": 0, "embedding": 0}).limit(limit)
                return list(cursor)
            except Exception:
                return []

    def keyword_search_fields(self, query_text: str, limit: int) -> List[Dict[str, Any]]:
        try:
            self.ensure_text_indexes()
            cursor = self.fields_collection.find({"$text": {"$search": query_text}}, {"_id": 0, "embedding": 0}).limit(limit)
            return list(cursor)
        except Exception as e:
            logger.debug(f"keyword_search_fields failed: {e}")
            try:
                import re
                tokens = [t for t in re.findall(r"[A-Za-z0-9_]+", query_text) if len(t) >= 3]
                ors = [{"embedding_text": {"$regex": t, "$options": "i"}} for t in tokens[:5]] or [{"embedding_text": {"$regex": ".+", "$options": "i"}}]
                cursor = self.fields_collection.find({"$or": ors}, {"_id": 0, "embedding": 0}).limit(limit)
                return list(cursor)
            except Exception:
                return []

    def keyword_search_university_rankings(self, query_text: str, limit: int) -> List[Dict[str, Any]]:
        try:
            self.ensure_text_indexes()
            cursor = self.university_ranking_collection.find({"$text": {"$search": query_text}}, {"_id": 0, "embedding": 0}).limit(limit)
            return list(cursor)
        except Exception as e:
            logger.debug(f"keyword_search_university_rankings failed: {e}")
            try:
                import re
                tokens = [t for t in re.findall(r"[A-Za-z0-9_]+", query_text) if len(t) >= 3]
                ors = [{"embedding_text": {"$regex": t, "$options": "i"}} for t in tokens[:5]] or [{"embedding_text": {"$regex": ".+", "$options": "i"}}]
                cursor = self.university_ranking_collection.find({"$or": ors}, {"_id": 0, "embedding": 0}).limit(limit)
                return list(cursor)
            except Exception:
                return []

# Global database manager instance
db_manager = MongoDBManager() 
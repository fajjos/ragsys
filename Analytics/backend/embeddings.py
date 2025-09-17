from typing import List, Dict, Any, Optional
import logging
import json
from sentence_transformers import SentenceTransformer
from .config import settings
from .database import db_manager

logger = logging.getLogger(__name__)


class EmbeddingManager:
    def __init__(self):
        from typing import Optional as _Optional  # local import to avoid top-level rename confusion
        self.embedding_model: _Optional[SentenceTransformer] = None
        self._initialize_embeddings()

    def _initialize_embeddings(self):
        try:
            self.embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL)
            logger.info(f"Loaded embedding model: {settings.EMBEDDING_MODEL}")
        except Exception as e:
            logger.error(f"Error initializing embedding model: {e}")
            raise

    def get_embedding_dimension(self) -> int:
        try:
            vec = self._encode(["dimension-probe"])[0]
            return len(vec)
        except Exception:
            # Fallback to common dim for all-MiniLM-L6-v2
            return 384

    def create_documents_from_data(
        self,
        tasks: List[Dict[str, Any]],
        fields: List[Dict[str, Any]],
        university_rankings: List[Dict[str, Any]] = None,
        get_question_name=None,
    ) -> List[Dict[str, Any]]:
        """Convert Mongo data into text + metadata for embedding and persistence in MongoDB."""
        documents: List[Dict[str, Any]] = []

        # Tasks → one embedding per Task1 document
        for i, task in enumerate(tasks):
            task_text = self._format_task_text(task, get_question_name=get_question_name)
            metadata: Dict[str, Any] = {
                "type": "task",
                "gid": str(task.get("gid", "")),
                "source": settings.TASK_COLLECTION,
            }

            # Include dynamic per-question simplified values for display
            if isinstance(task.get("fieldDetails"), list):
                try:
                    for fd in task["fieldDetails"]:
                        if not isinstance(fd, dict):
                            continue
                        qid = fd.get("questionId")
                        val = fd.get("value")
                        if qid is not None:
                            metadata[f"field_{str(qid).strip()}"] = "" if val is None else str(val)
                except Exception:
                    pass

            # Best effort carry Mongo _id for precise updates
            if task.get("_id") is not None:
                try:
                    metadata["mongo_id_str"] = str(task["_id"])  # ObjectId → str
                except Exception:
                    pass

            documents.append({
                "id": f"task_{i}",
                "text": task_text,
                "metadata": metadata,
            })

        # ProjectField1 → one embedding per document in that collection
        for i, field in enumerate(fields):
            field_text = self._format_field_text(field)
            metadata: Dict[str, Any] = {
                "type": "field",
                "source": settings.FIELDS_COLLECTION,
            }
            for key, value in field.items():
                if isinstance(value, (str, int, float, bool)):
                    metadata[key] = value
            if field.get("_id") is not None:
                try:
                    metadata["mongo_id_str"] = str(field["_id"])  # ObjectId → str
                except Exception:
                    pass

            documents.append({
                "id": f"field_{i}",
                "text": field_text,
                "metadata": metadata,
            })

        # UniversityRanking → one embedding per document in that collection
        if university_rankings:
            for i, ranking in enumerate(university_rankings):
                ranking_text = self._format_university_ranking_text(ranking)
                metadata: Dict[str, Any] = {
                    "type": "university_ranking",
                    "source": settings.UNIVERSITY_RANKING_COLLECTION,
                }
                for key, value in ranking.items():
                    if isinstance(value, (str, int, float, bool)):
                        metadata[key] = value
                if ranking.get("_id") is not None:
                    try:
                        metadata["mongo_id_str"] = str(ranking["_id"])  # ObjectId → str
                    except Exception:
                        pass

                documents.append({
                    "id": f"university_ranking_{i}",
                    "text": ranking_text,
                    "metadata": metadata,
                })

        return documents

    def _format_task_text(self, task: Dict[str, Any], get_question_name=None) -> str:
        parts: List[str] = []
        for key, value in task.items():
            if key in {"_id", "fieldDetails"}:
                continue
            if isinstance(value, str) and value.strip():
                parts.append(f"{key}: {value}")
            elif isinstance(value, (int, float)):
                parts.append(f"{key}: {value}")
            elif isinstance(value, list):
                parts.append(f"{key}: {', '.join(map(str, value))}")
            elif isinstance(value, dict):
                parts.append(f"{key}: {json.dumps(value, default=str)}")

        if isinstance(task.get("fieldDetails"), list):
            field_texts: List[str] = []
            for f in task["fieldDetails"]:
                if not isinstance(f, dict):
                    continue
                qid = f.get("questionId", "")
                val = f.get("value", "")
                qname = get_question_name(qid) if get_question_name else f"field_{qid}"
                if val not in (None, ""):
                    field_texts.append(f"{qname}: {val}")
            if field_texts:
                parts.append("fieldDetails: " + " | ".join(field_texts))

        return " | ".join(parts)

    def _format_field_text(self, field: Dict[str, Any]) -> str:
        parts: List[str] = []
        for key, value in field.items():
            if key == "_id":
                continue
            if isinstance(value, str) and value.strip():
                parts.append(f"{key}: {value}")
            elif isinstance(value, (int, float)):
                parts.append(f"{key}: {value}")
            elif isinstance(value, list):
                parts.append(f"{key}: {', '.join(map(str, value))}")
            elif isinstance(value, dict):
                parts.append(f"{key}: {json.dumps(value, default=str)}")
        return " | ".join(parts)

    def _format_university_ranking_text(self, ranking: Dict[str, Any]) -> str:
        parts: List[str] = []
        for key, value in ranking.items():
            if key == "_id":
                continue
            if isinstance(value, str) and value.strip():
                parts.append(f"{key}: {value}")
            elif isinstance(value, (int, float)):
                parts.append(f"{key}: {value}")
            elif isinstance(value, list):
                parts.append(f"{key}: {', '.join(map(str, value))}")
            elif isinstance(value, dict):
                parts.append(f"{key}: {json.dumps(value, default=str)}")
        return " | ".join(parts)

    def _encode(self, texts: List[str]) -> List[List[float]]:
        vectors = self.embedding_model.encode(texts, normalize_embeddings=True)
        return [v.tolist() for v in vectors]

    def add_documents(self, documents: List[Dict[str, Any]]) -> bool:
        """Persist embeddings inside MongoDB (Task1 and ProjectField1 documents)."""
        try:
            if not db_manager.connect():
                logger.error("Cannot add documents: MongoDB not connected")
                return False

            # Ensure vector search indexes exist (best-effort)
            try:
                dim = self.get_embedding_dimension()
                db_manager.ensure_vector_search_indexes(dim)
            except Exception as e:
                logger.warning(f"Failed to ensure vector indexes (continuing): {e}")

            texts = [d["text"] for d in documents]
            vectors = self._encode(texts)

            updated = 0
            for doc, vec in zip(documents, vectors):
                meta = doc.get("metadata", {})
                doc_type = meta.get("type")
                id_str = meta.get("mongo_id_str")
                if not id_str:
                    # Fallback: try to find by unique natural key (e.g., gid for tasks)
                    if doc_type == "task" and meta.get("gid"):
                        ok = db_manager.update_task_embedding_by_gid(meta["gid"], vec, doc["text"])
                        updated += int(bool(ok))
                        continue
                    # If we cannot find a key, skip
                    continue

                if doc_type == "task":
                    ok = db_manager.update_task_embedding_by_id_str(id_str, vec, doc["text"])
                elif doc_type == "field":
                    ok = db_manager.update_field_embedding_by_id_str(id_str, vec, doc["text"])
                elif doc_type == "university_ranking":
                    ok = db_manager.update_university_ranking_embedding_by_id_str(id_str, vec, doc["text"])
                else:
                    ok = db_manager.update_field_embedding_by_id_str(id_str, vec, doc["text"])
                updated += int(bool(ok))

            logger.info(f"Persisted embeddings for {updated}/{len(documents)} documents in MongoDB")
            return True
        except Exception as e:
            logger.error(f"Error persisting embeddings in MongoDB: {e}")
            return False

    def search_similar(self, query: str, n_results: Optional[int] = None) -> List[Dict[str, Any]]:
        try:
            if n_results is None:
                n_results = settings.TOP_K_RETRIEVAL

            if not db_manager.connect():
                logger.error("Cannot search: MongoDB not connected")
                return []

            query_vec = self._encode([query])[0]

            task_hits = db_manager.vector_search_tasks(query_vec, n_results)
            field_hits = db_manager.vector_search_fields(query_vec, n_results)
            university_ranking_hits = db_manager.vector_search_university_rankings(query_vec, n_results)

            # Hybrid: Atlas Search autocomplete on Task1 to capture exact/keyword intents
            try:
                autocomplete_hits = db_manager.autocomplete_tasks(query, limit=max(5, n_results // 2))
            except Exception:
                autocomplete_hits = []

            # Merge and take top-k by score (descending)
            combined = []
            for h in task_hits:
                combined.append({
                    "document": h.get("embedding_text", ""),
                    "metadata": {**{k: v for k, v in h.items() if k not in {"_id", "embedding", "embedding_text", "score"}}, "type": "task"},
                    "distance": 1 - float(h.get("score", 0.0)),
                })
            for h in field_hits:
                combined.append({
                    "document": h.get("embedding_text", ""),
                    "metadata": {**{k: v for k, v in h.items() if k not in {"_id", "embedding", "embedding_text", "score"}}, "type": "field"},
                    "distance": 1 - float(h.get("score", 0.0)),
                })
            for h in university_ranking_hits:
                combined.append({
                    "document": h.get("embedding_text", ""),
                    "metadata": {**{k: v for k, v in h.items() if k not in {"_id", "embedding", "embedding_text", "score"}}, "type": "university_ranking"},
                    "distance": 1 - float(h.get("score", 0.0)),
                })

            # Enhanced autocomplete integration for better partial search results
            # This specifically addresses partial search issues for any query
            autocomplete_weight = 0.35  # Default weight for autocomplete results
            
            # Adjust autocomplete weight based on query characteristics
            query_lower = query.lower()
            
            # For short queries (likely partial searches), give autocomplete higher priority
            if len(query.strip()) <= 10:
                autocomplete_weight = 0.25  # Lower distance = higher priority
                logger.info("Detected short query, prioritizing autocomplete results")
            
            # For queries with specific patterns (like "from X", "at X"), prioritize autocomplete
            if any(pattern in query_lower for pattern in [" from ", " at ", " in "]):
                autocomplete_weight = 0.25
                logger.info("Detected location/institution pattern, prioritizing autocomplete results")

            # Blend in autocomplete docs with adjusted distance
            for a in autocomplete_hits:
                combined.append({
                    "document": a.get("embedding_text") or a.get("title") or a.get("name") or "",
                    "metadata": {**{k: v for k, v in a.items() if k not in {"embedding", "embedding_text", "score"}}, "type": "task", "source": "autocomplete"},
                    "distance": autocomplete_weight,  # Use adjusted weight
                })

            combined.sort(key=lambda x: x.get("distance", 1.0))
            top = combined[:n_results]

            # Fallback to keyword search if vector+autocomplete results are empty
            if not top:
                kw_tasks = db_manager.keyword_search_tasks(query, n_results)
                kw_fields = db_manager.keyword_search_fields(query, n_results)
                kw_university_rankings = db_manager.keyword_search_university_rankings(query, n_results)
                for h in kw_tasks:
                    top.append({
                        "document": h.get("embedding_text", ""),
                        "metadata": {**{k: v for k, v in h.items() if k not in {"embedding", "embedding_text"}}, "type": "task"},
                        "distance": 0.5,
                    })
                for h in kw_fields:
                    top.append({
                        "document": h.get("embedding_text", ""),
                        "metadata": {**{k: v for k, v in h.items() if k not in {"embedding", "embedding_text"}}, "type": "field"},
                        "distance": 0.5,
                    })
                for h in kw_university_rankings:
                    top.append({
                        "document": h.get("embedding_text", ""),
                        "metadata": {**{k: v for k, v in h.items() if k not in {"embedding", "embedding_text"}}, "type": "university_ranking"},
                        "distance": 0.5,
                    })
                top = top[:n_results]

            return top
        except Exception as e:
            logger.error(f"Error during vector search: {e}")
            return []

    def get_collection_stats(self) -> Dict[str, Any]:
        try:
            if not db_manager.connect():
                return {}
            stats = db_manager.get_vector_stats()
            stats.update({"embedding_model": settings.EMBEDDING_MODEL})
            return stats
        except Exception as e:
            logger.error(f"Error getting vector stats: {e}")
            return {}

    def reset_collection(self) -> bool:
        """Clear existing embeddings from MongoDB documents (Task1 and ProjectField1)."""
        try:
            if not db_manager.connect():
                return False
            db_manager.clear_all_embeddings()
            return True
        except Exception as e:
            logger.error(f"Error clearing embeddings: {e}")
            return False


# Global embedding manager instance
embedding_manager = EmbeddingManager()
from typing import List, Dict, Any, Optional
from langchain_ollama import OllamaLLM
from langchain.schema import HumanMessage, SystemMessage
from langchain.prompts import PromptTemplate
import logging
from .config import settings

logger = logging.getLogger(__name__)

class LLMManager:
    def __init__(self):
        self.llm = None
        self._initialize_llm()
    
    def _initialize_llm(self):
        """Initialize the Ollama LLM"""
        try:
            self.llm = OllamaLLM(
                model=settings.OLLAMA_MODEL,
                base_url=settings.OLLAMA_BASE_URL,
                temperature=settings.TEMPERATURE,
                num_ctx=settings.MAX_TOKENS,
                repeat_penalty=1.1,
                top_k=40,
                top_p=0.9
            )
            
            logger.info(f"Initialized Ollama LLM with model: {settings.OLLAMA_MODEL}")
            
        except Exception as e:
            logger.error(f"Error initializing Ollama LLM: {e}")
            raise
    
    def generate_response(self, prompt: str, context: str = "") -> str:
        """Generate a response using the LLM"""
        try:
            if context:
                full_prompt = f"Context: {context}\n\nQuestion: {prompt}\n\nAnswer:"
            else:
                full_prompt = f"Question: {prompt}\n\nAnswer:"
            
            response = self.llm.invoke(full_prompt)
            return response.strip()
            
        except Exception as e:
            logger.error(f"Error generating LLM response: {e}")
            return f"Error generating response: {str(e)}"
    
    def route_sources(self, query: str) -> Dict[str, Any]:
        """Use the LLM to decide which data sources to consult for this query.
        Returns a dict like: {"sources": ["task", "field", "university_ranking"], "reason": str}
        Defaults to all sources if routing fails.
        """
        try:
            system = (
                "You are a routing assistant for a Task Management RAG system that also has a UniversityRanking dataset. "
                "Decide which sources are relevant for answering the user's query. "
                "Available sources: 'task' (Task1 applicants/tasks), 'field' (ProjectField1 schema/fields), "
                "'university_ranking' (ranking facts like rank, scores, year, country). "
                "Output STRICT JSON with keys: sources (array of strings), reason (string). No extra text."
            )
            prompt = (
                "Decide sources for the query.\n"
                "Query: " + query + "\n\n"
                "Examples of routing: \n"
                "- 'top 10 universities by cs ranking in 2024' -> ['university_ranking']\n"
                "- 'list applicants from IIT Delhi' -> ['task']\n"
                "- 'which field stores candidate GPA' -> ['field']\n"
                "- 'compare IIT Delhi applicants with 2023 university ranking' -> ['task','university_ranking']\n\n"
                "Return JSON only."
            )
            full_prompt = f"System: {system}\n\n{prompt}"
            raw = self.llm.invoke(full_prompt)
            text = (raw or "").strip()
            # Extract first JSON object
            import re, json as _json
            m = re.search(r"\{[\s\S]*\}", text)
            if m:
                parsed = _json.loads(m.group(0))
                sources = parsed.get("sources") or []
                if not isinstance(sources, list):
                    sources = []
                # sanitize values
                valid = {"task", "field", "university_ranking"}
                sources = [s for s in sources if isinstance(s, str) and s in valid]
                if not sources:
                    sources = ["task", "field", "university_ranking"]
                return {"sources": sources, "reason": parsed.get("reason", "")}
            # Fallback to all
            return {"sources": ["task", "field", "university_ranking"], "reason": "fallback"}
        except Exception as e:
            logger.debug(f"Routing failed, defaulting to all sources: {e}")
            return {"sources": ["task", "field", "university_ranking"], "reason": "error_fallback"}

    def plan_ranking_to_task_join(self, user_query: str, sample_ranking: Dict[str, Any]) -> Dict[str, Any]:
        """Ask LLM to emit a JSON plan describing how to get universities from UniversityRanking for the user's constraint
        and how to match applicants by institution/university name, without hardcoding field names. The plan returns:
        {
          "ranking_pipeline": [ ... Mongo stages ... ] OR null,
          "ranking_match": { ... simple find query ... } OR null,
          "institution_fields_hint": ["institution","university","college", ...],
          "university_name_paths": ["path.to.universityName", ...],
          "reason": str
        }
        We will execute either pipeline or match (prefer pipeline if provided), then use institution_fields_hint for applicant matching.
        """
        try:
            import json as _json
            system = (
                "You are a planner that outputs STRICT JSON to connect UniversityRanking with applicants (Task1). "
                "You see one sample ranking document schema; infer nested keys like category ranking paths dynamically. "
                "Given user's query, output either an aggregation pipeline or a simple match for UniversityRanking to fetch universities, "
                "and a list of possible applicant institution field names for matching (strings only). "
                "No hardcoded values; infer paths from sample."
            )
            prompt = (
                "User query: " + user_query + "\n\n"
                "Sample UniversityRanking document (truncated JSON):\n" + _json.dumps(sample_ranking)[:2000] + "\n\n"
                "Return JSON with keys: ranking_pipeline (array or null), ranking_match (object or null), institution_fields_hint (array of strings), university_name_paths (array of dot-path strings), reason (string). "
                "If you propose a pipeline, include $project/$match/$unwind as needed, with dynamic field paths inferred from the sample (e.g., a path to the QS ranking category if present). "
                "Return JSON only."
            )
            raw = self.llm.invoke(f"System: {system}\n\n{prompt}")
            text = (raw or "").strip()
            import re
            m = re.search(r"\{[\s\S]*\}", text)
            if not m:
                return {"ranking_pipeline": None, "ranking_match": None, "institution_fields_hint": [], "reason": "fallback"}
            parsed = _json.loads(m.group(0))
            # sanitize
            pipeline = parsed.get("ranking_pipeline")
            match = parsed.get("ranking_match")
            hints = parsed.get("institution_fields_hint") or []
            name_paths = parsed.get("university_name_paths") or []
            if not isinstance(pipeline, list):
                pipeline = None
            if not isinstance(match, dict):
                match = None
            if not isinstance(hints, list):
                hints = []
            hints = [h for h in hints if isinstance(h, str) and 1 <= len(h) <= 64][:10]
            name_paths = [p for p in name_paths if isinstance(p, str) and 1 <= len(p) <= 128][:10]
            return {"ranking_pipeline": pipeline, "ranking_match": match, "institution_fields_hint": hints, "university_name_paths": name_paths, "reason": parsed.get("reason", "")}
        except Exception as e:
            logger.debug(f"plan_ranking_to_task_join failed: {e}")
            return {"ranking_pipeline": None, "ranking_match": None, "institution_fields_hint": [], "university_name_paths": [], "reason": "error_fallback"}

    def plan_ranking_lookup(self, user_query: str, sample_ranking: Dict[str, Any]) -> Dict[str, Any]:
        """Ask LLM to emit a JSON plan to fetch ranking info for a specific university name.
        Output schema:
        {
          "lookup_pipeline": [ ... ] OR null,
          "lookup_match": { ... } OR null,
          "university_name_paths": ["..."],
          "ranking_value_paths": ["..."],
          "reason": str
        }
        We'll execute and format a concise answer.
        """
        try:
            import json as _json, re
            system = (
                "You output STRICT JSON plans to retrieve QS or other rankings for a given university from UniversityRanking. "
                "Infer the correct nested paths from the provided sample document."
            )
            prompt = (
                "User query: " + user_query + "\n\n"
                "Sample UniversityRanking document (truncated JSON):\n" + _json.dumps(sample_ranking)[:2000] + "\n\n"
                "Return JSON with keys: lookup_pipeline (array or null), lookup_match (object or null), university_name_paths (array of strings), ranking_value_paths (array of strings), reason (string). "
                "If asking 'what is the qs ranking of X', produce a match/pipeline that finds that university and returns the QS ranking value."
            )
            raw = self.llm.invoke(f"System: {system}\n\n{prompt}")
            m = re.search(r"\{[\s\S]*\}", (raw or "").strip())
            if not m:
                return {"lookup_pipeline": None, "lookup_match": None, "university_name_paths": [], "ranking_value_paths": [], "reason": "fallback"}
            parsed = _json.loads(m.group(0))
            lp = parsed.get("lookup_pipeline") if isinstance(parsed.get("lookup_pipeline"), list) else None
            lm = parsed.get("lookup_match") if isinstance(parsed.get("lookup_match"), dict) else None
            upaths = parsed.get("university_name_paths") if isinstance(parsed.get("university_name_paths"), list) else []
            rpaths = parsed.get("ranking_value_paths") if isinstance(parsed.get("ranking_value_paths"), list) else []
            upaths = [p for p in upaths if isinstance(p, str)][:10]
            rpaths = [p for p in rpaths if isinstance(p, str)][:10]
            return {"lookup_pipeline": lp, "lookup_match": lm, "university_name_paths": upaths, "ranking_value_paths": rpaths, "reason": parsed.get("reason", "")}
        except Exception as e:
            logger.debug(f"plan_ranking_lookup failed: {e}")
            return {"lookup_pipeline": None, "lookup_match": None, "university_name_paths": [], "ranking_value_paths": [], "reason": "error_fallback"}

    def plan_applicant_match_from_universities(self, user_query: str, universities: List[str], sample_task: Dict[str, Any]) -> Dict[str, Any]:
        """Ask the LLM to emit a MongoDB match object to find applicants whose institution equals/contains any of
        the given university names. The match must be derived from the sample Task1 document (no hardcoded field names).
        Returns { "task_match": {...}, "reason": str }.
        """
        try:
            import json as _json, re
            system = (
                "You output STRICT JSON with a MongoDB match for Task1 to find applicants whose institution fields "
                "contain any of the provided university names. Use the sample Task1 document to infer correct paths, "
                "including searching in fieldDetails arrays if appropriate. Avoid hardcoding assumptions; infer dynamically."
            )
            prompt = (
                "User query: " + user_query + "\n\n"
                "Universities: " + _json.dumps(universities[:50]) + "\n\n"
                "Sample Task1 document (truncated JSON):\n" + _json.dumps(sample_task)[:2500] + "\n\n"
                "Return JSON with keys: task_match (object), reason (string). Use $or with case-insensitive regex where needed."
            )
            raw = self.llm.invoke(f"System: {system}\n\n{prompt}")
            m = re.search(r"\{[\s\S]*\}", (raw or "").strip())
            if not m:
                return {"task_match": {}, "reason": "fallback"}
            parsed = _json.loads(m.group(0))
            match = parsed.get("task_match")
            if not isinstance(match, dict):
                match = {}
            return {"task_match": match, "reason": parsed.get("reason", "")}
        except Exception as e:
            logger.debug(f"plan_applicant_match_from_universities failed: {e}")
            return {"task_match": {}, "reason": "error_fallback"}

    def generate_rag_response(self, query: str, retrieved_docs: List[Dict[str, Any]]) -> str:
        """Generate a RAG response using retrieved documents as context"""
        try:
            if not retrieved_docs:
                return "I don't have enough information to answer your question. Please try rephrasing or ask about something else."
            
            # Format context from retrieved documents
            context_parts = []
            for i, doc in enumerate(retrieved_docs, 1):
                doc_text = doc.get("document", "")
                metadata = doc.get("metadata", {})
                doc_type = metadata.get("type", "document")
                gid = metadata.get("gid", "")
                
                context_parts.append(f"Document {i} ({doc_type}): {doc_text}")
                if gid:
                    context_parts.append(f"GID: {gid}")
                context_parts.append("---")
            
            context = "\n".join(context_parts)
            
            # Create RAG prompt
            rag_prompt = f"""You are a helpful assistant for a task management system.
Use the context to answer strictly and concisely. Follow these rules:
1) If the user asks 'how many' or 'count', respond with only the number.
2) If the user asks for a list, respond with a bullet list of items; include GIDs when available.
3) Do not fabricate data not present in the context. If insufficient, say you don't have enough information.

Context:
{context}

Question: {query}

Answer:"""

            response = self.llm.invoke(rag_prompt)
            return response.strip()
            
        except Exception as e:
            logger.error(f"Error generating RAG response: {e}")
            return f"Error generating response: {str(e)}"
    
    def test_connection(self) -> bool:
        """Test the LLM connection"""
        try:
            test_response = self.llm.invoke("Hello, this is a test message.")
            logger.info("LLM connection test successful")
            return True
        except Exception as e:
            logger.error(f"LLM connection test failed: {e}")
            return False
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the current model"""
        return {
            "model": settings.OLLAMA_MODEL,
            "base_url": settings.OLLAMA_BASE_URL,
            "temperature": settings.TEMPERATURE,
            "max_tokens": settings.MAX_TOKENS
        }

# Global LLM manager instance
llm_manager = LLMManager() 
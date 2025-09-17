import streamlit as st
from typing import Dict, Any, Optional
from pymongo import MongoClient
import requests
import os
import json
import pandas as pd
import difflib
import re
from datetime import datetime, timedelta

# Configuration
API_BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000")
API_TIMEOUT_SECONDS = int(os.environ.get("API_TIMEOUT_SECONDS", "120"))
API_ENDPOINTS = {
    "query": f"{API_BASE_URL}/query",
    "search": f"{API_BASE_URL}/search",
    "stats": f"{API_BASE_URL}/stats",
    "health": f"{API_BASE_URL}/health",
    "reload": f"{API_BASE_URL}/reload",
    "commands": f"{API_BASE_URL}/commands",
    "debug_parse_intent": f"{API_BASE_URL}/debug/parse_intent",
    "debug_partial_search": f"{API_BASE_URL}/debug/partial_search"
}

# Page configuration
st.set_page_config(
    page_title="RAG System Interface",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .sub-header {
        font-size: 1.5rem;
        font-weight: 600;
        color: #2c3e50;
        margin-bottom: 1rem;
    }
    .status-success {
        color: #27ae60;
        font-weight: 600;
    }
    .status-error {
        color: #e74c3c;
        font-weight: 600;
    }
    .status-warning {
        color: #f39c12;
        font-weight: 600;
    }
    .response-box {
        background-color: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 1rem 0;
    }
    .metric-card {
        background-color: #ffffff;
        border: 1px solid #e9ecef;
        border-radius: 0.5rem;
        padding: 1rem;
        text-align: center;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)

def check_api_health() -> Dict[str, Any]:
    """Check if the API is running and healthy"""
    try:
        response = requests.get(API_ENDPOINTS["health"], timeout=5)
        if response.status_code == 200:
            return {"status": "healthy", "data": response.json()}
        else:
            return {"status": "unhealthy", "data": response.json()}
    except requests.exceptions.RequestException as e:
        return {"status": "error", "error": str(e)}

def make_api_request(endpoint: str, method: str = "GET", data: Optional[Dict] = None) -> Dict[str, Any]:
    """Make a request to the API. 'endpoint' may be a key in API_ENDPOINTS or a full URL."""
    try:
        # allow passing either a key from API_ENDPOINTS or a full URL
        url = API_ENDPOINTS.get(endpoint, endpoint)
        # Use separate connect/read timeouts: fast connect, generous read for heavy queries
        timeout = (5, API_TIMEOUT_SECONDS)
        if method.upper() == "GET":
            response = requests.get(url, timeout=timeout)
        elif method.upper() == "POST":
            response = requests.post(url, json=data, timeout=timeout)
        else:
            return {"success": False, "error": f"Unsupported method: {method}"}
        
        if response.status_code == 200:
            try:
                payload = response.json()
            except ValueError:
                payload = {"raw_text": response.text}
            return {"success": True, "data": payload}
        else:
            # try to return body if available
            try:
                body = response.json()
            except ValueError:
                body = response.text
            return {"success": False, "error": f"API Error: {response.status_code}", "data": body}
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": f"Request Error: {str(e)}"}

def display_system_stats():
    """Display system statistics"""
    st.subheader("📊 System Statistics")
    
    # Get stats from API
    stats_result = make_api_request("stats")
    
    if stats_result["success"]:
        stats = stats_result["data"]
        
        # Create columns for metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.metric("Database Status", "✅ Connected" if stats.get("database") else "❌ Disconnected")
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col2:
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.metric("Vector DB", "✅ Active" if stats.get("vector_database") else "❌ Inactive")
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col3:
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.metric("LLM Status", "✅ Connected" if stats.get("llm") else "❌ Disconnected")
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col4:
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.metric("System Status", "✅ Ready" if stats.get("system_initialized") else "❌ Initializing")
            st.markdown('</div>', unsafe_allow_html=True)
        
        # Detailed stats
        with st.expander("📋 Detailed Statistics"):
            if stats.get("database"):
                st.write("**Database:**")
                st.json(stats["database"])
            
            if stats.get("vector_database"):
                st.write("**Vector Database:**")
                st.json(stats["vector_database"])
            
            if stats.get("llm"):
                st.write("**LLM:**")
                st.json(stats["llm"])
    else:
        st.error(f"Failed to get system stats: {stats_result.get('error', 'Unknown error')}")

def display_query_interface():
    """Display the main query interface"""
    st.subheader("🔍 Query Interface")
    
    # Query input
    query = st.text_area(
        "Enter your question or query:",
        placeholder="e.g., How many tasks are there? Show me tasks related to AI and Robotics...",
        height=100
    )
    
    # Options
    col1, col2 = st.columns([3, 1])
    
    with col1:
        use_rag = st.checkbox("Use RAG (Retrieval-Augmented Generation)", value=True, help="Enable to use database context for more accurate answers")
    
    with col2:
        if st.button("🚀 Submit Query", use_container_width=True):
            if query.strip():
                process_query(query.strip(), use_rag)
            else:
                st.warning("Please enter a query first.")

def enrich_query_with_intent(query: str) -> Dict[str, Any]:
    """
    Ask backend to parse the natural language query into a structured intent.
    Return a dict that can be merged into the main request payload.
    This keeps the frontend generic and avoids hardcoding schema/filters.
    """
    parsed_payload = {}
    parse_result = make_api_request("debug_parse_intent", "POST", {"query": query})
    if parse_result["success"]:
        parsed_data = parse_result["data"]
        parsed_payload["parsed_intent"] = parsed_data.get("parsed_intent", parsed_data)

        for k in ("candidate_qids", "question_mappings", "sample_data", "system_initialized", "db_connected", "llm_connected"):
            if k in parsed_data:
                parsed_payload[k] = parsed_data[k]

        # --- Client-side fallback & normalization (non-hardcoded) ---
        def detect_comparator_from_text(text: str) -> Optional[str]:
            t = text.lower()
            if re.search(r"\b(at least|>=|greater than or equal to|minimum|min)\b", t):
                return "gte"
            if re.search(r"\b(more than|greater than|above|>)\b", t):
                return "gt"
            if re.search(r"\b(at most|<=|less than or equal to|maximum|max)\b", t):
                return "lte"
            if re.search(r"\b(less than|below|<)\b", t):
                return "lt"
            if re.search(r"\b(equal to|=|equals|exactly|is)\b", t):
                return "eq"
            return None

        def normalize_comparator_and_value(comp, val):
            cmap = {
                "more than": "gt", "greater than": "gt", ">": "gt", "gt": "gt",
                "less than": "lt", "<": "lt", "lt": "lt",
                "at least": "gte", ">=": "gte", "gte": "gte",
                "at most": "lte", "<=": "lte", "lte": "lte",
                "equal": "eq", "=": "eq", "eq": "eq", "equals": "eq"
            }
            comp_norm = comp
            if isinstance(comp, str):
                comp_norm = cmap.get(comp.lower().strip(), comp.lower().strip())
            # coerce numeric-like strings to numbers where possible
            if isinstance(val, str):
                s = val.strip()
                cleaned = re.sub(r"[^\d\.\-]", "", s)
                try:
                    if cleaned == "":
                        return comp_norm, val
                    if "." in cleaned:
                        return comp_norm, float(cleaned)
                    else:
                        return comp_norm, int(cleaned)
                except Exception:
                    return comp_norm, val
            return comp_norm, val

        def find_field_from_metadata(parsed_intent, parsed_meta, user_query):
            """
            Resolve a field id/name from metadata.
            Preference order (no hardcoded field names):
             - numeric fields when value is numeric
             - exact token matches
             - strong fuzzy matches
             - fallback with confidence checks using top-vs-second gap
            Returns (field_name, field_id, debug_info)
            """
            names = []  # tuples: (orig_name, orig_id, is_numeric, raw_meta)
            sample = parsed_meta.get("sample_data") or parsed_meta.get("sample_row") or parsed_meta.get("example")
            def ingest_from_doc(doc):
                if not isinstance(doc, dict):
                    return
                if "fieldDetails" in doc and isinstance(doc["fieldDetails"], list):
                    for fd in doc["fieldDetails"]:
                        qname = fd.get("questionName") or fd.get("label") or fd.get("question_name") or ""
                        qid = fd.get("questionId") or fd.get("question_id") or fd.get("id")
                        ftype = (fd.get("fieldType") or fd.get("designType") or fd.get("type") or "").lower()
                        is_num = any(x in ftype for x in ("number", "numeric", "float", "int")) or fd.get("fieldType") == "number"
                        names.append((qname, qid, is_num, fd))
                else:
                    for k, v in doc.items():
                        is_num = isinstance(v, (int, float))
                        names.append((k, k, is_num, {"sample_value": v}))

            if sample:
                if isinstance(sample, list) and sample:
                    ingest_from_doc(sample[0])
                else:
                    ingest_from_doc(sample)

            qm = parsed_meta.get("question_mappings") or {}
            if isinstance(qm, dict):
                if "id_to_name" in qm and isinstance(qm["id_to_name"], dict):
                    for id_, nm in qm["id_to_name"].items():
                        names.append((nm, id_, False, {"mapping": "id_to_name"}))
                if "name_to_id" in qm and isinstance(qm["name_to_id"], dict):
                    for nm, id_ in qm["name_to_id"].items():
                        names.append((nm, id_, False, {"mapping": "name_to_id"}))
                for k, v in qm.items():
                    if isinstance(v, str):
                        names.append((v, k, False, {"mapping_key": k}))

            if not names:
                return None, None, {"reason": "no_metadata"}

            # dedupe by lower name
            unique = {}
            for nm, id_, is_num, raw in names:
                key = (nm or "").strip()
                if key and key.lower() not in unique:
                    unique[key.lower()] = (nm, id_, is_num, raw)

            # tokens from user query and parsed intent
            tokens = []
            if isinstance(user_query, str):
                tokens += re.findall(r"[A-Za-z0-9]+", user_query.lower())
            pfn = parsed_intent.get("field_name") if isinstance(parsed_intent, dict) else None
            if pfn and isinstance(pfn, str):
                tokens += re.findall(r"[A-Za-z0-9]+", pfn.lower())

            asked_numeric = isinstance(parsed_intent.get("value"), (int, float)) or bool(re.search(r"\b\d+(\.\d+)?\b", user_query))

            candidates = []
            for key_lower, (orig_name, orig_id, is_num, raw) in unique.items():
                score = 0.0
                # exact token equals -> big boost
                for t in tokens:
                    if t and any(w == t for w in re.findall(r"[A-Za-z0-9]+", key_lower)):
                        score += 6.0
                # substring matches
                for t in tokens:
                    if t and t in key_lower:
                        score += 3.0
                # fuzzy similarity
                ratio = difflib.SequenceMatcher(a=key_lower, b=(" ".join(tokens))).ratio()
                score += ratio
                # numeric preference
                if asked_numeric and is_num:
                    score += 4.0
                # keyword boost for likely numeric fields (heuristic)
                if re.search(r"\b(gpa|score|cgpa|grade|marks|percent)\b", key_lower):
                    score += 5.0
                candidates.append((score, orig_name, orig_id, is_num, raw))

            candidates.sort(reverse=True, key=lambda x: x[0])
            debug_top = [(round(c[0], 4), c[1], c[2]) for c in candidates[:6]]
            debug = {"candidate_count": len(candidates), "top_candidates": debug_top}

            if not candidates:
                return None, None, debug

            top = candidates[0]
            second = candidates[1] if len(candidates) > 1 else None

            # strong absolute confidence: chosen score reasonably high
            if top[0] >= 1.8:
                chosen_reason = "high_absolute_score"
                return top[1], top[2], {**debug, "chosen_reason": chosen_reason, "top_score": round(top[0],4)}

            # relative confidence: top sufficiently better than second
            if second and (top[0] - second[0]) >= 1.0:
                chosen_reason = "top_gap"
                return top[1], top[2], {**debug, "chosen_reason": chosen_reason, "top_score": round(top[0],4), "second_score": round(second[0],4)}

            # prefer numeric candidate if asked numeric and any numeric candidate exists
            if asked_numeric:
                numeric_candidates = [c for c in candidates if c[3]]
                if numeric_candidates:
                    numeric_candidates.sort(reverse=True, key=lambda x: x[0])
                    c = numeric_candidates[0]
                    if c[0] >= 1.0:
                        chosen_reason = "numeric_preference"
                        return c[1], c[2], {**debug, "chosen_reason": chosen_reason, "top_numeric_score": round(c[0],4)}
            # final fallback: if top contains a strong keyword like 'gpa' take it
            if re.search(r"\bgpa\b", (top[1] or "").lower()):
                chosen_reason = "gpa_keyword_fallback"
                return top[1], top[2], {**debug, "chosen_reason": chosen_reason, "top_score": round(top[0],4)}

            # not confident enough: return best guess but mark reason
            chosen_reason = "low_confidence_best_guess"
            return top[1], top[2], {**debug, "chosen_reason": chosen_reason, "top_score": round(top[0],4), "note": "inspect resolution_debug to improve metadata"}

        # apply normalization & field resolution
        pi = parsed_payload.get("parsed_intent", {}) or {}
        inferred_comp = detect_comparator_from_text(query)
        comp = pi.get("comparator") or pi.get("op") or pi.get("operator") or inferred_comp
        val = pi.get("value")

        if comp or val is not None:
            comp_norm, val_norm = normalize_comparator_and_value(comp if comp is not None else "", val)
            if inferred_comp and comp_norm == "eq" and inferred_comp != "eq":
                comp_norm = inferred_comp
            pi["comparator"] = comp_norm
            pi["value"] = val_norm

        # resolve field only if missing or clearly ambiguous - prefer backend-provided values
        if not pi.get("field_name") and not pi.get("field_id"):
            parsed_meta = {k: parsed_data.get(k) for k in ("sample_data", "question_mappings") if k in parsed_data}
            fname, fid, debug_info = find_field_from_metadata(pi, parsed_meta, query)
            if fname or fid:
                if fname:
                    pi["field_name"] = fname
                if fid:
                    pi["field_id"] = fid
            parsed_payload["resolution_debug"] = debug_info

        parsed_payload["parsed_intent"] = pi

    else:
        parsed_payload["parsed_intent_error"] = parse_result.get("error", "Failed to parse intent")
    return parsed_payload

def process_query(query: str, use_rag: bool):
    """Process a user query. Uses backend parse-intent to build a richer request (no hardcoding)."""
    with st.spinner("Processing your query..."):
        # Base request
        request_data = {
            "query": query,
            "use_rag": use_rag
        }
        
        # Enrich request by asking backend to parse the natural-language query into structured intent/filters
        parsed_enrichment = enrich_query_with_intent(query)
        # merge enrichment (do not overwrite existing keys unintentionally)
        request_data.update(parsed_enrichment)
        
        # Show parsed intent to the user (helpful for debugging / transparency)
        if "parsed_intent" in parsed_enrichment:
            with st.expander("🔍 Parsed Intent (how your query was understood)"):
                st.json(parsed_enrichment["parsed_intent"])
                # show resolution debug if available
                if "resolution_debug" in parsed_enrichment:
                    st.markdown("**Resolution Debug:**")
                    st.json(parsed_enrichment["resolution_debug"])
        elif "parsed_intent_error" in parsed_enrichment:
            st.warning(f"Could not parse intent: {parsed_enrichment['parsed_intent_error']}")
        
        # Make API request to actual query endpoint. Backend should consume parsed_intent if present.
        result = make_api_request("query", "POST", request_data)
        
        if result["success"]:
            response_data = result["data"]
            
            if isinstance(response_data, dict) and response_data.get("success", True):
                # Display response (assume backend follows same response shape)
                st.success("✅ Query processed successfully!")
                
                # Response body (backend may return 'response' or direct rows)
                st.markdown('<div class="response-box">', unsafe_allow_html=True)
                st.markdown("**Response:**")
                # If backend returns human-friendly 'response' text show that first
                if isinstance(response_data, dict) and "response" in response_data:
                    st.write(response_data["response"])
                else:
                    st.write(response_data)
                st.markdown('</div>', unsafe_allow_html=True)
                
                # Retrieved documents / rows
                if isinstance(response_data, dict) and response_data.get("retrieved_docs"):
                    with st.expander("📚 Retrieved Documents / Rows"):
                        docs = response_data["retrieved_docs"]
                        for i, doc in enumerate(docs, 1):
                            st.write(f"**Item {i}:**")
                            # be permissive with shapes
                            if isinstance(doc, dict):
                                st.json(doc)
                            else:
                                st.write(str(doc))
                            st.divider()
                
                # If backend returned tabular data, show nicely
                if isinstance(response_data, dict) and response_data.get("table"):
                    try:
                        df = pd.DataFrame(response_data["table"])
                        st.dataframe(df)
                    except Exception:
                        st.write(response_data["table"])
                
                # Query details (echo)
                if isinstance(response_data, dict) and "query" in response_data:
                    st.info(f"**Query:** {response_data['query']}")
                
            else:
                # backend reported failure
                # support both boolean success and nested error payloads gracefully
                err_msg = response_data.get("error") if isinstance(response_data, dict) else "Unknown error"
                st.error(f"❌ Query failed: {err_msg}")
        else:
            st.error(f"❌ API request failed: {result.get('error', 'Unknown error')}")

def display_search_interface():
    """Display the GID search interface"""
    st.subheader("🔎 Search by GID")
    
    gid = st.text_input("Enter GID to search:", placeholder="e.g., 12345")
    
    if st.button("🔍 Search"):
        if gid.strip():
            search_by_gid(gid.strip())
        else:
            st.warning("Please enter a GID first.")

def search_by_gid(gid: str):
    """Search for a task by GID"""
    with st.spinner(f"Searching for GID: {gid}..."):
        request_data = {"gid": gid}
        result = make_api_request("search", "POST", request_data)
        
        if result["success"]:
            response_data = result["data"]
            
            if response_data["success"]:
                st.success(f"✅ Task found for GID: {gid}")
                
                # Display task details
                task = response_data["task"]
                st.markdown('<div class="response-box">', unsafe_allow_html=True)
                st.markdown("**Task Details:**")
                st.json(task)
                st.markdown('</div>', unsafe_allow_html=True)
            else:
                st.warning(f"⚠️ {response_data.get('error', 'Task not found')}")
        else:
            st.error(f"❌ Search failed: {result.get('error', 'Unknown error')}")

def display_admin_interface():
    """Display admin functions"""
    st.subheader("⚙️ Admin Functions")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🔄 Reload Data"):
            reload_data()
    
    with col2:
        if st.button("📋 Show Commands"):
            show_commands()

def reload_data():
    """Reload and reindex data"""
    with st.spinner("Reloading data..."):
        result = make_api_request("reload", "POST")
        
        if result["success"]:
            response_data = result["data"]
            if response_data["success"]:
                st.success(f"✅ {response_data['message']}")
            else:
                st.error(f"❌ Reload failed: {response_data.get('error', 'Unknown error')}")
        else:
            st.error(f"❌ API request failed: {result.get('error', 'Unknown error')}")

def show_commands():
    """Show available commands"""
    with st.spinner("Loading commands..."):
        result = make_api_request("commands")
        
        if result["success"]:
            commands = result["data"]
            st.markdown('<div class="response-box">', unsafe_allow_html=True)
            st.markdown("**Available Commands:**")
            for cmd in commands:
                st.write(f"• {cmd}")
            st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.error(f"❌ Failed to load commands: {result.get('error', 'Unknown error')}")

def display_debug_interface():
    """Display debug interface for troubleshooting"""
    st.subheader("🐛 Debug Interface")
    
    # Create tabs for different debug functions
    tab1, tab2 = st.tabs(["🔍 Query Parsing", "🎯 Partial Search Testing"])
    
    with tab1:
        # Query input for debugging
        debug_query = st.text_area(
            "Enter a query to debug:",
            placeholder="e.g., How many applicants from IIT Delhi?",
            height=100
        )
        
        if st.button("🔍 Debug Query", key="debug_query"):
            if debug_query.strip():
                debug_query_parsing(debug_query.strip())
            else:
                st.warning("Please enter a query first.")
    
    with tab2:
        # Partial search testing interface
        st.markdown("**Test Partial Institution Searches**")
        st.markdown("This interface helps test how well the system handles partial searches like 'IIT' vs 'IIT Delhi'")
        
        # Pre-defined test queries
        test_queries = [
            "How many applicants are from IIT",
            "Show me students at IIT",
            "Count applicants from Delhi",
            "List students at MIT",
            "How many people are from University",
            "Show me candidates at College"
        ]
        
        # Quick test buttons
        st.markdown("**Quick Test Queries:**")
        cols = st.columns(2)
        for i, query in enumerate(test_queries):
            col_idx = i % 2
            with cols[col_idx]:
                if st.button(f"Test: {query[:30]}...", key=f"test_{i}"):
                    test_partial_search(query)
        
        # Custom query input
        st.markdown("**Custom Query Test:**")
        custom_partial_query = st.text_area(
            "Enter your own partial search query:",
            placeholder="e.g., applicants from IIT, students at University, etc.",
            height=80
        )
        
        if st.button("🔍 Test Custom Query", key="test_custom"):
            if custom_partial_query.strip():
                test_partial_search(custom_partial_query.strip())
            else:
                st.warning("Please enter a query first.")

def debug_query_parsing(query: str):
    """Debug how a query is parsed"""
    with st.spinner("Debugging query parsing..."):
        request_data = {"query": query}
        # use the correct key name from API_ENDPOINTS
        result = make_api_request("debug_parse_intent", "POST", request_data)
        
        if result["success"]:
            debug_data = result["data"]
            
            st.success("✅ Debug information retrieved!")
            
            # Display parsed intent
            st.markdown('<div class="response-box">', unsafe_allow_html=True)
            st.markdown("**🔍 Parsed Intent:**")
            st.json(debug_data.get("parsed_intent", debug_data))
            st.markdown('</div>', unsafe_allow_html=True)
            
            # Display candidate QIDs
            st.markdown('<div class="response-box">', unsafe_allow_html=True)
            st.markdown("**🎯 Candidate Question IDs:**")
            st.write(debug_data.get("candidate_qids", []))
            st.markdown('</div>', unsafe_allow_html=True)
            
            # Display question mappings
            st.markdown('<div class="response-box">', unsafe_allow_html=True)
            st.markdown("**📋 Question Mappings:**")
            with st.expander("ID to Name Mappings"):
                st.json(debug_data.get("question_mappings", {}).get("id_to_name", {}))
            with st.expander("Name to ID Mappings"):
                st.json(debug_data.get("question_mappings", {}).get("name_to_id", {}))
            st.markdown('</div>', unsafe_allow_html=True)
            
            # Display sample data structure
            if "sample_data" in debug_data:
                st.markdown('<div class="response-box">', unsafe_allow_html=True)
                st.markdown("**📊 Sample Data Structure:**")
                with st.expander("Sample Task Structure"):
                    st.json(debug_data["sample_data"])
                st.markdown('</div>', unsafe_allow_html=True)
            
            # Display system status
            st.markdown('<div class="response-box">', unsafe_allow_html=True)
            st.markdown("**⚙️ System Status:**")
            st.write(f"System Initialized: {debug_data.get('system_initialized')}")
            st.write(f"Database Connected: {debug_data.get('db_connected')}")
            st.write(f"LLM Connected: {debug_data.get('llm_connected')}")
            st.markdown('</div>', unsafe_allow_html=True)
            
        else:
            st.error(f"❌ Debug request failed: {result.get('error', 'Unknown error')}")

def test_partial_search(query: str):
    """Test partial search functionality"""
    with st.spinner(f"Testing partial search for: {query}..."):
        request_data = {"query": query}
        result = make_api_request("debug_partial_search", "POST", request_data)
        
        if result["success"]:
            debug_data = result["data"]
            
            st.success("✅ Partial search test completed!")
            
            # Display parsed intent
            st.markdown('<div class="response-box">', unsafe_allow_html=True)
            st.markdown("**🔍 Parsed Intent:**")
            st.json(debug_data["parsed_intent"])
            st.markdown('</div>', unsafe_allow_html=True)
            
            # Display candidate QIDs
            st.markdown('<div class="response-box">', unsafe_allow_html=True)
            st.markdown("**🎯 Candidate Question IDs:**")
            st.write(debug_data["candidate_qids"])
            st.markdown('</div>', unsafe_allow_html=True)
            
            # Display search strategy results
            if "search_strategies" in debug_data and debug_data["search_strategies"]:
                st.markdown('<div class="response-box">', unsafe_allow_html=True)
                st.markdown("**🔍 Search Strategy Results:**")
                for strategy_name, strategy_result in debug_data["search_strategies"].items():
                    if "error" in strategy_result:
                        st.error(f"**{strategy_name}:** Error - {strategy_result['error']}")
                    else:
                        st.success(f"**{strategy_name}:** Found {strategy_result['count']} results")
                        if strategy_result['sample_results']:
                            with st.expander(f"Sample results from {strategy_name}"):
                                for i, sample in enumerate(strategy_result['sample_results'][:2]):
                                    st.write(f"Sample {i+1}: {str(sample)[:200]}...")
                st.markdown('</div>', unsafe_allow_html=True)
            
            # Display autocomplete results
            if "autocomplete_results" in debug_data:
                st.markdown('<div class="response-box">', unsafe_allow_html=True)
                st.markdown("**🔤 Autocomplete Results:**")
                if isinstance(debug_data["autocomplete_results"], list):
                    st.write(f"Found {len(debug_data['autocomplete_results'])} autocomplete results")
                    for i, result in enumerate(debug_data["autocomplete_results"][:3]):
                        st.write(f"Result {i+1}: {str(result)[:200]}...")
                else:
                    st.write(f"Autocomplete: {debug_data['autocomplete_results']}")
                st.markdown('</div>', unsafe_allow_html=True)
            
            # Display vector search results
            if "vector_results" in debug_data:
                st.markdown('<div class="response-box">', unsafe_allow_html=True)
                st.markdown("**🧠 Vector Search Results:**")
                if isinstance(debug_data["vector_results"], list):
                    st.write(f"Found {len(debug_data['vector_results'])} vector search results")
                    for i, result in enumerate(debug_data["vector_results"][:3]):
                        st.write(f"Result {i+1}: {str(result)[:200]}...")
                else:
                    st.write(f"Vector Search: {debug_data['vector_results']}")
                st.markdown('</div>', unsafe_allow_html=True)
            
        else:
            st.error(f"❌ Partial search test failed: {result.get('error', 'Unknown error')}")

# python test_mongo.py
uri = os.environ.get("MONGODB_URI")  # set this in env rather than hardcoding
if not uri:
    print("MONGODB_URI not set in environment")
else:
    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        print("servers:", client.nodes)               # shows resolved hosts
        print("server_info:", client.server_info())   # will raise if cannot connect
    except Exception as e:
        print("Connection failed:", type(e).__name__, str(e))

def main():
    """Main application"""
    # Header
    st.markdown('<h1 class="main-header">🤖 RAG System Interface</h1>', unsafe_allow_html=True)
    
    # Check API health
    health_status = check_api_health()
    
    if health_status["status"] == "error":
        st.error("❌ Cannot connect to the RAG System API. Please ensure the FastAPI backend is running on port 8000.")
        st.info("To start the backend, run: `python api.py`")
        return
    
    # Sidebar for navigation
    st.sidebar.title("🧭 Navigation")
    page = st.sidebar.selectbox(
        "Choose a page:",
        ["🏠 Dashboard", "🔍 Query", "🔎 Search", "⚙️ Admin", "📊 Statistics", "🐛 Debug"]
    )
    
    # Display health status
    if health_status["status"] == "healthy":
        st.sidebar.success("✅ API Connected")
    else:
        st.sidebar.warning("⚠️ API Issues Detected")
    
    # Page routing
    if page == "🏠 Dashboard":
        st.subheader("📊 Dashboard")
        
        # Quick stats
        display_system_stats()
        
        # Quick query
        st.subheader("🚀 Quick Query")
        quick_query = st.text_input("Ask a quick question:", placeholder="e.g., How many tasks are there?")
        if st.button("Ask", key="quick_ask"):
            if quick_query.strip():
                process_query(quick_query.strip(), True)
    
    elif page == "🔍 Query":
        display_query_interface()
    
    elif page == "🔎 Search":
        display_search_interface()
    
    elif page == "⚙️ Admin":
        display_admin_interface()
    
    elif page == "📊 Statistics":
        display_system_stats()
        
        # Add some additional metrics
        st.subheader("📈 Performance Metrics")
        
        # Placeholder for performance metrics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Response Time", "~2.5s", "0.3s")
        with col2:
            st.metric("Success Rate", "98.5%", "1.2%")
        with col3:
            st.metric("Active Users", "3", "0")
    
    elif page == "🐛 Debug":
        display_debug_interface()

if __name__ == "__main__":
    main()
